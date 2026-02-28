from __future__ import annotations

from typing import List, Optional

from .models import DecisionPlan, LearningReport, PerceptionState


class LearningAgent:
    """Scores effectiveness of the previous plan versus new congestion."""

    def __init__(self, history_limit: int = 20, improvement_threshold: float = 0.05) -> None:
        self.history: List[float] = []
        self.history_limit = history_limit
        self.improvement_threshold = improvement_threshold

    def _score(self, prev: PerceptionState, current: PerceptionState) -> float:
        prev_avg = sum(prev.lane_counts) / len(prev.lane_counts)
        curr_avg = sum(current.lane_counts) / len(current.lane_counts)
        if prev_avg == 0:
            return 1.0 if curr_avg == 0 else 0.0
        delta = prev_avg - curr_avg
        normalized = max(-1.0, min(1.0, delta / prev_avg))
        return round((normalized + 1) / 2, 2)

    def evaluate(
        self,
        previous_state: Optional[PerceptionState],
        current_state: PerceptionState,
        previous_plan: Optional[DecisionPlan],
    ) -> Optional[LearningReport]:
        if previous_state is None or previous_plan is None:
            return None
        score = self._score(previous_state, current_state)
        verdict: str
        delta = score - 0.5
        if score > 0.5 + self.improvement_threshold:
            verdict = "IMPROVED"
        elif score < 0.5 - self.improvement_threshold:
            verdict = "REGRESSED"
        else:
            verdict = "UNCHANGED"
        if delta > 0.1:
            recommendation = "Keep allocation; consider slight green taper on cleared lanes."
        elif delta < -0.1:
            recommendation = "Increase green on congested lanes and shorten red phases."
        else:
            recommendation = "Hold steady and monitor next cycle."
        self.history.append(score)
        if len(self.history) > self.history_limit:
            self.history.pop(0)
        return LearningReport(
            verdict=verdict,
            effectiveness=score,
            delta=round(delta, 2),
            recommendation=recommendation,
            history=list(self.history),
        )
