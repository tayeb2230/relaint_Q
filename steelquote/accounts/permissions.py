"""Role-based permissions."""
from __future__ import annotations

from typing import Iterable

from rest_framework.permissions import BasePermission

ROLE_ADMIN = "admin"
ROLE_ESTIMATOR = "estimator"
ROLE_SALES = "sales"
ROLE_ENGINEERING = "engineering"
ROLE_FINANCE = "finance"

ROLE_CHOICES = {
    ROLE_ADMIN,
    ROLE_ESTIMATOR,
    ROLE_SALES,
    ROLE_ENGINEERING,
    ROLE_FINANCE,
}


class RolePermission(BasePermission):
    """Validates the user has at least one of the required roles."""

    required_roles: Iterable[str] = ()

    def has_permission(self, request, view) -> bool:  # type: ignore[override]
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if getattr(user, "is_superuser", False):
            return True
        roles = set(getattr(view, "required_roles", self.required_roles))
        if not roles:
            return True
        user_roles = set(getattr(user, "role_codes", []))
        return bool(roles & user_roles)
