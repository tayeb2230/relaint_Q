from __future__ import annotations

from decimal import Decimal
from typing import Any

from django import template
from django.urls import NoReverseMatch, resolve, reverse
from django.utils import formats
from django.utils.translation import gettext_lazy as _

register = template.Library()


def _resolve_url(request, url_name: str) -> str:
    try:
        return reverse(url_name)
    except NoReverseMatch:
        try:
            return reverse(url_name, kwargs={"pk": getattr(request, "pk", 0)})
        except NoReverseMatch:
            return ""


@register.filter
def active_link(request, url_name: str) -> str:
    """Return classes when the current request path matches url."""
    if not hasattr(request, "path"):
        return ""
    target = _resolve_url(request, url_name)
    return "bg-slate-900 text-white dark:bg-slate-800 dark:text-slate-100 shadow-sm" if target and request.path.startswith(target) else ""


@register.filter
def active_aria(request, url_name: str) -> str:
    if not hasattr(request, "path"):
        return "false"
    target = _resolve_url(request, url_name)
    return "page" if target and request.path.startswith(target) else "false"


@register.filter
def money(value: Any, currency: str = "AED") -> str:
    try:
        amount = Decimal(value)
    except Exception:
        return str(value)
    formatted = formats.number_format(amount, decimal_pos=2)
    return f"{formatted} {currency}"
