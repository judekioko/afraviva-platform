import json

from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit

from .models import DailyCount
from .sources import clean, clean_path, device, is_bot, site_from_origin, source_label

CLIENT_KINDS = {"view", "whatsapp"}  # "enquiry" is only ever recorded server-side


@csrf_exempt  # anonymous, cookieless counter; nothing to protect from cross-site posting
@require_POST
@ratelimit(key="ip", rate="600/h", method="POST", block=False)
def hit(request):
    """Receives one ping from static/js/stats.js and adds it to the day's counts.

    Always answers 204 (even when the ping is ignored) so it never shows up
    as an error in visitors' browsers. Nothing about the visitor is stored.
    """
    empty = HttpResponse(status=204)
    if getattr(request, "limited", False) or len(request.body) > 2000:
        return empty
    user_agent = request.META.get("HTTP_USER_AGENT", "")
    if is_bot(user_agent):
        return empty
    site = site_from_origin(
        request.META.get("HTTP_ORIGIN") or request.META.get("HTTP_REFERER"), debug=settings.DEBUG
    )
    if not site:
        return empty
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return empty
    if not isinstance(data, dict) or data.get("k") not in CLIENT_KINDS:
        return empty

    key = {
        "day": timezone.localdate(),
        "site": site,
        "path": clean_path(data.get("p")),
        "source": source_label(data.get("s")),
        "medium": clean(data.get("m"), 40),
        "campaign": clean(data.get("c"), 80),
        "device": device(user_agent),
    }
    DailyCount.record(kind=data["k"], **key)
    if data["k"] == "view" and data.get("e"):
        DailyCount.record(kind="visit", **key)
    return empty


def record_enquiry(request, came_from):
    """Called by the enquiry form view after a successful submission."""
    parts = (str(came_from or "").split("|") + ["", "", ""])[:3]
    site = site_from_origin("https://" + request.get_host(), debug=settings.DEBUG) or "afraviva.com"
    DailyCount.record(
        day=timezone.localdate(),
        site=site,
        kind="enquiry",
        path=clean_path(request.META.get("HTTP_REFERER", "/").split(request.get_host(), 1)[-1]),
        source=source_label(parts[0]),
        medium=clean(parts[1], 40),
        campaign=clean(parts[2], 80),
        device=device(request.META.get("HTTP_USER_AGENT", "")),
    )
    return " / ".join(p for p in (source_label(parts[0]), clean(parts[1], 40), clean(parts[2], 80)) if p)
