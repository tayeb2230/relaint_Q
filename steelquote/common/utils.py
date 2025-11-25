"""Common helper utilities."""
from __future__ import annotations

import hashlib
import json
import threading
from typing import Any, Iterable

from django.contrib.auth.models import AbstractBaseUser
from django.core.signing import Signer

_local = threading.local()


def set_current_user(user: AbstractBaseUser | None) -> None:
    _local.user = user


def get_current_user() -> AbstractBaseUser | None:
    return getattr(_local, "user", None)


def clear_current_user() -> None:
    if hasattr(_local, "user"):
        delattr(_local, "user")


def payload_hash(payload: dict[str, Any]) -> str:
    digestable = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(digestable).hexdigest()


def sign_url(path: str) -> str:
    signer = Signer()
    return signer.sign(path)


def chunks(iterable: Iterable[Any], size: int) -> Iterable[list[Any]]:
    chunk: list[Any] = []
    for item in iterable:
        chunk.append(item)
        if len(chunk) == size:
            yield chunk
            chunk = []
    if chunk:
        yield chunk
