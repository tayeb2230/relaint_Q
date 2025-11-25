"""Audit middleware capturing request context."""
from __future__ import annotations

import logging
from typing import Callable

from django.http import HttpRequest, HttpResponse

from steelquote.common.utils import clear_current_user, payload_hash, set_current_user

logger = logging.getLogger(__name__)


def get_client_ip(request: HttpRequest) -> str | None:
    x_forwarded_for = request.headers.get("X-Forwarded-For")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


class AuditLogMiddleware:
    """Store user in thread-local storage and emit audit events."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        set_current_user(getattr(request, "user", None))
        try:
            response = self.get_response(request)
            # Log audit trail for state-changing requests
            if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
                # Skip body access for file uploads (multipart/form-data)
                content_type = request.headers.get("Content-Type", "")
                is_file_upload = "multipart/form-data" in content_type
                
                if not is_file_upload:
                    try:
                        payload = request.body.decode("utf-8")
                    except Exception:  # noqa: BLE001
                        payload = "<binary>"
                else:
                    payload = "<file-upload>"
                
                logger.info(
                    "audit-log",
                    extra={
                        "path": request.path,
                        "method": request.method,
                        "status": response.status_code,
                        "user": getattr(request.user, "pk", None),
                        "ip": get_client_ip(request),
                        "payload_hash": payload_hash({"body": payload}),
                    },
                )
            return response
        finally:
            clear_current_user()
