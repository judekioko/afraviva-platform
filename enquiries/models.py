from django.db import models


class Enquiry(models.Model):
    STATUS_CHOICES = [
        ("new", "New"),
        ("in_progress", "In progress"),
        ("resolved", "Resolved"),
    ]

    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    source_page = models.CharField(max_length=120, blank=True)
    came_from = models.CharField(
        max_length=200, blank=True,
        help_text="Where the visitor first came from on this visit, e.g. google, facebook / cpc / diani-launch.",
    )
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="new")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "enquiries"

    def __str__(self):
        return f"{self.name} — {self.source_page or 'unknown'}"
