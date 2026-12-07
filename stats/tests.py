import json

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from enquiries.models import Enquiry

from .models import DailyCount
from .sources import source_label

CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Mobile/15E148 Safari/604.1"


def total(**filters):
    return sum(DailyCount.objects.filter(**filters).values_list("count", flat=True))


class HitTests(TestCase):
    def setUp(self):
        cache.clear()

    def ping(self, data, origin="https://homes.afraviva.com", ua=CHROME):
        return self.client.post(
            "/stats/hit", data=json.dumps(data), content_type="text/plain",
            HTTP_ORIGIN=origin, HTTP_USER_AGENT=ua,
        )

    def test_first_page_counts_a_visit_and_a_view(self):
        r = self.ping({"k": "view", "e": 1, "p": "/property.html?slug=kai", "s": "l.facebook.com", "m": "cpc", "c": "Diani Launch"})
        self.assertEqual(r.status_code, 204)
        self.assertEqual(total(kind="view"), 1)
        self.assertEqual(total(kind="visit"), 1)
        row = DailyCount.objects.get(kind="visit")
        self.assertEqual(
            (row.site, row.path, row.source, row.medium, row.campaign, row.device),
            ("homes.afraviva.com", "/property.html", "facebook", "cpc", "diani-launch", "desktop"),
        )

    def test_later_pages_and_repeats_add_up(self):
        for _ in range(3):
            self.ping({"k": "view", "p": "/", "s": "google"}, ua=PHONE)
        self.assertEqual(DailyCount.objects.get(kind="view").count, 3)
        self.assertEqual(total(kind="visit"), 0)
        self.assertEqual(DailyCount.objects.get(kind="view").device, "mobile")

    def test_whatsapp_click(self):
        self.ping({"k": "whatsapp", "p": "/contact.html", "s": "instagram.com"})
        self.assertEqual(DailyCount.objects.get(kind="whatsapp").source, "instagram")

    def test_ignored_pings(self):
        self.ping({"k": "view", "p": "/"}, origin="https://evil.example")
        self.ping({"k": "view", "p": "/"}, ua="Googlebot/2.1 (+http://www.google.com/bot.html)")
        self.ping({"k": "enquiry", "p": "/"})  # only the server records enquiries
        self.ping({"k": "view", "p": "/"}, ua="")
        r = self.client.post("/stats/hit", data="not json", content_type="text/plain",
                             HTTP_ORIGIN="https://afraviva.com", HTTP_USER_AGENT=CHROME)
        self.assertEqual(r.status_code, 204)
        self.assertEqual(DailyCount.objects.count(), 0)

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get("/stats/hit").status_code, 405)

    def test_nothing_personal_is_stored(self):
        self.ping({"k": "view", "e": 1, "p": "/", "s": "google", "ip": "1.2.3.4", "email": "a@b.c"})
        fields = {f.name for f in DailyCount._meta.get_fields()}
        self.assertEqual(fields, {"id", "day", "site", "kind", "path", "source", "medium", "campaign", "device", "count"})

    def test_source_labels(self):
        self.assertEqual(source_label("www.google.co.ke"), "google")
        self.assertEqual(source_label("m.facebook.com"), "facebook")
        self.assertEqual(source_label("media.afraviva.com"), "afravivamedia.com")
        self.assertEqual(source_label(""), "direct")
        self.assertEqual(source_label("Some-Blog.com<script>"), "some-blog.comscript")


@override_settings(ENQUIRY_NOTIFY_TO=[])
class EnquiryAttributionTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_enquiry_records_where_the_visitor_came_from(self):
        r = self.client.post(
            reverse("enquiries:submit"),
            {"name": "Jane", "email": "jane@example.com", "message": "Hi", "came_from": "google|cpc|Kai Diani"},
            HTTP_REFERER="http://testserver/contact/", HTTP_USER_AGENT=CHROME,
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Enquiry.objects.get().came_from, "google / cpc / kai-diani")
        row = DailyCount.objects.get(kind="enquiry")
        self.assertEqual((row.source, row.campaign, row.path), ("google", "kai-diani", "/contact/"))

    def test_enquiry_without_source_still_works(self):
        self.client.post(reverse("enquiries:submit"), {"name": "Jane", "email": "jane@example.com", "message": "Hi"})
        self.assertEqual(Enquiry.objects.get().came_from, "direct")


class DashboardTests(TestCase):
    def test_dashboard_renders_for_staff(self):
        user = get_user_model().objects.create_superuser("boss", "boss@example.com", "x-Long-pass-123")
        self.client.force_login(user)
        DailyCount.objects.create(day="2026-12-07", site="afraviva.com", kind="visit", path="/", source="google", count=4)
        for q in ("", "?days=7", "?days=365&site=homes.afraviva.com", "?days=bad&site=nope"):
            r = self.client.get(reverse("admin:stats_dailycount_changelist") + q)
            self.assertEqual(r.status_code, 200, q)
        self.assertContains(r, "Visitor stats")

    def test_dashboard_needs_login(self):
        r = self.client.get(reverse("admin:stats_dailycount_changelist"))
        self.assertEqual(r.status_code, 302)


class PageTagTests(TestCase):
    def test_scripts_on_public_pages_and_no_ad_domains_by_default(self):
        r = self.client.get("/")
        self.assertContains(r, "js/stats")
        self.assertContains(r, "js/consent")
        self.assertContains(r, 'data-meta-pixel=""')
        self.assertNotIn("facebook", r.headers.get("Content-Security-Policy", ""))
