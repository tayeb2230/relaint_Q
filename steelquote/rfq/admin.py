from __future__ import annotations

from django.contrib import admin

from .models import BOQItem, Drawing, Project, RFQ, RFQFile


class RFQFileInline(admin.TabularInline):
    model = RFQFile
    extra = 0


class BOQInline(admin.TabularInline):
    model = BOQItem
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "client", "sector", "status")
    search_fields = ("code", "name")
    list_filter = ("sector", "status")


@admin.register(RFQ)
class RFQAdmin(admin.ModelAdmin):
    list_display = ("project", "received_at", "due_date", "status")
    list_filter = ("status", "received_at")
    inlines = [RFQFileInline, BOQInline]


@admin.register(RFQFile)
class RFQFileAdmin(admin.ModelAdmin):
    list_display = ("rfq", "file", "file_type", "parse_status", "parsed_at")
    list_filter = ("file_type", "parse_status")


@admin.register(Drawing)
class DrawingAdmin(admin.ModelAdmin):
    list_display = ("rfq", "discipline", "revision")
    search_fields = ("discipline", "revision")


@admin.register(BOQItem)
class BOQItemAdmin(admin.ModelAdmin):
    list_display = ("rfq", "code", "description", "quantity", "unit")
    search_fields = ("code", "description")
    list_filter = ("rfq",)
