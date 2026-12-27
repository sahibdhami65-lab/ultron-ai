"""Lightweight real system resource monitoring via psutil."""
from __future__ import annotations

import shutil
import subprocess
import time
from datetime import datetime, timezone
from typing import Optional

import psutil

_START_TIME = time.monotonic()


def detect_gpu_info() -> Optional[str]:
    """Probe NVIDIA GPU via nvidia-smi if available without blocking."""
    nvidia_smi = shutil.which("nvidia-smi")
    if not nvidia_smi:
        return None
    try:
        out = subprocess.check_output(
            [nvidia_smi, "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader,nounits"],
            stderr=subprocess.DEVNULL,
            timeout=1.5,
            text=True,
        ).strip()
        if out:
            line = out.splitlines()[0]
            parts = [p.strip() for p in line.split(",")]
            if len(parts) == 3:
                return f"{parts[0]} ({parts[1]} / {parts[2]} MiB VRAM)"
            return line
    except Exception:
        return None
    return None


def collect_system_status(
    ai_provider: str,
    ai_provider_status: str,
    emergency_stop_active: bool,
) -> dict:
    """Collect real CPU, RAM, Disk, Network, and process telemetry."""
    cpu = psutil.cpu_percent(interval=0.05)
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    net = psutil.net_io_counters()

    try:
        proc_count = len(psutil.pids())
    except Exception:
        proc_count = 0

    return {
        "cpu_percent": round(cpu, 1),
        "cpu_count": psutil.cpu_count(logical=True) or 1,
        "ram_percent": round(vm.percent, 1),
        "ram_used_gb": round(vm.used / (1024 ** 3), 2),
        "ram_total_gb": round(vm.total / (1024 ** 3), 2),
        "ram_available_gb": round(vm.available / (1024 ** 3), 2),
        "disk_percent": round(disk.percent, 1),
        "disk_used_gb": round(disk.used / (1024 ** 3), 2),
        "disk_total_gb": round(disk.total / (1024 ** 3), 2),
        "network_sent_mb": round(net.bytes_sent / (1024 ** 2), 2),
        "network_recv_mb": round(net.bytes_recv / (1024 ** 2), 2),
        "running_processes": proc_count,
        "gpu_info": detect_gpu_info(),
        "backend_status": "online",
        "ai_provider": ai_provider,
        "ai_provider_status": ai_provider_status,
        "emergency_stop_active": emergency_stop_active,
        "uptime_seconds": round(time.monotonic() - _START_TIME, 1),
        "timestamp": datetime.now(timezone.utc),
    }
