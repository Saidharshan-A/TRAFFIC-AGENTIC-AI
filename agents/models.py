from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class PerceptionState:
    cycle: int
    timestamp: datetime
    lane_counts: List[int]
    lane_congestion: List[str]
    overall_congestion: str
    source: str
    emergency_lane: Optional[int] = None


@dataclass
class ReasoningReport:
    risk_level: str
    confidence: float
    trend: str
    congestion_spike: bool
    explanation: str


@dataclass
class LaneTiming:
    lane_id: int
    green: int
    yellow: int
    red: int


@dataclass
class DecisionPlan:
    plan_id: str
    cycle: int
    risk_level: str
    rationale: str
    lane_timings: List[LaneTiming]
    emergency_lane: Optional[int] = None


@dataclass
class ActionResult:
    plan_id: str
    applied_at: datetime
    status: str
    active_plan: DecisionPlan


@dataclass
class LearningReport:
    verdict: str
    effectiveness: float
    delta: float
    recommendation: str
    history: List[float] = field(default_factory=list)
