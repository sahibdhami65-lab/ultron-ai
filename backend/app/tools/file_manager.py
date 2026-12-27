"""Safe file manager with canonical path resolution and traversal protection."""
from __future__ import annotations

import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.models import AuthorizedFolder
from app.permissions.manager import log_activity

BLOCKED_SYSTEM_PARTS = {
    "windows",
    "system32",
    "syswow64",
    "program files",
    "program files (x86)",
    "/etc",
    "/proc",
    "/sys",
    "/root",
}


class SafeFileManager:
    """Restricts all file reads/writes strictly to authorized canonical directories."""

    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()

    def list_authorized_folders(self) -> list[AuthorizedFolder]:
        return self.db.query(AuthorizedFolder).filter(AuthorizedFolder.approved.is_(True)).all()

    def authorize_folder(self, label: str, raw_path: str, access_level: str = "read") -> AuthorizedFolder:
        canonical = Path(raw_path).expanduser().resolve()
        lower_str = str(canonical).lower()
        for blocked in BLOCKED_SYSTEM_PARTS:
            if blocked in lower_str.split("/") or blocked in lower_str.split("\\"):
                raise PermissionError(f"Access to system directory '{canonical}' is prohibited.")
        if not canonical.exists() or not canonical.is_dir():
            raise ValueError(f"Directory does not exist: {canonical}")

        existing = self.db.query(AuthorizedFolder).filter(AuthorizedFolder.path == str(canonical)).first()
        if existing:
            existing.access_level = access_level
            existing.approved = True
            self.db.commit()
            self.db.refresh(existing)
            return existing

        folder = AuthorizedFolder(
            id=f"folder-{uuid.uuid4().hex[:10]}",
            label=label.strip(),
            path=str(canonical),
            access_level=access_level,
            approved=True,
        )
        self.db.add(folder)
        self.db.commit()
        self.db.refresh(folder)
        log_activity(self.db, "files", "folder_authorized", f"Authorized folder '{folder.label}' ({access_level}).", "success")
        return folder

    def resolve_safe_path(self, raw_path: str, require_write: bool = False) -> tuple[Path, AuthorizedFolder]:
        """Resolve canonical path and verify it lives inside an authorized folder."""
        if not raw_path or "\x00" in raw_path:
            raise PermissionError("Invalid file path.")

        candidate = Path(raw_path)
        if not candidate.is_absolute():
            candidate = self.settings.workspace_dir_path / candidate
        resolved = candidate.resolve(strict=False)

        for folder in self.list_authorized_folders():
            root = Path(folder.path).resolve(strict=False)
            try:
                resolved.relative_to(root)
            except ValueError:
                continue
            if require_write and folder.access_level != "read_write":
                raise PermissionError(f"Folder '{folder.label}' is authorized as read-only.")
            return resolved, folder

        raise PermissionError(f"Access denied: '{raw_path}' is outside all authorized directories.")

    def search(
        self,
        query: str = "",
        extension: Optional[str] = None,
        folder_id: Optional[str] = None,
        limit: int = 100,
    ) -> list[dict]:
        q = query.strip().lower()
        ext = extension.strip().lower().lstrip(".") if extension else None
        folders = self.list_authorized_folders()
        if folder_id:
            folders = [f for f in folders if f.id == folder_id]

        results: list[dict] = []
        for folder in folders:
            root = Path(folder.path).resolve()
            if not root.exists():
                continue
            for item in root.rglob("*"):
                if len(results) >= limit:
                    break
                # Skip hidden dot-files by default
                if any(part.startswith(".") for part in item.relative_to(root).parts):
                    continue
                try:
                    resolved = item.resolve()
                    rel = resolved.relative_to(root)
                except (ValueError, OSError):
                    continue
                if q and q not in item.name.lower():
                    continue
                if ext and (item.is_dir() or item.suffix.lower().lstrip(".") != ext):
                    continue
                try:
                    stat = item.stat()
                except OSError:
                    continue
                results.append(
                    {
                        "name": item.name,
                        "path": str(resolved),
                        "relative_path": str(rel),
                        "is_dir": item.is_dir(),
                        "size_bytes": 0 if item.is_dir() else stat.st_size,
                        "extension": item.suffix.lower(),
                        "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
                    }
                )
        return results

    def preview(self, raw_path: str, max_bytes: int = 16384) -> dict:
        target, _ = self.resolve_safe_path(raw_path, require_write=False)
        if not target.exists() or not target.is_file():
            raise FileNotFoundError(f"File not found: {target.name}")
        allowed_text_exts = {".txt", ".md", ".json", ".csv", ".log", ".py", ".ts", ".tsx", ".js", ".yaml", ".yml"}
        if target.suffix.lower() not in allowed_text_exts:
            return {"name": target.name, "previewable": False, "content": "", "note": "Binary or unsupported preview format."}
        content = target.read_text(encoding="utf-8", errors="replace")[:max_bytes]
        return {"name": target.name, "previewable": True, "content": content, "size_bytes": target.stat().st_size}

    def perform_operation(
        self,
        operation: str,
        source: str,
        destination: Optional[str] = None,
        new_name: Optional[str] = None,
        confirm: bool = False,
    ) -> dict:
        src, _ = self.resolve_safe_path(source, require_write=True)

        if operation == "mkdir":
            preview_msg = f"Create directory '{src.name}' inside approved workspace."
            if not confirm:
                return {"executed": False, "requires_confirmation": True, "preview": preview_msg}
            src.mkdir(parents=True, exist_ok=True)
            log_activity(self.db, "files", "mkdir", preview_msg, "success")
            return {"executed": True, "operation": "mkdir", "path": str(src), "message": preview_msg}

        if not src.exists():
            raise FileNotFoundError(f"Source not found: {source}")

        if operation == "rename":
            if not new_name or "/" in new_name or "\\" in new_name or ".." in new_name:
                raise ValueError("Invalid new filename.")
            dest = src.parent / new_name
            self.resolve_safe_path(str(dest), require_write=True)
            preview_msg = f"Rename '{src.name}' to '{new_name}'."
            if not confirm:
                return {"executed": False, "requires_confirmation": True, "preview": preview_msg}
            src.rename(dest)
            log_activity(self.db, "files", "rename", preview_msg, "success")
            return {"executed": True, "operation": "rename", "path": str(dest), "message": preview_msg}

        if operation in ("copy", "move"):
            if not destination:
                raise ValueError("Destination path is required.")
            dest, _ = self.resolve_safe_path(destination, require_write=True)
            preview_msg = f"{operation.title()} '{src.name}' to '{dest.name}'."
            if not confirm:
                return {"executed": False, "requires_confirmation": True, "preview": preview_msg}
            dest.parent.mkdir(parents=True, exist_ok=True)
            if operation == "copy":
                if src.is_dir():
                    shutil.copytree(src, dest, dirs_exist_ok=True)
                else:
                    shutil.copy2(src, dest)
            else:
                shutil.move(str(src), str(dest))
            log_activity(self.db, "files", operation, preview_msg, "success")
            return {"executed": True, "operation": operation, "path": str(dest), "message": preview_msg}

        raise ValueError(f"Unsupported file operation: {operation}")
