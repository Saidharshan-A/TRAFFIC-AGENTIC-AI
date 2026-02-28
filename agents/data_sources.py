from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List, Optional
from urllib import error, parse, request


class TrafficDataSource:
    """Simple HTTP data source for lane-level traffic counts."""

    def __init__(self, api_url: str, api_key: Optional[str] = None, timeout: float = 2.5) -> None:
        self.api_url = api_url
        self.api_key = api_key
        self.timeout = timeout

    def fetch_counts(self, location: str, lane_count: int) -> List[int]:
        query = parse.urlencode({"location": location, "lanes": lane_count})
        url = f"{self.api_url}&{query}" if "?" in self.api_url else f"{self.api_url}?{query}"
        req = request.Request(url)
        if self.api_key:
            req.add_header("Authorization", f"Bearer {self.api_key}")
        try:
            with request.urlopen(req, timeout=self.timeout) as resp:
                payload = resp.read()
        except error.URLError as exc:
            raise RuntimeError(f"Realtime fetch failed: {exc}") from exc
        try:
            data = json.loads(payload.decode("utf-8"))
        except Exception as exc:  # pragma: no cover - defensive
            raise RuntimeError("Realtime fetch returned non-JSON payload") from exc
        counts = data.get("lane_counts") if isinstance(data, dict) else data
        if counts is None and isinstance(data, dict):
            counts = data.get("lanes")
        if not isinstance(counts, list):
            raise RuntimeError("Realtime payload missing 'lane_counts' list")
        normalized = [max(0, int(c)) for c in counts[:lane_count]]
        while len(normalized) < lane_count:
            normalized.append(0)
        return normalized


class ScriptedDataSource:
    """Plays back pre-recorded lane counts (e.g., extracted from video)."""

    def __init__(self, counts: List[List[int]]) -> None:
        self.counts = counts
        self.index = 0

    @classmethod
    def from_csv(cls, path: str) -> "ScriptedDataSource":
        rows: List[List[int]] = []
        with Path(path).open("r", encoding="utf-8") as fh:
            reader = csv.reader(fh)
            for row in reader:
                if not row:
                    continue
                rows.append([max(0, int(x)) for x in row])
        if not rows:
            raise RuntimeError("Counts file is empty")
        return cls(rows)

    def next_counts(self, lane_count: int) -> List[int]:
        data = self.counts[self.index % len(self.counts)]
        self.index += 1
        normalized = [max(0, int(c)) for c in data[:lane_count]]
        while len(normalized) < lane_count:
            normalized.append(0)
        return normalized
