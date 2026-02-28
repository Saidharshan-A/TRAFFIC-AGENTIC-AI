from __future__ import annotations

from typing import List, Optional

from .models import PerceptionState, ReasoningReport


class ReasoningAgent:
    """Analyzes congestion trends and assigns risk."""

    def __init__(self, spike_threshold: float = 0.25) -> None:
        self.spike_threshold = spike_threshold

    def _trend(self, prev: Optional[PerceptionState], current: PerceptionState) -> str:
        if prev is None:
            return "UNKNOWN"
        prev_avg = sum(prev.lane_counts) / len(prev.lane_counts)
        curr_avg = sum(current.lane_counts) / len(current.lane_counts)
        delta = curr_avg - prev_avg
        if abs(delta) < 2:
            return "STABLE"
        return "RISING" if delta > 0 else "FALLING"

    def _spike(self, prev: Optional[PerceptionState], current: PerceptionState) -> bool:
        if prev is None:
            return False
        spikes: List[bool] = []
        for pc, cc in zip(prev.lane_counts, current.lane_counts):
            if pc == 0:
                spikes.append(cc > 5)
            else:
                spikes.append((cc - pc) / pc >= self.spike_threshold)
        return any(spikes)

    def _risk_from_congestion(self, state: PerceptionState, spike: bool) -> str:
        if state.overall_congestion == "HIGH" or spike:
            return "HIGH"
        if state.overall_congestion == "MEDIUM":
            return "MEDIUM"
        return "LOW"

    def analyze(self, prev: Optional[PerceptionState], current: PerceptionState, history: List[PerceptionState]) -> ReasoningReport:
        trend = self._trend(prev, current)
        spike = self._spike(prev, current)
        risk = self._risk_from_congestion(current, spike)
        confidence = min(1.0, 0.5 + 0.1 * len(history))
        explanation = (
            f"Overall congestion {current.overall_congestion}; trend {trend}. "
            f"Spike detected: {spike}. Emergency lane: {current.emergency_lane if current.emergency_lane is not None else 'none'}."
        )
        return ReasoningReport(
            risk_level=risk,
            confidence=round(confidence, 2),
            trend=trend,
            congestion_spike=spike,
            explanation=explanation,
        )
