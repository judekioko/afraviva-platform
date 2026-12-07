"""Cookieless visitor statistics, stored as daily counts.

Nothing here identifies a person: no IP addresses, cookies, user agents or
IDs are stored, only how many times a page was viewed per day, broken down
by site, the source that brought the visitor (e.g. google, facebook, an ad
campaign) and phone vs computer. See record() and the /stats/hit endpoint.
"""

from django.db import IntegrityError, models, transaction
from django.db.models import F


class DailyCount(models.Model):
    KIND_CHOICES = [
        ("view", "Page view"),
        ("visit", "Visit"),  # first page of a visit (arrived from another site, an ad, or typed in)
        ("enquiry", "Enquiry form sent"),
        ("whatsapp", "WhatsApp enquiry"),
    ]

    day = models.DateField(db_index=True)
    site = models.CharField(max_length=40)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    path = models.CharField(max_length=200, blank=True)
    source = models.CharField(max_length=60, blank=True)
    medium = models.CharField(max_length=40, blank=True)
    campaign = models.CharField(max_length=80, blank=True)
    device = models.CharField(max_length=10, blank=True)
    count = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "visitor stat"
        verbose_name_plural = "visitor stats"
        constraints = [
            models.UniqueConstraint(
                fields=["day", "site", "kind", "path", "source", "medium", "campaign", "device"],
                name="stats_dailycount_unique_row",
            )
        ]

    def __str__(self):
        return f"{self.day} {self.site} {self.kind} {self.path} ×{self.count}"

    @classmethod
    def record(cls, **key):
        """Adds one to the matching row, creating it if needed."""
        if cls.objects.filter(**key).update(count=F("count") + 1):
            return
        try:
            with transaction.atomic():
                cls.objects.create(count=1, **key)
        except IntegrityError:  # another request created it first
            cls.objects.filter(**key).update(count=F("count") + 1)
