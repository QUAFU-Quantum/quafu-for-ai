"""Secret redaction utilities for MCP responses and GitHub issue payloads."""
from __future__ import annotations

import re
from typing import Any

_PATTERNS = (
    # QUAFU API keys (prefix matched without storing a literal key)
    (re.compile(r"\b(qf)_[A-Za-z0-9_\-]{6,}\b"), r"\1_[REDACTED]"),
    # Bearer / OAuth tokens
    (re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._\-+/=]{8,}"), r"\1[REDACTED]"),
    # Authorization / Cookie / X-Api-Key headers (line-start or inline)
    (re.compile(r"(?i)\b((?:authorization|cookie|set-cookie|x-api-key)\s*:\s*)[^\r\n]+"), r"\1[REDACTED]"),
    # OAuth / query-string credentials (e.g. callback ?code=...&state=...)
    (
        re.compile(r"(?i)([?&](?:code|state|token|access_token|refresh_token|api_key|apikey|session)=)[^&\s\"']+"),
        r"\1[REDACTED]",
    ),
    # Explicit env assignments for secrets
    (
        re.compile(r"(?i)\b((?:QUAFU_API_KEY|API_KEY|ACCESS_TOKEN|REFRESH_TOKEN|GH_TOKEN|GITHUB_TOKEN)\s*=\s*)[^\s\"']+"),
        r"\1[REDACTED]",
    ),
    # Authorization code#state pairs
    (re.compile(r"\b[A-Za-z0-9_\-]{16,}#[A-Za-z0-9_\-]{12,}\b"), "[REDACTED_AUTH_CODE]"),
)

_SENSITIVE_KEYS = frozenset(
    {
        "api_key",
        "apikey",
        "token",
        "access_token",
        "refresh_token",
        "authorization",
        "cookie",
        "password",
        "secret",
        "client_secret",
        "code_verifier",
    }
)


def redact_text(text: str) -> str:
    """Scrub credentials, tokens, and auth codes from text."""
    out = text
    for pattern, repl in _PATTERNS:
        out = pattern.sub(repl, out)
    return out


def redact_value(value: Any) -> Any:
    """Recursively scrub secrets from JSON-like structures."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, tuple):
        return [redact_value(item) for item in value]
    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for k, v in value.items():
            key_str = str(k)
            if key_str.lower() in _SENSITIVE_KEYS and v is not None:
                cleaned[key_str] = "[REDACTED]"
            else:
                cleaned[key_str] = redact_value(v)
        return cleaned
    return value
