"""Workflow execution engine with dry-run mode and emergency stop awareness."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.models import Task, Workflow
from app.monitoring.system import collect_system_status
from app.permissions.manager import PermissionManager, log_activity
from app.services.emergency_stop import emergency_stop
from app.tools.app_controller import AppController
from app.tools.file_manager import SafeFileManager


def run_workflow(db: Session, workflow_id: str, dry_run: bool = False) -> dict:
    wf = db.get(Workflow, workflow_id)
    if not wf:
        raise ValueError(f"Workflow '{workflow_id}' not found.")
    if not wf.enabled:
        raise ValueError(f"Workflow '{wf.name}' is disabled.")
    if emergency_stop.is_active:
        raise RuntimeError("Emergency stop is active. Clear it before running workflows.")

    perm_mgr = PermissionManager(db)
    required = json.loads(wf.required_permissions_json or "[]")
    missing = []
    for cat in required:
        allowed, reason, _ = perm_mgr.check(cat)
        if not allowed and not dry_run:
            missing.append({"category": cat, "reason": reason})

    if missing:
        return {
            "success": False,
            "status": "waiting_approval",
            "workflow_id": wf.id,
            "workflow_name": wf.name,
            "missing_permissions": missing,
            "steps_executed": [],
            "message": f"Workflow '{wf.name}' requires approval for: {', '.join(m['category'] for m in missing)}.",
        }

    task = Task(
        id=f"task-{uuid.uuid4().hex[:10]}",
        title=f"Workflow: {wf.name}",
        intent="run_workflow",
        status="running",
        progress=0,
        plan_json=json.dumps([{"action": s.action, "target": s.target, "description": s.description} for s in wf.steps]),
    )
    db.add(task)
    db.commit()

    app_ctrl = AppController(db)
    file_mgr = SafeFileManager(db)
    settings = get_settings()
    step_results: list[dict] = []
    total = max(len(wf.steps), 1)

    for idx, step in enumerate(wf.steps, start=1):
        if emergency_stop.is_active:
            task.status = "cancelled"
            task.error_message = "Workflow halted by Emergency Stop."
            db.commit()
            return {
                "success": False,
                "status": "cancelled",
                "task_id": task.id,
                "workflow_id": wf.id,
                "steps_executed": step_results,
                "message": "Workflow cancelled by Emergency Stop.",
            }

        if dry_run:
            step_results.append({"step": idx, "action": step.action, "target": step.target, "status": "dry_run", "detail": step.description})
        elif step.action == "open_app":
            res = app_ctrl.open_app(step.target)
            step_results.append({"step": idx, "action": step.action, "target": step.target, "status": res["status"], "detail": res["message"]})
        elif step.action == "system_snapshot":
            snap = collect_system_status(settings.ultron_ai_provider, "active", emergency_stop.is_active)
            step_results.append({
                "step": idx,
                "action": step.action,
                "target": step.target,
                "status": "completed",
                "detail": f"CPU {snap['cpu_percent']}%, RAM {snap['ram_percent']}% ({snap['ram_available_gb']} GB free), Disk {snap['disk_percent']}%",
            })
        elif step.action == "create_note":
            note_path = settings.workspace_dir_path / step.target
            note_path.write_text(
                f"# Study Session Checklist\n\nGenerated: {datetime.now(timezone.utc).isoformat()}\n\n- [ ] Review key topics\n- [ ] Take notes\n- [ ] Summarize action items\n",
                encoding="utf-8",
            )
            step_results.append({"step": idx, "action": step.action, "target": step.target, "status": "completed", "detail": f"Created note {step.target} in workspace."})
        elif step.action == "scan_workspace":
            files = file_mgr.search(limit=50)
            step_results.append({"step": idx, "action": step.action, "target": step.target, "status": "completed", "detail": f"Found {len(files)} item(s) in authorized workspace."})
        elif step.action == "suggest_categories":
            files = [f for f in file_mgr.search(limit=50) if not f["is_dir"]]
            cats: dict[str, int] = {}
            for f in files:
                ext = f["extension"] or "other"
                cats[ext] = cats.get(ext, 0) + 1
            step_results.append({"step": idx, "action": step.action, "target": step.target, "status": "dry_run_proposal", "detail": f"Proposed categories: {cats}"})
        else:
            params = json.loads(step.parameters_json or "{}")
            step_results.append({"step": idx, "action": step.action, "target": step.target, "status": "completed", "detail": params.get("message", step.description)})

        task.progress = int((idx / total) * 100)
        db.commit()

    task.status = "completed"
    task.progress = 100
    task.result_json = json.dumps({"steps": step_results})
    wf.last_run_at = datetime.now(timezone.utc)
    wf.last_status = "dry_run" if dry_run else "completed"
    db.commit()

    log_activity(db, "workflows", "workflow_executed", f"Executed workflow '{wf.name}' (dry_run={dry_run}).", "success")
    return {
        "success": True,
        "status": task.status,
        "task_id": task.id,
        "workflow_id": wf.id,
        "workflow_name": wf.name,
        "dry_run": dry_run,
        "steps_executed": step_results,
        "message": f"Workflow '{wf.name}' finished ({'dry-run' if dry_run else 'completed'}).",
    }
