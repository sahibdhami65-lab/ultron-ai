"""Structured logging with secret redaction for ULTRON AI."""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Optional

SECRET_PATTERNS = [
    re.compile(r"(api[_-]?key|token|secret|password|authorization)\s*[:=]\s*['\"]?([A-Za-z0-9\-._~+/=]{6,})", re.I),
    re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/=]{8,}", re.I),
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"sk-[0-9A-Za-z\-_]{16,}"),
]


def redact_secrets(text: str) -> str:
    """Mask potential API keys, bearer tokens, and passwords in log messages."""
    if not text:
        return text
    sanitized = text
    for pattern in SECRET_PATTERNS:
        if pattern.groups >= 2:
            sanitized = pattern.sub(lambda m: f"{m.group(1)}=[REDACTED]", sanitized)
        else:
            sanitized = pattern.sub("[REDACTED]", sanitized)
    return sanitized


class SecretRedactingFilter(logging.Filter):
    """Logging filter that strips sensitive tokens before emission."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_secrets(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    redact_secrets(a) if isinstance(a, str) else a for a in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: redact_secrets(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
        return True


def configure_logging(level: str = "INFO", log_dir: Optional[Path] = None) -> logging.Logger:
    """Configure root ULTRON logger with console and optional file handler."""
    logger = logging.getLogger("ultron")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.handlers.clear()

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    redactor = SecretRedactingFilter()

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    console.addFilter(redactor)
    logger.addHandler(console)

    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_dir / "ultron.log", encoding="utf-8")
        fh.setFormatter(formatter)
        fh.addFilter(redactor)
        logger.addHandler(fh)

    logger.propagate = False
    return logger
