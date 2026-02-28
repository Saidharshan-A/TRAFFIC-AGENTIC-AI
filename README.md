# Traffic Control AI (Hackathon Edition)

Autonomous, always-on traffic signal controller with explainable, rule-based decisions. Runs continuous cycles (perception → reasoning → decision → action → learning) for intersections such as OMR, Chennai. Works with realtime lane counts (HTTP JSON) or a built-in simulator fallback.

## Features
- Multi-agent loop: Perception, Reasoning, Decision, Action, Learning coordinated by an Orchestrator.
- Realtime or simulated inputs; logs source (REALTIME/SIMULATION) every cycle.
- Explainable outputs: risk, trend/spike flags, heaviest lanes, plan rationale, and timing deltas.
- Emergency lane preference and stability guard (fixed cycle length).
- Graceful Ctrl+C shutdown; deterministic defaults (no training loop, no DB).

## Project Structure
- agents/ per-agent logic and shared models
  - perception_agent.py – realtime/simulated counts + congestion labeling
  - reasoning_agent.py – trend/spike detection, risk, explanation
  - decision_agent.py – per-lane timing plans with emergency bias
  - action_agent.py – applies plan (simulated)
  - learning_agent.py – effectiveness scoring vs previous cycle
  - orchestrator_agent.py – runs the full cycle and logs
  - data_sources.py – HTTP fetcher for lane_counts JSON
- main.py – CLI entrypoint

## Requirements
- Python 3.10+

## Quick Start (Simulation Default)
```bash
python main.py
```
- Interval defaults to 10s; traffic is simulated deterministically.

## Realtime Ingestion
Expect JSON: `{ "lane_counts": [12, 18, 25, 9] }` (one count per lane).
```bash
python main.py \
  --interval 8 \
  --realtime \
  --api-url https://your-endpoint.example/traffic \
  --location "OMR, Chennai, Tamil Nadu" \
  --lanes 4 \
  --api-key <optional_token> \
  --timeout 2.5
```
Behavior:
- If the HTTP call succeeds, the cycle is tagged REALTIME and uses those counts.
- If it fails or no URL is set, it silently falls back to SIMULATION so control keeps running.

## Scripted Playback (match a video)
You can drive the controller from a CSV of pre-recorded lane counts (one row per cycle).
```bash
python main.py --counts-file counts.csv --lanes 4 --interval 8
```
The mode will show `SCRIPTED` per cycle.

## Extract Lane Counts from a Video
Use the helper script to generate a counts CSV from a local video (vertical lane split, rough motion-based counting).
```bash
python extract_counts_from_video.py "Cars Moving On Road Stock Footage - Free Download.mp4" --lanes 4 --interval 1.0 --output counts.csv
```
Then run the controller with `--counts-file counts.csv`.

## CLI Flags
- `--interval <seconds>`: cycle interval (default 10)
- `--lanes <n>`: number of lanes (default 4)
- `--realtime`: enable HTTP ingestion
- `--api-url <url>`: endpoint returning lane_counts JSON
- `--api-key <token>`: optional bearer token header
- `--timeout <seconds>`: HTTP timeout (default 2.5)
- `--location <str>`: location string forwarded as query param
- `--emergency lane_<id>`: hint to prioritize a lane (e.g., lane_2)

## Logs (per cycle)
- Timestamp, cycle number, source + location, lane counts/congestion
- Reasoning: risk, confidence, trend, spike flag, explanation
- Decision: heaviest lanes, action note, stability note, per-lane timings
- Action: status and applied_at time
- Learning: verdict (IMPROVED/UNCHANGED/REGRESSED), effectiveness score, recommendation

## Notes for Judges
- Deterministic, explainable rules; no external databases or training loops.
- Robustness: realtime fetch failure → automatic simulation fallback.
- Emergency-ready: optional lane preemption bias via `--emergency`.
- Hackathon-ready: single-process, no hardware dependencies.
