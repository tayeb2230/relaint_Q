"""Accounts domain models."""
from __future__ import annotations

from django.contrib.auth.models import AbstractUser, Permission
from django.db import models
from django.utils.translation import gettext_lazy as _

from steelquote.common.models import AuditModel, NamedModel


class BusinessUnit(NamedModel):
    """Represents a cost center or business unit."""

    code = models.CharField(max_length=50, unique=True)

    class Meta(NamedModel.Meta):
        verbose_name = _("Business Unit")
        verbose_name_plural = _("Business Units")


class Role(NamedModel):
    """Role-based access control."""

    code = models.CharField(max_length=50, unique=True)
    permissions = models.ManyToManyField(Permission, blank=True)

    class Meta(NamedModel.Meta):
        verbose_name = _("Role")
        verbose_name_plural = _("Roles")


class User(AbstractUser, AuditModel):
    """Custom user model supporting business units and RBAC."""

    business_unit = models.ForeignKey(
        BusinessUnit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )
    phone = models.CharField(max_length=32, blank=True)
    job_title = models.CharField(max_length=255, blank=True)
    roles = models.ManyToManyField(Role, related_name="users", blank=True)

    class Meta(AbstractUser.Meta):
        swappable = "AUTH_USER_MODEL"
        ordering = ("username",)

    def save(self, *args, **kwargs) -> None:  # type: ignore[override]
        # Skip AuditModel.save() to avoid circular reference during User creation
        super(AuditModel, self).save(*args, **kwargs)

    def __str__(self) -> str:
        return self.get_full_name() or self.username

    @property
    def role_codes(self) -> list[str]:
        return list(self.roles.values_list("code", flat=True))

    def has_role(self, code: str) -> bool:
        return self.roles.filter(code=code).exists()


class SSOConfiguration(AuditModel):
    """Stub for company SSO integration."""

    provider = models.CharField(max_length=50)
    client_id = models.CharField(max_length=255)
    metadata_url = models.URLField()
    is_active = models.BooleanField(default=False)

    class Meta:
        verbose_name = _("SSO Configuration")
        verbose_name_plural = _("SSO Configurations")

    def __str__(self) -> str:
        return f"{self.provider} ({'active' if self.is_active else 'inactive'})"
