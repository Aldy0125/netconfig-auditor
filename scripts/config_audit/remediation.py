"""Safe, non-executing FRR remediation planner."""

from dataclasses import dataclass
from enum import StrEnum

from scripts.config_audit.drift_detector import analyze_drift
from scripts.config_audit.models import (
    AuditStatus,
    ChangeType,
    NormalizedConfig,
)

from scripts.config_audit.remediation_policy import (
    PolicyDecision,
    RemediationOperation,
    RemediationPolicy,
)


class RemediationPlanStatus(StrEnum):
    COMPLIANT = "compliant"
    READY = "ready"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class PlannedAction:
    operation: RemediationOperation
    path: tuple[str, ...]
    command: str
    change_type: ChangeType
    policy_decision: PolicyDecision


@dataclass(frozen=True, slots=True)
class RemediationPlan:
    status: RemediationPlanStatus
    desired_sha256: str
    actual_sha256: str
    actions: tuple[PlannedAction, ...]
    requires_approval: bool

    @property
    def total_actions(self) -> int:
        return len(self.actions)

    @property
    def blocked_actions(self) -> int:
        return sum(
            not action.policy_decision.allowed
            for action in self.actions
        )

    @property
    def is_compliant(self) -> bool:
        return self.status == RemediationPlanStatus.COMPLIANT

    @property
    def is_blocked(self) -> bool:
        return self.status == RemediationPlanStatus.BLOCKED


def _create_action(change, operation, command, policy):
    decision = policy.evaluate(
        operation=operation,
        path=change.path,
        command=command,
    )

    return PlannedAction(
        operation=operation,
        path=change.path,
        command=command,
        change_type=change.change_type,
        policy_decision=decision,
    )


def build_remediation_plan(
    desired: NormalizedConfig,
    actual: NormalizedConfig,
    policy: RemediationPolicy,
) -> RemediationPlan:
    """Build a policy-checked remediation plan without execution."""

    if not isinstance(desired, NormalizedConfig):
        raise TypeError("desired must be a NormalizedConfig.")

    if not isinstance(actual, NormalizedConfig):
        raise TypeError("actual must be a NormalizedConfig.")

    if not isinstance(policy, RemediationPolicy):
        raise TypeError("policy must be a RemediationPolicy.")

    drift = analyze_drift(desired, actual)

    actions = []

    for change in drift.changes:

        if change.change_type == ChangeType.ADDED:
            actions.append(
                _create_action(
                    change,
                    RemediationOperation.REMOVE,
                    change.command,
                    policy,
                )
            )

        elif change.change_type == ChangeType.REMOVED:
            actions.append(
                _create_action(
                    change,
                    RemediationOperation.ADD,
                    change.command,
                    policy,
                )
            )

        elif change.change_type == ChangeType.MODIFIED:
            if not change.previous_command:
                raise ValueError(
                    "Modified change requires previous_command."
                )

            # Remove actual command first.
            actions.append(
                _create_action(
                    change,
                    RemediationOperation.REMOVE,
                    change.command,
                    policy,
                )
            )

            # Add desired command second.
            actions.append(
                _create_action(
                    change,
                    RemediationOperation.ADD,
                    change.previous_command,
                    policy,
                )
            )

    if not actions:
        status = RemediationPlanStatus.COMPLIANT

    elif any(
        not action.policy_decision.allowed
        for action in actions
    ):
        status = RemediationPlanStatus.BLOCKED

    else:
        status = RemediationPlanStatus.READY

    return RemediationPlan(
        status=status,
        desired_sha256=drift.desired_sha256,
        actual_sha256=drift.actual_sha256,
        actions=tuple(actions),
        requires_approval=bool(actions) and policy.require_approval,
    )
