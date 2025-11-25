from __future__ import annotations

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import BusinessUnit, Role, SSOConfiguration, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    fieldsets = DjangoUserAdmin.fieldsets + (
        (
            "SteelQuote",
            {
                "fields": (
                    "business_unit",
                    "phone",
                    "job_title",
                    "roles",
                ),
            },
        ),
    )
    list_display = ("username", "email", "business_unit", "is_staff", "is_active")
    filter_horizontal = ("groups", "user_permissions", "roles")


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("name", "code")
    search_fields = ("name", "code")
    filter_horizontal = ("permissions",)


@admin.register(BusinessUnit)
class BusinessUnitAdmin(admin.ModelAdmin):
    list_display = ("name", "code")
    search_fields = ("name", "code")


@admin.register(SSOConfiguration)
class SSOConfigurationAdmin(admin.ModelAdmin):
    list_display = ("provider", "is_active", "metadata_url")
    list_filter = ("is_active",)
