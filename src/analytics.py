from __future__ import annotations

import math
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any

from .detector import Detection


@dataclass
class TrackState:
    first_seen: float
    last_seen: float
    positions: deque[tuple[float, int, int]] = field(default_factory=lambda: deque(maxlen=240))
    speeds: deque[float] = field(default_factory=lambda: deque(maxlen=90))
    headings: deque[float] = field(default_factory=lambda: deque(maxlen=90))
    confidences: deque[float] = field(default_factory=lambda: deque(maxlen=45))
    path_length: float = 0.0
    max_speed: float = 0.0
    closest_approach: float = float("inf")
    hover_start: float | None = None
    hover_center: tuple[int, int] | None = None
    loiter_radius: float = 0.0


class FlightAnalytics:
    def __init__(self, config: dict[str, Any], frame_center: tuple[int, int]) -> None:
        self.cfg = config
        self.cal = config["calibration"]
        self.frame_center = frame_center
        self.state: dict[int, TrackState] = {}

    def _distance(self, a: tuple[int, int], b: tuple[int, int]) -> float:
        return float(math.hypot(a[0] - b[0], a[1] - b[1]))

    def update(self, detections: list[Detection], ts: float) -> dict[int, dict[str, Any]]:
        out: dict[int, dict[str, Any]] = {}
        current_ids = {d.track_id for d in detections}

        for det in detections:
            st = self.state.get(det.track_id)
            if st is None:
                st = TrackState(first_seen=ts, last_seen=ts)
                self.state[det.track_id] = st
            prev_pos = st.positions[-1] if st.positions else None
            st.last_seen = ts
            st.positions.append((ts, det.centroid[0], det.centroid[1]))
            st.confidences.append(det.confidence)

            speed = 0.0
            acceleration = 0.0
            heading = 0.0
            if prev_pos is not None:
                dt = max(1e-3, ts - prev_pos[0])
                dist_px = self._distance((prev_pos[1], prev_pos[2]), det.centroid)
                speed = dist_px / float(self.cal["pixels_per_meter"]) / dt
                st.path_length += dist_px
                if st.speeds:
                    acceleration = (speed - st.speeds[-1]) / dt
                heading = math.degrees(math.atan2(det.centroid[1] - prev_pos[2], det.centroid[0] - prev_pos[1]))
                st.headings.append(heading)
            st.speeds.append(speed)
            st.max_speed = max(st.max_speed, speed)

            dist_center = self._distance(det.centroid, self.frame_center)
            st.closest_approach = min(st.closest_approach, dist_center)

            hover_speed = float(self.cal["hover_speed_mps"])
            hover_confirm = float(self.cal["hover_confirm_s"])
            hovering = False
            hover_duration = 0.0
            if speed < hover_speed:
                if st.hover_start is None:
                    st.hover_start = ts
                    st.hover_center = det.centroid
                hover_duration = ts - st.hover_start
                hovering = hover_duration >= hover_confirm
                if st.hover_center is not None:
                    st.loiter_radius = max(st.loiter_radius, self._distance(det.centroid, st.hover_center))
            else:
                st.hover_start = None
                st.hover_center = None
                st.loiter_radius = 0.0

            circling = self._compute_circling(st, ts)
            approach = self._compute_approach_aggressiveness(st)

            avg_speed = sum(st.speeds) / max(1, len(st.speeds))
            heading_volatility = self._heading_volatility(st)
            uncertainty = self._uncertainty(st)
            altitude_proxy = self._altitude_proxy(det.bbox)

            start = st.positions[0]
            end = st.positions[-1]
            euclid = self._distance((start[1], start[2]), (end[1], end[2]))
            path_straightness = (euclid / st.path_length) if st.path_length > 1e-6 else 1.0

            out[det.track_id] = {
                "track_id": det.track_id,
                "bbox": det.bbox,
                "centroid": det.centroid,
                "confidence": det.confidence,
                "class_id": det.class_id,
                "label": det.label,
                "speed": speed,
                "avg_speed": avg_speed,
                "max_speed": st.max_speed,
                "acceleration": acceleration,
                "altitude_proxy": altitude_proxy,
                "time_in_frame": ts - st.first_seen,
                "hovering": hovering,
                "hover_duration": hover_duration,
                "circling": circling,
                "path_length": st.path_length,
                "path_straightness": max(0.0, min(1.0, path_straightness)),
                "closest_approach": st.closest_approach,
                "loiter_radius": st.loiter_radius,
                "approach_aggressiveness": approach,
                "heading": heading,
                "heading_volatility": heading_volatility,
                "uncertainty_score": uncertainty,
                "current_zones": [],
                "history": [(x, y) for _, x, y in st.positions],
            }

        stale = [tid for tid, st in self.state.items() if tid not in current_ids and ts - st.last_seen > 30]
        for tid in stale:
            self.state.pop(tid, None)

        return out

    def _compute_circling(self, st: TrackState, ts: float) -> bool:
        window = float(self.cal["circle_window_s"])
        min_rad = float(self.cal["circle_min_rad"])
        pts = [(t, x, y) for (t, x, y) in st.positions if ts - t <= window]
        if len(pts) < 5:
            return False
        cx = sum(p[1] for p in pts) / len(pts)
        cy = sum(p[2] for p in pts) / len(pts)
        angles = [math.atan2(p[2] - cy, p[1] - cx) for p in pts]
        total = sum(abs((angles[i] - angles[i - 1] + math.pi) % (2 * math.pi) - math.pi) for i in range(1, len(angles)))
        return total >= min_rad

    def _compute_approach_aggressiveness(self, st: TrackState) -> float:
        if len(st.positions) < 3:
            return 0.0
        dists = [self._distance((x, y), self.frame_center) for _, x, y in list(st.positions)[-15:]]
        if len(dists) < 2:
            return 0.0
        trend = (dists[0] - dists[-1]) / max(1.0, dists[0])
        return max(0.0, min(1.0, trend))

    def _heading_volatility(self, st: TrackState) -> float:
        if len(st.headings) < 6:
            return 0.0
        values = list(st.headings)[-30:]
        mean = sum(values) / len(values)
        var = sum((v - mean) ** 2 for v in values) / len(values)
        return max(0.0, min(1.0, var / 3000.0))

    def _uncertainty(self, st: TrackState) -> float:
        if len(st.confidences) < 6:
            return 0.0
        vals = list(st.confidences)
        mean = sum(vals) / len(vals)
        var = sum((v - mean) ** 2 for v in vals) / len(vals)
        return max(0.0, min(1.0, var * 6.0))

    def _altitude_proxy(self, bbox: tuple[int, int, int, int]) -> float:
        h = max(1, bbox[3] - bbox[1])
        return float(self.cal["reference_altitude_m"]) * float(self.cal["reference_bbox_height"]) / h
