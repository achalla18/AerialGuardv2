from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field

from .detector import Detection


@dataclass
class TrackState:
    first_seen: float
    last_seen: float
    positions: deque[tuple[float, int, int]] = field(default_factory=lambda: deque(maxlen=90))
    speeds: deque[float] = field(default_factory=lambda: deque(maxlen=30))
    max_speed: float = 0.0


class LiveMonitor:
    def __init__(self, history_size: int = 90, stale_after_s: float = 10.0) -> None:
        self.history_size = max(10, history_size)
        self.stale_after_s = stale_after_s
        self.state: dict[int, TrackState] = {}

    def update(self, detections: list[Detection], ts: float) -> list[dict]:
        objects: list[dict] = []
        active_ids = {det.track_id for det in detections}

        for det in detections:
            track = self.state.get(det.track_id)
            if track is None:
                track = TrackState(first_seen=ts, last_seen=ts, positions=deque(maxlen=self.history_size))
                self.state[det.track_id] = track

            previous = track.positions[-1] if track.positions else None
            track.last_seen = ts
            track.positions.append((ts, det.centroid[0], det.centroid[1]))

            speed = 0.0
            if previous is not None:
                dt = max(1e-3, ts - previous[0])
                dx = det.centroid[0] - previous[1]
                dy = det.centroid[1] - previous[2]
                speed = math.hypot(dx, dy) / dt

            track.speeds.append(speed)
            track.max_speed = max(track.max_speed, speed)
            avg_speed = sum(track.speeds) / max(1, len(track.speeds))
            time_in_frame = ts - track.first_seen

            if time_in_frame > 8 and avg_speed < 12:
                behavior_label, behavior_display = "persistent_presence", "Persistent Presence"
            elif speed > 180:
                behavior_label, behavior_display = "fast_mover", "Fast Mover"
            else:
                behavior_label, behavior_display = "transit", "Transit"

            objects.append(
                {
                    "track_id": det.track_id,
                    "bbox": det.bbox,
                    "centroid": det.centroid,
                    "confidence": det.confidence,
                    "class_id": det.class_id,
                    "label": det.label,
                    "speed": speed,
                    "avg_speed": avg_speed,
                    "max_speed": track.max_speed,
                    "time_in_frame": time_in_frame,
                    "history": [(x, y) for _, x, y in track.positions],
                    "behavior_label": behavior_label,
                    "behavior_display": behavior_display,
                }
            )

        stale = [track_id for track_id, track in self.state.items() if track_id not in active_ids and ts - track.last_seen > self.stale_after_s]
        for track_id in stale:
            self.state.pop(track_id, None)

        return objects
