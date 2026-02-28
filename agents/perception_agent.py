from __future__ import annotations

import math
import random
from datetime import datetime
from typing import List, Optional

from .data_sources import ScriptedDataSource, TrafficDataSource
from .models import PerceptionState


class PerceptionAgent:
    """Ingests realtime lane counts when available, else simulates traffic."""

    def __init__(
        self,
        lane_count: int = 4,
        seed: int = 42,
        data_source: Optional[TrafficDataSource] = None,
        scripted_source: Optional[ScriptedDataSource] = None,
    ) -> None:
        self.lane_count = lane_count
        self.rng = random.Random(seed)
        self.data_source = data_source
        self.scripted_source = scripted_source

    def _congestion_level(self, count: int) -> str:
        if count < 15:
            return "LOW"
        if count < 35:
            return "MEDIUM"
        return "HIGH"

    def _generate_lane_counts(self, cycle: int) -> List[int]:
        counts: List[int] = []
        for lane_idx in range(self.lane_count):
            base = 18 + 10 * math.sin((cycle + lane_idx) * 0.7)
            noise = self.rng.randint(-4, 6)
            count = max(0, int(base + noise))
            counts.append(count)
        return counts

    def _realtime_counts(self, location: str) -> Optional[List[int]]:
        if not self.data_source:
            return None
        try:
            return self.data_source.fetch_counts(location=location, lane_count=self.lane_count)
        except Exception as exc:
            return None

    def perceive(self, cycle: int, emergency_lane: Optional[int], location: str) -> PerceptionState:
        scripted_counts = self.scripted_source.next_counts(self.lane_count) if self.scripted_source else None
        realtime_counts = self._realtime_counts(location) if scripted_counts is None else None
        if scripted_counts is not None:
            lane_counts = scripted_counts
            source = "SCRIPTED"
        elif realtime_counts is not None:
            lane_counts = realtime_counts
            source = "REALTIME"
        else:
            lane_counts = self._generate_lane_counts(cycle)
            source = "SIMULATION"
        congestion = [self._congestion_level(c) for c in lane_counts]
        overall = self._congestion_level(sum(lane_counts) // len(lane_counts))
        return PerceptionState(
            cycle=cycle,
            timestamp=datetime.utcnow(),
            lane_counts=lane_counts,
            lane_congestion=congestion,
            overall_congestion=overall,
            source=source,
            emergency_lane=emergency_lane,
        )
