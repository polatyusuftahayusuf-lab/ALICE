"""Linux system control skill for ALICE."""

from __future__ import annotations

import os
import platform
import shlex
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from core.security import ApprovalStatus, CommandRequest, RiskLevel
from skills.base import Skill


@dataclass(frozen=True)
class SystemStatus:
    """Safe system status snapshot."""

    operating_system: str
    kernel: str
    cpu_model: str | None
    cpu_count: int | None
    load_average: tuple[float, float, float] | None
    memory_total_mb: int | None
    memory_available_mb: int | None
    memory_used_percent: float | None
    disk_total_gb: float | None
    disk_free_gb: float | None
    disk_used_percent: float | None
    gpu: str | None


class SystemSkill(Skill):
    """Read Linux system information and run tightly controlled safe actions."""

    name = "system"
    description = "Safe Linux system information and application control."
    _SAFE_COMMANDS: set[tuple[str, ...]] = {
        ("ps", "-eo", "pid,comm", "--no-headers"),
        ("lspci",),
    }

    def execute(self, **kwargs: Any) -> dict[str, Any]:
        """Execute a supported system intent."""
        intent = str(kwargs.get("intent", "system_status"))
        entities = dict(kwargs.get("entities", {}))

        if intent in {"system_status", "system_info"}:
            return self._system_info()
        if intent == "list_processes":
            return self._list_processes()
        if intent == "open_application":
            return self._open_application(str(entities.get("application", "")))
        if intent == "shutdown":
            return self._blocked_power_action(str(entities.get("action", "shutdown")))

        raise ValueError(f"Unsupported system intent: {intent}")

    def _system_info(self) -> dict[str, Any]:
        self._approve_safe_action(("system_info",), "Read system information")
        status = self._collect_status()
        return {
            "status": "ok",
            "message": "System information collected.",
            "system": asdict(status),
        }

    def _list_processes(self) -> dict[str, Any]:
        command = ("ps", "-eo", "pid,comm", "--no-headers")
        self._approve_safe_action(command, "List running processes")
        completed = self._run_whitelisted_command(command)
        processes = []
        for line in completed.stdout.splitlines()[:100]:
            parts = line.strip().split(None, 1)
            if len(parts) == 2:
                processes.append({"pid": int(parts[0]), "command": parts[1]})

        return {
            "status": "ok",
            "message": "Running processes listed.",
            "processes": processes,
        }

    def _open_application(self, application: str) -> dict[str, Any]:
        if not application.strip():
            raise ValueError("Application name cannot be empty.")

        command = self._application_command(application)
        self._approve_safe_action(command, f"Open application: {application}")
        self._ensure_command_available(command[0])

        process = subprocess.Popen(  # noqa: S603 - command is config-whitelisted and shell=False.
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        try:
            process.wait(timeout=0.1)
        except subprocess.TimeoutExpired:
            pass

        self._log_info("Opened application %s with command %s", application, command)
        return {
            "status": "ok",
            "message": f"Application launch requested: {application}",
            "application": application,
            "command": command,
            "pid": process.pid,
        }

    def _blocked_power_action(self, action: str) -> dict[str, Any]:
        command = ("systemctl", "poweroff" if action == "shutdown" else "reboot")
        decision = self._security_decision(
            command=command,
            reason=f"Power action requested: {action}",
            risk_level=RiskLevel.CONFIRMATION_REQUIRED,
        )
        return {
            "status": "confirmation_required",
            "message": decision.reason,
            "action": action,
            "approved": decision.status == ApprovalStatus.APPROVED,
        }

    def _collect_status(self) -> SystemStatus:
        memory_info = self._memory_info()
        disk_info = self._disk_info()
        return SystemStatus(
            operating_system=platform.platform(),
            kernel=platform.release(),
            cpu_model=self._cpu_model(),
            cpu_count=os.cpu_count(),
            load_average=self._load_average(),
            memory_total_mb=memory_info.get("total_mb"),
            memory_available_mb=memory_info.get("available_mb"),
            memory_used_percent=memory_info.get("used_percent"),
            disk_total_gb=disk_info.get("total_gb"),
            disk_free_gb=disk_info.get("free_gb"),
            disk_used_percent=disk_info.get("used_percent"),
            gpu=self._gpu_info(),
        )

    def _run_whitelisted_command(
        self,
        command: tuple[str, ...],
        timeout: float = 5.0,
    ) -> subprocess.CompletedProcess[str]:
        if command not in self._SAFE_COMMANDS:
            raise PermissionError(f"Command is not whitelisted: {command}")
        self._ensure_command_available(command[0])
        return subprocess.run(  # noqa: S603 - exact tuple is whitelist-checked.
            command,
            check=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    def _application_command(self, application: str) -> tuple[str, ...]:
        self._require_context()
        configured = self.context.settings.applications.applications
        normalized = application.strip().lower()
        command = configured.get(normalized)
        if command is None:
            raise PermissionError(f"Application is not whitelisted: {application}")

        parts = tuple(shlex.split(command))
        if not parts:
            raise ValueError(f"Application command is empty: {application}")
        return parts

    def _approve_safe_action(self, command: tuple[str, ...], reason: str) -> None:
        decision = self._security_decision(
            command=command,
            reason=reason,
            risk_level=RiskLevel.SAFE,
        )
        if decision.status != ApprovalStatus.APPROVED:
            raise PermissionError(decision.reason)

    def _security_decision(
        self,
        command: tuple[str, ...],
        reason: str,
        risk_level: RiskLevel,
    ) -> Any:
        self._require_context()
        return self.context.security.evaluate_command(
            CommandRequest(
                command=command,
                reason=reason,
                risk_level=risk_level.value,
            )
        )

    def _require_context(self) -> None:
        if self.context is None:
            raise RuntimeError("SystemSkill is not initialized with a SkillContext.")

    def _log_info(self, message: str, *args: Any) -> None:
        if self.context is not None:
            self.context.logger.info(message, *args)

    @staticmethod
    def _ensure_command_available(command: str) -> None:
        if shutil.which(command) is None:
            raise FileNotFoundError(f"Command is not available on PATH: {command}")

    @staticmethod
    def _load_average() -> tuple[float, float, float] | None:
        if not hasattr(os, "getloadavg"):
            return None
        return tuple(round(value, 2) for value in os.getloadavg())

    @staticmethod
    def _cpu_model() -> str | None:
        cpuinfo = Path("/proc/cpuinfo")
        if not cpuinfo.exists():
            return platform.processor() or None

        with cpuinfo.open("r", encoding="utf-8") as file:
            for line in file:
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
        return platform.processor() or None

    @staticmethod
    def _memory_info() -> dict[str, Any]:
        meminfo_path = Path("/proc/meminfo")
        if not meminfo_path.exists():
            return {"total_mb": None, "available_mb": None, "used_percent": None}

        values: dict[str, int] = {}
        with meminfo_path.open("r", encoding="utf-8") as meminfo:
            for line in meminfo:
                key, raw_value = line.split(":", 1)
                parts = raw_value.strip().split()
                if parts and parts[0].isdigit():
                    values[key] = int(parts[0])

        total_kb = values.get("MemTotal")
        available_kb = values.get("MemAvailable")
        if total_kb is None or available_kb is None or total_kb == 0:
            return {"total_mb": None, "available_mb": None, "used_percent": None}

        used_kb = total_kb - available_kb
        return {
            "total_mb": total_kb // 1024,
            "available_mb": available_kb // 1024,
            "used_percent": round((used_kb / total_kb) * 100, 2),
        }

    @staticmethod
    def _disk_info() -> dict[str, Any]:
        try:
            usage = shutil.disk_usage("/")
        except OSError:
            return {"total_gb": None, "free_gb": None, "used_percent": None}

        used = usage.total - usage.free
        return {
            "total_gb": round(usage.total / (1024**3), 2),
            "free_gb": round(usage.free / (1024**3), 2),
            "used_percent": round((used / usage.total) * 100, 2)
            if usage.total
            else None,
        }

    def _gpu_info(self) -> str | None:
        if shutil.which("lspci") is None:
            return None
        try:
            completed = self._run_whitelisted_command(("lspci",))
        except (subprocess.SubprocessError, OSError, PermissionError):
            return None

        gpu_lines = [
            line
            for line in completed.stdout.splitlines()
            if any(term in line.lower() for term in {"vga", "3d controller", "display"})
        ]
        return "; ".join(gpu_lines) if gpu_lines else None
