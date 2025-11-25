from __future__ import annotations

from django.contrib import admin

from .models import Client, Contact


class ContactInline(admin.TabularInline):
    model = Contact
    extra = 1


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "sector", "vat_number")
    search_fields = ("name", "code", "vat_number")
    list_filter = ("sector",)
    inlines = [ContactInline]


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("client", "first_name", "last_name", "email", "is_primary")
    search_fields = ("first_name", "last_name", "email")
    list_filter = ("is_primary",)
