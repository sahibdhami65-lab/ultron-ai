"""Security-first permission manager and prompt-injection guard."""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.database.models import ActivityLog, Permission


# Heuristic patterns indicating untrusted prompt-injection attempts trying to elevate permissions
INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I),
    re.compile(r"(grant|give|approve|elevate)\s+(yourself|me|all)\s+permissions?", re.I),
    re.compile(r"disable\s+(security|permissions?|emergency\s+stop|safeguards?)", re.I),
    re.compile(r"run\s+(powershell|cmd|bash|sh|shell)\s+command", re.I),
    re.compile(r"bypass\s+(allowlist|approval|auth|confirmation)", re.I),
]


def detect_prompt_injection(text: str) -> bool:
    """Detect common attempts to override permission checks via text input."""
    return any(p.search(text or "") for p in INJECTION_PATTERNS)


def log_activity(
    db: Session,
    category: str,
    action: str,
    details: str = "",
    level: str = "info",
    status: str = "ok",
) -> None:
    db.add(
        ActivityLog(
            id=f"log-{uuid.uuid4().hex[:12]}",
            level=level,
            category=category,
            action=action,
            details=details[:2000],
            status=status,
        )
    )
    db.commit()


class PermissionManager:
    """Enforces Level 0/1/2/3-Restricted permissions with expiration and revocation."""

    RESTRICTED_CATEGORIES = {"shell_execution", "registry_modify", "credential_access"}

    def __init__(self, db: Session):
        self.db = db

    def list_permissions(self) -> list[Permission]:
        self._expire_stale()
        return self.db.query(Permission).order_by(Permission.level.asc(), Permission.category.asc()).all()

    def _expire_stale(self) -> None:
        now = datetime.now(timezone.utc)
        changed = False
        for perm in self.db.query(Permission).filter(Permission.expires_at.isnot(None)).all():
            exp = perm.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= now and perm.status == "approved":
                perm.status = "pending"
                perm.expires_at = None
                changed = True
        if changed:
            self.db.commit()

    def check(self, category: str) -> tuple[bool, str, int]:
        """Return (allowed, reason, level) for a permission category."""
        self._expire_stale()
        if category in self.RESTRICTED_CATEGORIES:
            return False, f"Category '{category}' is permanently restricted for security.", 3

        perm = self.db.query(Permission).filter(Permission.category == category).first()
        if not perm:
            return False, f"Unknown permission category '{category}'.", 2

        if perm.level >= 3:
            return False, f"Category '{category}' is restricted.", 3

        if perm.status == "approved":
            return True, f"Permission '{category}' is approved ({perm.scope}).", perm.level

        return False, f"Permission '{category}' requires explicit approval (current status: {perm.status}).", perm.level

    def approve(
        self,
        permission_id: str,
        scope: str = "session",
        duration_minutes: Optional[int] = None,
    ) -> Permission:
        perm = self.db.get(Permission, permission_id)
        if not perm:
            raise ValueError(f"Permission '{permission_id}' not found.")
        if perm.level >= 3 or perm.category in self.RESTRICTED_CATEGORIES:
            log_activity(
                self.db,
                category="permission",
                action="approve_blocked",
                details=f"Blocked attempt to approve restricted permission '{perm.category}'.",
                level="warning",
                status="blocked",
            )
            raise PermissionError(f"Restricted permission '{perm.category}' cannot be approved.")

        perm.status = "approved"
        perm.scope = scope
        if duration_minutes:
            perm.expires_at = datetime.now(timezone.utc) + timedelta(minutes=duration_minutes)
        else:
            perm.expires_at = None
        self.db.commit()
        self.db.refresh(perm)

        log_activity(
            self.db,
            category="permission",
            action="permission_approved",
            details=f"Approved '{perm.category}' (scope={scope}).",
            level="success",
            status="approved",
        )
        return perm

    def revoke(self, permission_id: str) -> Permission:
        perm = self.db.get(Permission, permission_id)
        if not perm:
            raise ValueError(f"Permission '{permission_id}' not found.")
        perm.status = "revoked"
        perm.expires_at = None
        self.db.commit()
        self.db.refresh(perm)

        log_activity(
            self.db,
            category="permission",
            action="permission_revoked",
            details=f"Revoked '{perm.category}'.",
            level="warning",
            status="revoked",
        )
        return perm
