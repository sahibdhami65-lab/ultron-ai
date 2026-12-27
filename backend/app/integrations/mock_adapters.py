"""Mock communication and calendar adapters with explicit approval enforcement."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.database.models import MessageDraft
from app.permissions.manager import log_activity


def create_message_draft(
    db: Session,
    channel: str,
    recipient: str,
    subject: str,
    body: str,
) -> MessageDraft:
    draft = MessageDraft(
        id=f"msg-{uuid.uuid4().hex[:10]}",
        channel=channel,
        recipient=recipient.strip(),
        subject=subject.strip(),
        body=body.strip(),
        status="draft",
        integration_mode="mock",
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    log_activity(db, "communications", "draft_created", f"Drafted {channel} message to '{recipient}'.", "info")
    return draft


def send_message_draft(db: Session, draft_id: str, confirm: bool = False) -> dict:
    draft = db.get(MessageDraft, draft_id)
    if not draft:
        raise ValueError(f"Draft '{draft_id}' not found.")
    if not confirm:
        log_activity(db, "communications", "send_blocked", f"Blocked unconfirmed send for draft '{draft_id}'.", "warning", "confirmation_required")
        return {
            "sent": False,
            "requires_confirmation": True,
            "status": "confirmation_required",
            "message": f"Explicit confirmation required before sending message to {draft.recipient}.",
            "draft": draft,
        }
    draft.status = "sent"
    draft.sent_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(draft)
    log_activity(db, "communications", "message_sent_mock", f"[MOCK] Sent {draft.channel} message to '{draft.recipient}'.", "success", "sent")
    return {
        "sent": True,
        "requires_confirmation": False,
        "status": "sent",
        "integration_mode": "mock",
        "message": f"[MOCK ADAPTER] Message to {draft.recipient} recorded as sent (no external network send occurred).",
        "draft": draft,
    }


def get_mock_calendar_events() -> list[dict]:
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    return [
        {
            "id": "evt-001",
            "title": "ULTRON Architecture Review",
            "start_time": (now + timedelta(hours=2)).isoformat(),
            "end_time": (now + timedelta(hours=3)).isoformat(),
            "organizer": "You (Local Calendar)",
            "platform": "Google Meet (MOCK)",
            "meeting_link": "https://meet.google.com/example-placeholder",
            "agenda": [
                "Verify local AI provider latency on RTX 2050",
                "Review permission allowlist policies",
                "Plan Windows installer smoke test",
            ],
            "source": "MOCK",
        },
        {
            "id": "evt-002",
            "title": "Weekly Study & Research Sync",
            "start_time": (now + timedelta(days=1, hours=4)).isoformat(),
            "end_time": (now + timedelta(days=1, hours=5)).isoformat(),
            "organizer": "You (Local Calendar)",
            "platform": "Microsoft Teams (MOCK)",
            "meeting_link": "https://teams.microsoft.com/example-placeholder",
            "agenda": [
                "Summarize approved notes from workspace",
                "Capture action items and follow-up drafts",
            ],
            "source": "MOCK",
        },
    ]
