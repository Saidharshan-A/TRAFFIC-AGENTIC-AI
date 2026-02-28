from __future__ import annotations

from typing import List, Optional

from .models import DecisionPlan, LaneTiming, PerceptionState, ReasoningReport


class DecisionAgent:
    """Determines per-lane signal timing plans."""

    def __init__(self, base_cycle_seconds: int = 60) -> None:
        self.base_cycle_seconds = base_cycle_seconds

    def _default_plan(self, state: PerceptionState) -> List[LaneTiming]:
        equal_green = max(8, self.base_cycle_seconds // (len(state.lane_counts) * 2))
        lane_timings = []
        for idx in range(len(state.lane_counts)):
            lane_timings.append(
                LaneTiming(
                    lane_id=idx,
                    green=equal_green,
                    yellow=4,
                    red=self.base_cycle_seconds - equal_green - 4,
                )
            )
        return lane_timings

    def _redistribute(self, state: PerceptionState, risk: str, emergency_lane: Optional[int]) -> List[LaneTiming]:
        total_counts = sum(state.lane_counts)
        lane_weights = []
        for idx, count in enumerate(state.lane_counts):
            weight = (count / total_counts) if total_counts else 1 / len(state.lane_counts)
            if emergency_lane is not None and idx == emergency_lane:
                weight *= 1.3
            if risk == "HIGH":
                weight *= 1.2
            lane_weights.append(weight)
        weight_sum = sum(lane_weights) or 1.0
        lane_timings: List[LaneTiming] = []
        for idx, weight in enumerate(lane_weights):
            green = max(8, int(self.base_cycle_seconds * (weight / weight_sum) * 0.8))
            yellow = 4
            red = max(5, self.base_cycle_seconds - green - yellow)
            lane_timings.append(LaneTiming(lane_id=idx, green=green, yellow=yellow, red=red))
        return lane_timings

    def decide(
        self,
        state: PerceptionState,
        reasoning: ReasoningReport,
        previous_plan: Optional[DecisionPlan],
    ) -> DecisionPlan:
        if reasoning.risk_level == "LOW" and previous_plan is not None:
            lane_timings = previous_plan.lane_timings
            rationale = "Risk low; maintaining prior stable plan."
        else:
            lane_timings = self._redistribute(
                state=state,
                risk=reasoning.risk_level,
                emergency_lane=state.emergency_lane,
            )
            rationale = (
                f"Risk {reasoning.risk_level}; reallocating green time to heavier lanes"
                f"{' with emergency preference' if state.emergency_lane is not None else ''}."
            )
        plan_id = f"cycle-{state.cycle}"
        return DecisionPlan(
            plan_id=plan_id,
            cycle=state.cycle,
            risk_level=reasoning.risk_level,
            rationale=rationale,
            lane_timings=lane_timings,
            emergency_lane=state.emergency_lane,
        )
