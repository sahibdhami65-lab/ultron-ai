"""Modular AI provider abstraction: Offline, Ollama, LM Studio, Gemini, and Mock."""
from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import Any, Optional

import httpx

from app.config import get_settings
from app.models.schemas import StructuredPlan


class BaseAIProvider(ABC):
    name: str

    @abstractmethod
    async def test_connection(self) -> dict[str, Any]:
        """Verify provider reachability without downloading models."""

    @abstractmethod
    async def list_models(self) -> list[str]:
        """Return available model names if supported."""

    @abstractmethod
    async def generate_plan(self, user_text: str, context: str = "") -> tuple[StructuredPlan, str]:
        """Return a validated StructuredPlan and human-readable reply."""


def parse_deterministic_command(user_text: str) -> StructuredPlan:
    """Deterministic offline command parser requiring zero internet or LLM."""
    text = user_text.strip()
    low = text.lower()

    # Open application intents
    open_match = re.search(r"\b(open|launch|start|run)\s+(?:the\s+|my\s+)?([a-z0-9\s]+)", low)
    if open_match:
        target_raw = open_match.group(2).strip(" .!?")
        alias_map = {
            "notepad": "notepad",
            "notes": "notepad",
            "text editor": "notepad",
            "calculator": "calculator",
            "calc": "calculator",
            "file explorer": "explorer",
            "explorer": "explorer",
            "files": "explorer",
            "browser": "edge",
            "edge": "edge",
            "microsoft edge": "edge",
            "chrome": "chrome",
            "google chrome": "chrome",
            "paint": "paint",
            "settings": "settings",
            "windows settings": "settings",
        }
        for key, app_id in alias_map.items():
            if key == target_raw or target_raw.startswith(key):
                return StructuredPlan(
                    intent="open_application",
                    target=app_id,
                    arguments={},
                    explanation=f"Open the approved {app_id.title()} application.",
                    requires_approval=False,
                    permission_category="app_launch",
                )

    # Focus window
    if "focus" in low or "bring" in low and "front" in low:
        for app_id in ("notepad", "calculator", "explorer", "edge", "chrome", "paint"):
            if app_id in low:
                return StructuredPlan(
                    intent="focus_application",
                    target=app_id,
                    arguments={},
                    explanation=f"Bring approved window '{app_id}' to the front.",
                    requires_approval=False,
                    permission_category="app_launch",
                )

    # Close application (always requires explicit confirmation)
    close_match = re.search(r"\b(close|quit|exit)\s+(?:the\s+)?([a-z0-9]+)", low)
    if close_match:
        target_raw = close_match.group(2).strip()
        if target_raw in ("notepad", "calculator", "calc", "explorer", "edge", "chrome", "paint"):
            mapped = "calculator" if target_raw == "calc" else target_raw
            return StructuredPlan(
                intent="close_application",
                target=mapped,
                arguments={"confirm": False},
                explanation=f"Request confirmation before closing {mapped.title()} to protect unsaved work.",
                requires_approval=True,
                permission_category="app_launch",
            )

    # System status
    if any(k in low for k in ("system status", "cpu", "ram", "memory usage", "disk", "gpu", "resources")):
        return StructuredPlan(
            intent="system_status",
            target="system",
            arguments={},
            explanation="Retrieve real-time CPU, RAM, disk, network, and GPU telemetry.",
            requires_approval=False,
            permission_category=None,
        )

    # File search
    if any(k in low for k in ("search file", "find file", "list files", "workspace files")):
        return StructuredPlan(
            intent="search_files",
            target="workspace",
            arguments={"query": ""},
            explanation="List files inside the authorized ULTRON workspace.",
            requires_approval=False,
            permission_category="file_read",
        )

    # Draft message / email
    if any(k in low for k in ("draft email", "draft message", "write email", "send email", "send message")):
        return StructuredPlan(
            intent="draft_message",
            target="email",
            arguments={"raw_request": text},
            explanation="Create a message draft for review. Sending always requires explicit approval.",
            requires_approval=True,
            permission_category="messaging",
        )

    # Calendar / meetings
    if any(k in low for k in ("meeting", "calendar", "schedule", "upcoming")):
        return StructuredPlan(
            intent="calendar_events",
            target="calendar",
            arguments={},
            explanation="Read upcoming calendar events from the configured adapter.",
            requires_approval=False,
            permission_category="calendar_access",
        )

    # Workflows
    if "study mode" in low:
        return StructuredPlan(
            intent="run_workflow",
            target="wf-study-mode",
            arguments={},
            explanation="Launch the Study Mode workflow.",
            requires_approval=False,
            permission_category="app_launch",
        )
    if "gaming" in low:
        return StructuredPlan(
            intent="run_workflow",
            target="wf-gaming-prep",
            arguments={},
            explanation="Launch the Gaming Preparation workflow.",
            requires_approval=False,
            permission_category=None,
        )
    if "organize" in low and ("file" in low or "document" in low):
        return StructuredPlan(
            intent="run_workflow",
            target="wf-doc-organize",
            arguments={"dry_run": True},
            explanation="Preview Document Organization workflow in dry-run mode.",
            requires_approval=False,
            permission_category="file_read",
        )

    # Help
    if low in ("help", "what can you do", "commands"):
        return StructuredPlan(
            intent="help",
            target="assistant",
            arguments={},
            explanation="Display supported offline ULTRON AI commands.",
            requires_approval=False,
        )

    return StructuredPlan(
        intent="chat",
        target="assistant",
        arguments={},
        explanation="Respond conversationally without performing desktop actions.",
        requires_approval=False,
    )


