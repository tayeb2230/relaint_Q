from __future__ import annotations

from types import SimpleNamespace

from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from steelquote.accounts.permissions import ROLE_ADMIN, ROLE_ESTIMATOR, RolePermission


def test_role_permission_allows_admin():
    factory = APIRequestFactory()
    drf_request = factory.get("/")
    user = SimpleNamespace(is_authenticated=True, role_codes=[ROLE_ESTIMATOR], is_superuser=True)
    drf_request.user = user  # type: ignore[attr-defined]
    permission = RolePermission()
    view = SimpleNamespace(required_roles={ROLE_ESTIMATOR})
    assert permission.has_permission(drf_request, view)


def test_role_permission_blocks_missing_role():
    factory = APIRequestFactory()
    drf_request = factory.get("/")
    user = SimpleNamespace(is_authenticated=True, role_codes=[ROLE_ESTIMATOR], is_superuser=False)
    drf_request.user = user  # type: ignore[attr-defined]
    permission = RolePermission()
    view = SimpleNamespace(required_roles={"finance"})
    assert not permission.has_permission(drf_request, view)
