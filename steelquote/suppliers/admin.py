from __future__ import annotations

from django.contrib import admin

from .models import PriceUpdate, Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone")
    search_fields = ("name", "email")


@admin.register(PriceUpdate)
class PriceUpdateAdmin(admin.ModelAdmin):
    list_display = ("unit_cost", "new_price", "effective_from")
    search_fields = ("unit_cost__description",)
    list_filter = ("effective_from",)
