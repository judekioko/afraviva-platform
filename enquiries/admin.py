from django.contrib import admin

from .models import Enquiry


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "source_page", "came_from", "status", "created_at")
    list_filter = ("status", "source_page", "came_from")
    list_editable = ("status",)
    search_fields = ("name", "email", "message")
    readonly_fields = ("name", "email", "phone", "source_page", "came_from", "message", "created_at")
