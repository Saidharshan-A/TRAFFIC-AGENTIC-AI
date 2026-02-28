from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import List

import cv2
import numpy as np


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract rough lane counts from a video")
    parser.add_argument("video", type=str, help="Path to video file")
    parser.add_argument("--lanes", type=int, default=4, help="Number of lanes (vertical splits)")
    parser.add_argument("--interval", type=float, default=1.0, help="Sampling interval in seconds")
    parser.add_argument("--output", type=str, default="counts.csv", help="Output CSV path")
    parser.add_argument("--min-area", type=int, default=1200, help="Min contour area to count as a vehicle")
    parser.add_argument("--blur", type=int, default=5, help="Gaussian blur kernel size (odd)")
    return parser.parse_args()


def split_frame(frame: np.ndarray, lanes: int) -> List[np.ndarray]:
    h, w = frame.shape[:2]
    lane_width = max(1, w // lanes)
    return [frame[:, i * lane_width : (i + 1) * lane_width] for i in range(lanes)]


def count_lane(mask: np.ndarray, min_area: int) -> int:
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    count = 0
    for cnt in contours:
        if cv2.contourArea(cnt) >= min_area:
            count += 1
    return count


def main() -> None:
    args = parse_args()
    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit(f"Cannot open video: {args.video}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frame_interval = max(1, int(fps * args.interval))
    bg = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=16, detectShadows=False)

    rows: List[List[int]] = []
    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_idx % frame_interval != 0:
            frame_idx += 1
            continue
        blurred = cv2.GaussianBlur(frame, (args.blur, args.blur), 0)
        fgmask = bg.apply(blurred)
        _, thresh = cv2.threshold(fgmask, 200, 255, cv2.THRESH_BINARY)
        lane_frames = split_frame(thresh, args.lanes)
        counts = [count_lane(lf, args.min_area) for lf in lane_frames]
        rows.append(counts)
        frame_idx += 1

    cap.release()

    out_path = Path(args.output)
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        for row in rows:
            writer.writerow(row)
    print(f"Wrote {len(rows)} rows to {out_path}")


if __name__ == "__main__":
    main()
