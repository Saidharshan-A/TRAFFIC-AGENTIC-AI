from __future__ import annotations

import time
from datetime import datetime
from typing import List, Optional

from .action_agent import ActionAgent
from .data_sources import ScriptedDataSource, TrafficDataSource
from .decision_agent import DecisionAgent
from .learning_agent import LearningAgent
from .models import ActionResult, DecisionPlan, LearningReport, PerceptionState, ReasoningReport
from .perception_agent import PerceptionAgent
from .reasoning_agent import ReasoningAgent


class OrchestratorAgent:
    """Coordinates the perception → reasoning → decision → action → learning loop."""

    def __init__(
        self,
        interval_seconds: int = 10,
        lane_count: int = 4,
        emergency_lane: Optional[int] = None,
        location: str = "OMR, Chennai, Tamil Nadu",
        use_realtime: bool = False,
        data_source: Optional[TrafficDataSource] = None,
        scripted_source: Optional[ScriptedDataSource] = None,
    ) -> None:
        self.interval_seconds = interval_seconds
        self.emergency_lane = emergency_lane
        self.location = location
        self.perception_agent = PerceptionAgent(
            lane_count=lane_count,
            data_source=data_source if use_realtime else None,
            scripted_source=scripted_source,
        )
        self.reasoning_agent = ReasoningAgent()
        self.decision_agent = DecisionAgent()
        self.action_agent = ActionAgent()
        self.learning_agent = LearningAgent()
        self.history: List[PerceptionState] = []
        self.previous_plan: Optional[DecisionPlan] = None
        self.previous_state: Optional[PerceptionState] = None
        self.last_data_timestamp: Optional[datetime] = None

    def _print_cycle(
        self,
        state: PerceptionState,
        reasoning: ReasoningReport,
        plan: DecisionPlan,
        action: ActionResult,
        learning: Optional[LearningReport],
    ) -> None:
        print("\n=== Traffic Control Cycle ===")
        print(f"Timestamp: {state.timestamp.isoformat()}Z | Cycle: {state.cycle}")
        print(f"Mode: {state.source}")
        print(f"Location: {self.location}")
        freshness = (
            f"last {state.source} at {state.timestamp.isoformat()}Z"
            if state.source in ("REALTIME", "SCRIPTED")
            else (
                f"last feed at {self.last_data_timestamp.isoformat()}Z"
                if self.last_data_timestamp
                else "last feed: unknown"
            )
        )
        print(f"Data freshness: {freshness}")
        print(
            f"Incoming [{state.source}] ({self.location}): counts={state.lane_counts} "
            f"levels={state.lane_congestion} overall={state.overall_congestion}"
        )
        print(f"Reasoning: risk={reasoning.risk_level} confidence={reasoning.confidence} trend={reasoning.trend} spike={reasoning.congestion_spike}")
        print(f"Explanation: {reasoning.explanation}")
        lane_plan = ", ".join(
            [f"lane {t.lane_id}: G{t.green}s/Y{t.yellow}s/R{t.red}s" for t in plan.lane_timings]
        )
        heaviest = [idx for idx, _ in sorted(enumerate(state.lane_counts), key=lambda x: x[1], reverse=True)[:2]]
        previous_green = {t.lane_id: t.green for t in self.previous_plan.lane_timings} if self.previous_plan else {}
        deltas = []
        for t in plan.lane_timings:
            delta = t.green - previous_green.get(t.lane_id, t.green)
            deltas.append((t.lane_id, delta))
        increased = [(lid, d) for lid, d in deltas if d > 0]
        decreased = [(lid, d) for lid, d in deltas if d < 0]
        if not previous_green:
            action_note = "Initialized timings (no previous plan)."
        elif increased:
            inc_desc = ", ".join([f"lane {lid} +{d}s" for lid, d in increased])
            action_note = f"Increased green on {inc_desc}"
        elif decreased:
            dec_desc = ", ".join([f"lane {lid} {d}s" for lid, d in decreased])
            action_note = f"Reduced green on {dec_desc}"
        else:
            action_note = "Maintained prior timings"
        print("Decision:")
        print(
            f"  Risk = {reasoning.risk_level} (trend={reasoning.trend}, spike={reasoning.congestion_spike})"
        )
        print(f"  Heaviest lanes = {heaviest}")
        print(f"  Action = {action_note}")
        print(f"  Stability = Cycle length fixed; plan_id={plan.plan_id}")
        print(f"  Timings = {lane_plan}")
        print(f"Action: status={action.status} applied_at={action.applied_at.isoformat()}Z")
        if learning:
            print(
                f"Learning: verdict={learning.verdict} score={learning.effectiveness} delta={learning.delta} "
                f"recommendation={learning.recommendation}"
            )
        else:
            print("Learning: awaiting post-action data for scoring")
        print(
            "Agent status: perception=OK, reasoning=OK, decision=OK, action=OK, "
            f"learning={'OK' if learning else 'PENDING'}"
        )

    def run(self) -> None:
        cycle = 0
        try:
            while True:
                state = self.perception_agent.perceive(
                    cycle=cycle,
                    emergency_lane=self.emergency_lane,
                    location=self.location,
                )
                reasoning = self.reasoning_agent.analyze(
                    prev=self.previous_state, current=state, history=self.history
                )
                plan = self.decision_agent.decide(state=state, reasoning=reasoning, previous_plan=self.previous_plan)
                action = self.action_agent.execute(plan)
                learning = self.learning_agent.evaluate(
                    previous_state=self.previous_state,
                    current_state=state,
                    previous_plan=self.previous_plan,
                )
                if state.source in ("REALTIME", "SCRIPTED"):
                    self.last_data_timestamp = state.timestamp
                self._print_cycle(state, reasoning, plan, action, learning)

                self.history.append(state)
                self.previous_state = state
                self.previous_plan = plan

                cycle += 1
                time.sleep(self.interval_seconds)
        except KeyboardInterrupt:
            print("\nGraceful shutdown requested. Stopping autonomous control.")
            return
