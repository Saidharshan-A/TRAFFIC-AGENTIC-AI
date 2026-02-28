from __future__ import annotations

from datetime import datetime
from typing import Optional

from .models import ActionResult, DecisionPlan


class ActionAgent:
    """Applies signal timing plans (simulation)."""

    def __init__(self) -> None:
        self.active_plan: Optional[DecisionPlan] = None

    def execute(self, plan: DecisionPlan) -> ActionResult:
        self.active_plan = plan
        applied_at = datetime.utcnow()
        status = "APPLIED"
        return ActionResult(
            plan_id=plan.plan_id,
            applied_at=applied_at,
            status=status,
            active_plan=plan,
        )
