from datetime import timedelta

from django.contrib import admin
from django.db.models import Q, Sum
from django.template.response import TemplateResponse
from django.utils import timezone

from .models import DailyCount
from .sources import SITES

PERIODS = (7, 30, 90, 365)
LEADS = Q(kind__in=["enquiry", "whatsapp"])


@admin.register(DailyCount)
class DailyCountAdmin(admin.ModelAdmin):
    """Shows a dashboard instead of the usual list of rows."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        try:
            days = int(request.GET.get("days", 30))
        except ValueError:
            days = 30
        days = days if days in PERIODS else 30
        sites = sorted(set(SITES.values()))
        site = request.GET.get("site", "")
        site = site if site in sites else ""

        today = timezone.localdate()
        start = today - timedelta(days=days - 1)
        rows = DailyCount.objects.filter(day__gte=start)
        if site:
            rows = rows.filter(site=site)

        def total(qs):
            return qs.aggregate(n=Sum("count"))["n"] or 0

        totals = {
            "visits": total(rows.filter(kind="visit")),
            "views": total(rows.filter(kind="view")),
            "enquiries": total(rows.filter(kind="enquiry")),
            "whatsapp": total(rows.filter(kind="whatsapp")),
        }
        totals["leads"] = totals["enquiries"] + totals["whatsapp"]

        by_day = {d["day"]: d for d in rows.values("day").annotate(
            visits=Sum("count", filter=Q(kind="visit")),
            views=Sum("count", filter=Q(kind="view")),
            leads=Sum("count", filter=LEADS),
        )}
        daily = []
        for i in range(days):
            d = start + timedelta(days=i)
            r = by_day.get(d, {})
            daily.append({"day": d, "visits": r.get("visits") or 0, "views": r.get("views") or 0, "leads": r.get("leads") or 0})
        peak = max([r["visits"] for r in daily] + [1])
        for r in daily:
            r["pct"] = round(100 * r["visits"] / peak)
        daily.reverse()

        def grouped(fields, order="-visits", limit=15, extra=None):
            qs = rows.values(*fields).annotate(
                visits=Sum("count", filter=Q(kind="visit")),
                views=Sum("count", filter=Q(kind="view")),
                leads=Sum("count", filter=LEADS),
            )
            if extra:
                qs = qs.filter(extra)
            out = []
            for r in qs.order_by(order)[:limit]:
                r = {k: (v or 0) if k in ("visits", "views", "leads") else v for k, v in r.items()}
                r["rate"] = f"{100 * r['leads'] / r['visits']:.1f}%" if r["visits"] else "–"
                out.append(r)
            return out

        context = {
            **self.admin_site.each_context(request),
            "title": "Visitor stats",
            "opts": self.model._meta,
            "days": days,
            "periods": PERIODS,
            "site": site,
            "sites": sites,
            "start": start,
            "today": today,
            "totals": totals,
            "daily": daily,
            "pages": grouped(["site", "path"], order="-views"),
            "sources": grouped(["source"]),
            "campaigns": grouped(["source", "medium", "campaign"], extra=~Q(campaign="")),
            "devices": grouped(["device"]),
            "sites_table": grouped(["site"]) if not site else [],
            **(extra_context or {}),
        }
        return TemplateResponse(request, "admin/stats/dashboard.html", context)
