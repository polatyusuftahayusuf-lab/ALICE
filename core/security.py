"""Security and approval primitives for system actions."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from config.settings import SecuritySettings


class RiskLevel(str, Enum):
    SAFE = "safe"
    CONFIRMATION_REQUIRED = "confirmation_required"
    DANGEROUS = "dangerous"


class ApprovalStatus(str, Enum):
    APPROVED = "approved"
    DENIED = "denied"
    NEEDS_CONFIRMATION = "needs_confirmation"


@dataclass(frozen=True)
class CommandRequest:
    command: tuple[str, ...]
    reason: str
    risk_level: str = RiskLevel.CONFIRMATION_REQUIRED.value


@dataclass(frozen=True)
class ApprovalDecision:
    status: ApprovalStatus
    reason: str


class SecurityManager:
    """Central place for safety decisions before system-level actions."""

    def __init__(self, settings: SecuritySettings) -> None:
        self.settings = settings

    def evaluate_command(self, request: CommandRequest) -> ApprovalDecision:
        """Evaluate whether a command may be executed.

        This first-stage implementation never executes commands. It only
        returns the decision that a future executor must honor.
        """
        risk_level = RiskLevel(request.risk_level)
        if risk_level == RiskLevel.SAFE:
            return ApprovalDecision(
                status=ApprovalStatus.APPROVED,
                reason=f"Safe operation approved for: {request.reason}",
            )

        if risk_level == RiskLevel.DANGEROUS:
            return ApprovalDecision(
                status=ApprovalStatus.DENIED,
                reason="Dangerous operation is blocked.",
            )

        if not self.settings.allow_shell_execution:
            return ApprovalDecision(
                status=ApprovalStatus.DENIED,
                reason="Shell execution is disabled in configuration.",
            )

        if self.settings.require_confirmation:
            return ApprovalDecision(
                status=ApprovalStatus.NEEDS_CONFIRMATION,
                reason="User confirmation is required before execution.",
            )

        return ApprovalDecision(
            status=ApprovalStatus.APPROVED,
            reason=f"Command approved for: {request.reason}",
        )