class OfflineProvider(BaseAIProvider):
    name = "offline"

    async def test_connection(self) -> dict[str, Any]:
        return {"provider": self.name, "connected": True, "status": "WORKING", "message": "Deterministic offline engine ready."}

    async def list_models(self) -> list[str]:
        return ["deterministic-offline-v1"]

    async def generate_plan(self, user_text: str, context: str = "") -> tuple[StructuredPlan, str]:
        plan = parse_deterministic_command(user_text)
        reply = plan.explanation
        if plan.intent == "help":
            reply = (
                "Supported offline commands: 'Open Notepad', 'Launch Calculator', 'Open browser', "
                "'System status', 'Search files', 'Draft email', 'Upcoming meetings', "
                "'Run Study Mode', 'Gaming preparation', or 'Organize documents'."
            )
        elif plan.intent == "chat":
            reply = (
                f"Offline mode active. I did not execute a system action for: \"{user_text[:120]}\". "
                "Try a command like 'Open Notepad', 'System status', or connect Ollama/LM Studio in Settings for full natural-language chat."
            )
        return plan, reply


class MockProvider(BaseAIProvider):
    name = "mock"

    async def test_connection(self) -> dict[str, Any]:
        return {"provider": self.name, "connected": True, "status": "MOCK", "message": "Mock testing engine ready."}

    async def list_models(self) -> list[str]:
        return ["mock-test-model"]

    async def generate_plan(self, user_text: str, context: str = "") -> tuple[StructuredPlan, str]:
        plan = parse_deterministic_command(user_text)
        return plan, f"[MOCK] {plan.explanation}"


class OllamaProvider(BaseAIProvider):
    name = "ollama"

    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None):
        s = get_settings()
        self.base_url = (base_url or s.ollama_base_url).rstrip("/")
        self.model = model or s.ollama_model
        self.timeout = s.ultron_ai_timeout_seconds

    async def test_connection(self) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                models = [m.get("name", "") for m in resp.json().get("models", [])]
                return {"provider": self.name, "connected": True, "status": "WORKING", "models": models, "message": f"Connected to Ollama ({len(models)} model(s))."}
        except Exception as exc:
            return {"provider": self.name, "connected": False, "status": "OFFLINE", "models": [], "message": f"Ollama unreachable at {self.base_url}: {exc}"}

    async def list_models(self) -> list[str]:
        res = await self.test_connection()
        return res.get("models", [])

    async def generate_plan(self, user_text: str, context: str = "") -> tuple[StructuredPlan, str]:
        fallback_plan = parse_deterministic_command(user_text)
        if fallback_plan.intent != "chat":
            return fallback_plan, fallback_plan.explanation
        try:
            async with httpx.AsyncClient(timeout=float(self.timeout)) as client:
                resp = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": f"You are ULTRON AI, a concise local desktop assistant. Context: {context}\nUser: {user_text}\nAssistant:",
                        "stream": False,
                    },
                )
                resp.raise_for_status()
                text = resp.json().get("response", "").strip()
                return fallback_plan, text or "Empty response from Ollama."
        except Exception as exc:
            return fallback_plan, f"Ollama unavailable ({exc}). Falling back to offline engine."


