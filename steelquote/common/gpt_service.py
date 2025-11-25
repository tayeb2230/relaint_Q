"""Utilities for interacting with OpenAI GPT models."""
from __future__ import annotations

import json
import logging
from functools import lru_cache
from typing import Any, Iterable, Mapping, MutableMapping, Optional, Sequence

from django.conf import settings

logger = logging.getLogger(__name__)


class GPTServiceError(RuntimeError):
    """Raised when the GPT service cannot fulfill a request."""


AttachmentPayload = Mapping[str, Any]
ChatMessage = MutableMapping[str, Any]


@lru_cache(maxsize=1)
def _get_client():
    """Instantiate the OpenAI client once per process."""
    api_key = getattr(settings, "OPENAI_API_KEY", "") or ""
    if not api_key:
        raise GPTServiceError("OpenAI API key is not configured.")
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise GPTServiceError("openai package is not installed. Install `openai>=1.12.0`.") from exc
    try:
        return OpenAI(api_key=api_key)
    except Exception as exc:  # pragma: no cover - defensive logging
        logger.exception("Failed to initialise OpenAI client")
        raise GPTServiceError("Could not initialise OpenAI client.") from exc


def _build_messages(prompt: str, attachments: Optional[Sequence[AttachmentPayload]]) -> list[ChatMessage]:
    """Compose chat messages to send to the model."""
    system_prompt = (
        "You are Reliant Steel Constructions, an AI estimator for steel and concrete projects. "
        "Generate accurate estimates, summaries, and structured outputs based on the provided data."
    )
    messages: list[ChatMessage] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt},
    ]

    if attachments:
        for attachment in attachments:
            if not isinstance(attachment, Mapping):
                logger.debug("Skipping invalid attachment payload: %r", attachment)
                continue
            name = str(attachment.get("name") or "Attachment")
            description = str(attachment.get("description") or "")
            messages.append({"role": "user", "content": f"[Attachment: {name}] {description}".strip()})

    return messages


def generate_estimate(
    prompt: str,
    *,
    attachments: Optional[Sequence[AttachmentPayload]] = None,
    model: Optional[str] = None,
    temperature: float = 0.2,
    response_format: Optional[str] = None,
) -> Any:
    """
    Send context to the Reliant GPT model and return its response.

    Args:
        prompt: Primary user prompt or instructions.
        attachments: Optional iterable of {name, description} metadata for related files.
        model: Override for the chat completion model (defaults to settings or GPT-4o-mini).
        temperature: Sampling temperature to control creativity.
        response_format: When set to ``"json"``, enforce JSON output and return a parsed object.
    """
    messages = _build_messages(prompt, attachments)
    client = _get_client()
    model_name = model or getattr(settings, "OPENAI_DEFAULT_MODEL", "gpt-4o-mini")
    request_payload: dict[str, Any] = {
        "model": model_name,
        "messages": messages,
        "temperature": temperature,
    }

    if response_format == "json":
        request_payload["response_format"] = {"type": "json_object"}

    try:
        completion = client.chat.completions.create(**request_payload)
        message = completion.choices[0].message
        content = getattr(message, "content", None)
        if not content:
            raise GPTServiceError("Empty response received from GPT model.")
        if response_format == "json":
            try:
                return json.loads(content)
            except json.JSONDecodeError as exc:
                logger.error("Model returned invalid JSON: %s", content)
                raise GPTServiceError("Model returned invalid JSON format.") from exc
        return content
    except GPTServiceError:
        raise
    except Exception as exc:  # pragma: no cover - defensive logging
        logger.exception("OpenAI completion failed")
        raise GPTServiceError("Failed to generate estimate via GPT.") from exc


def generate_structured_response(
    instructions: str,
    *,
    schema_hint: Optional[str] = None,
    attachments: Optional[Sequence[AttachmentPayload]] = None,
    model: Optional[str] = None,
    temperature: float = 0.2,
) -> dict[str, Any]:
    """
    Request structured JSON output from the Reliant GPT model.

    Args:
        instructions: Prompt describing the desired JSON shape and content.
        schema_hint: Optional schema reference to include in the system context.
        attachments: Optional iterable of {name, description} metadata for related files.
        model: Override for the chat completion model.
        temperature: Sampling temperature to control creativity.
    """
    prompt = instructions
    if schema_hint:
        prompt = f"{instructions}\n\nSchema:\n{schema_hint}"
    result = generate_estimate(
        prompt,
        attachments=attachments,
        model=model,
        temperature=temperature,
        response_format="json",
    )
    if not isinstance(result, dict):
        raise GPTServiceError("Structured response did not return a JSON object.")
    return result


def iter_messages(prompt: str, attachments: Optional[Iterable[AttachmentPayload]] = None) -> Iterable[ChatMessage]:
    """
    Return an iterator of messages for custom OpenAI calls.

    Useful when callers need to append additional conversation turns before
    invoking `client.chat.completions.create`.
    """
    yield from _build_messages(prompt, list(attachments) if attachments else None)
