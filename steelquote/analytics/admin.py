from __future__ import annotations

from django.contrib import admin

from .models import WinLossRecord


@admin.register(WinLossRecord)
class WinLossRecordAdmin(admin.ModelAdmin):
    list_display = ("project", "status", "margin_pct")
    search_fields = ("project__name", "project__code")
    list_filter = ("status",)
