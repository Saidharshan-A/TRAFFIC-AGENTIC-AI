from __future__ import annotations

import argparse
from typing import Optional

from agents import OrchestratorAgent
from agents.data_sources import ScriptedDataSource, TrafficDataSource


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Autonomous Traffic Control AI Agent")
    parser.add_argument("--interval", type=int, default=10, help="Cycle interval in seconds (default: 10)")
    parser.add_argument(
        "--emergency",
        type=str,
        default=None,
        help="Emergency lane hint (e.g., lane_2)",
    )
    parser.add_argument("--lanes", type=int, default=4, help="Number of lanes to simulate (default: 4)")
    parser.add_argument("--realtime", action="store_true", help="Enable realtime lane counts from HTTP source")
    parser.add_argument(
        "--location",
        type=str,
        default="OMR, Chennai, Tamil Nadu",
        help="Location string to query the realtime source",
    )
    parser.add_argument("--api-url", type=str, default=None, help="Realtime API endpoint returning lane_counts list")
    parser.add_argument("--api-key", type=str, default=None, help="Optional bearer token for realtime source")
    parser.add_argument("--timeout", type=float, default=2.5, help="Realtime API timeout in seconds")
    parser.add_argument(
        "--counts-file",
        type=str,
        default=None,
        help="CSV file with lane counts per row to drive scripted playback (e.g., extracted from video)",
    )
    return parser.parse_args()


def parse_emergency_lane(emergency_arg: Optional[str]) -> Optional[int]:
    if emergency_arg is None:
        return None
    if not emergency_arg.lower().startswith("lane_"):
        return None
    try:
        lane_num = int(emergency_arg.split("_")[1])
        return lane_num
    except (ValueError, IndexError):
        return None


def main() -> None:
    args = parse_args()
    emergency_lane = parse_emergency_lane(args.emergency)
    data_source = None
    if args.realtime:
        if args.api_url:
            data_source = TrafficDataSource(
                api_url=args.api_url,
                api_key=args.api_key,
                timeout=args.timeout,
            )
        else:
            print("Realtime mode requested but no --api-url provided; using simulation as fallback.")
    scripted_source = ScriptedDataSource.from_csv(args.counts_file) if args.counts_file else None
    orchestrator = OrchestratorAgent(
        interval_seconds=args.interval,
        lane_count=args.lanes,
        emergency_lane=emergency_lane,
        location=args.location,
        use_realtime=args.realtime,
        data_source=data_source,
        scripted_source=scripted_source,
    )
    orchestrator.run()


if __name__ == "__main__":
    main()
