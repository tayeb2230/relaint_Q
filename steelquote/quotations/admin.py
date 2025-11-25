from __future__ import annotations

from django.contrib import admin

from .models import Quote, QuoteRevision, TermsTemplate


class QuoteRevisionInline(admin.TabularInline):
    model = QuoteRevision
    extra = 0


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ("estimate", "language", "status", "last_sent_at")
    list_filter = ("status", "language")
    search_fields = ("estimate__project__code",)
    inlines = [QuoteRevisionInline]


@admin.register(QuoteRevision)
class QuoteRevisionAdmin(admin.ModelAdmin):
    list_display = ("quote", "sent_at")
    list_filter = ("sent_at",)


@admin.register(TermsTemplate)
class TermsTemplateAdmin(admin.ModelAdmin):
    list_display = ("name", "language")
    list_filter = ("language",)
    search_fields = ("name",)