class LMStudioProvider(BaseAIProvider):
    name = "lmstudio"

    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None):
        s = get_settings()
        self.base_url = (base_url or s.lmstudio_base_url).rstrip("/")
        self.model = model or s.lmstudio_model
        self.timeout = s.ultron_ai_timeout_seconds

    async def test_connection(self) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/models")
                resp.raise_for_status()
                models = [m.get("id", "") for m in resp.json().get("data", [])]
                return {"provider": self.name, "connected": True, "status": "WORKING", "models": models, "message": f"Connected to LM Studio ({len(models)} model(s))."}
        except Exception as exc:
            return {"provider": self.name, "connected": False, "status": "OFFLINE", "models": [], "message": f"LM Studio unreachable at {self.base_url}: {exc}"}

    async def list_models(self) -> list[str]:
        res = await self.test_connection()
        return res.get("models", [])

    async def generate_plan(self, user_text: str, context: str = "") -> tuple[StructuredPlan, str]:
        fallback_plan = parse_deterministic_command(user_text)
        if fallback_plan.intent != "chat":
            return fallback_plan, fallback_plan.explanation
        try:
            async with httpx.AsyncClient(timeout=float(self.timeout)) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": f"You are ULTRON AI, a concise local desktop assistant. Context: {context}"},
                            {"role": "user", "content": user_text},
                        ],
                        "temperature": get_settings().ultron_ai_temperature,
                    },
                )
                resp.raise_for_status()
                choices = resp.json().get("choices", [])
                text = choices[0]["message"]["content"].strip() if choices else ""
                return fallback_plan, text or "Empty response from LM Studio."
        except Exception as exc:
            return fallback_plan, f"LM Studio unavailable ({exc}). Falling back to offline engine."


class GeminiProvider(BaseAIProvider):
    name = "gemini"

    def __init__(self, model: Optional[str] = None):
        s = get_settings()
        self.api_key = s.gemini_api_key
        self.model = model or s.gemini_model

    async def test_connection(self) -> dict[str, Any]:
        if not self.api_key:
            return {
                "provider": self.name,
                "connected": False,
                "status": "PARTIAL",
                "models": [self.model],
                "message": "GEMINI_API_KEY is not configured in .env. Local offline/Ollama modes remain fully available.",
            }
        return {"provider": self.name, "connected": True, "status": "WORKING", "models": [self.model], "message": "Gemini API key configured."}

    async def list_models(self) -> list[str]:
        return [self.model]

    async def generate_plan(self, user_text: str, context: str = "") -> tuple[StructuredPlan, str]:
        fallback_plan = parse_deterministic_command(user_text)
        if not self.api_key:
            return fallback_plan, "Gemini API key not configured. Using offline engine instead."
        if fallback_plan.intent != "chat":
            return fallback_plan, fallback_plan.explanation
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    url,
                    params={"key": self.api_key},
                    json={"contents": [{"parts": [{"text": f"You are ULTRON AI. {context}\nUser: {user_text}"}]}]},
                )
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return fallback_plan, text.strip()
        except Exception as exc:
            return fallback_plan, f"Gemini request failed ({exc}). Falling back to offline engine."


def get_provider(name: str, base_url: Optional[str] = None, model: Optional[str] = None) -> BaseAIProvider:
    key = (name or "offline").lower().strip()
    if key == "ollama":
        return OllamaProvider(base_url=base_url, model=model)
    if key == "lmstudio":
        return LMStudioProvider(base_url=base_url, model=model)
    if key == "gemini":
        return GeminiProvider(model=model)
    if key == "mock":
        return MockProvider()
    return OfflineProvider()
