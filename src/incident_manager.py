from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import cv2

from .database import Database


@dataclass
class ActiveIncident:
    incident_id: int
    track_id: int
    start_time: float
    last_seen: float
    frame_count: int = 0
    max_speed: float = 0.0
    speed_sum: float = 0.0
    hover_duration: float = 0.0
    path_length: float = 0.0
    closest_approach: float = float("inf")
    threat_score: float = 0.0
    behavior_tag: str = "unknown"
    triggered_rules: set[str] = field(default_factory=set)
    writer: Any = None
    clip_path: str | None = None
    thumb_path: str | None = None
    entry_xy: tuple[float, float] | None = None
    exit_xy: tuple[float, float] | None = None


class IncidentManager:
    def __init__(self, db: Database, cfg: dict[str, Any], clips_dir: str = "data/clips") -> None:
        self.db = db
        self.cfg = cfg
        self.timeout_s = cfg.get("incident_timeout_seconds", 4)
        self.clip_save_enabled = cfg.get("clip_save_enabled", True)
        self.clips_dir = Path(clips_dir)
        self.clips_dir.mkdir(parents=True, exist_ok=True)
        self.active: dict[int, ActiveIncident] = {}

    def update(self, analytics_map: dict[int, dict[str, Any]], alerts: list[dict[str, Any]], frame, ts: float) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        for tid, data in analytics_map.items():
            if tid not in self.active:
                iid = self.db.create_incident({"track_id": tid, "start_time": ts})
                inc = ActiveIncident(incident_id=iid, track_id=tid, start_time=ts, last_seen=ts)
                inc.entry_xy = tuple(data.get("centroid", (0, 0)))
                self._maybe_open_writer(inc, frame)
                self.active[tid] = inc
                events.append({"type": "incident_start", "incident_id": iid, "track_id": tid, "timestamp": ts})

            inc = self.active[tid]
            inc.last_seen = ts
            inc.frame_count += 1
            inc.max_speed = max(inc.max_speed, data.get("speed", 0.0))
            inc.speed_sum += data.get("speed", 0.0)
            inc.hover_duration = max(inc.hover_duration, data.get("hover_duration", 0.0))
            inc.path_length = max(inc.path_length, data.get("path_length", 0.0))
            inc.closest_approach = min(inc.closest_approach, data.get("closest_approach", inc.closest_approach))
            inc.threat_score = max(inc.threat_score, data.get("threat_score", 0.0))
            inc.behavior_tag = data.get("behavior_label", inc.behavior_tag)
            inc.exit_xy = tuple(data.get("centroid", inc.entry_xy or (0, 0)))

            for a in alerts:
                if a["track_id"] == tid:
                    inc.triggered_rules.add(a["rule"])
                    if inc.thumb_path is None:
                        thumb = self.clips_dir / f"inc_{inc.incident_id:05d}_thumb.jpg"
                        cv2.imwrite(str(thumb), frame)
                        inc.thumb_path = str(thumb)

            if inc.writer is not None:
                inc.writer.write(frame)

        stale = [tid for tid, inc in self.active.items() if tid not in analytics_map and ts - inc.last_seen > self.timeout_s]
        for tid in stale:
            inc = self.active.pop(tid)
            if inc.writer is not None:
                inc.writer.release()
            avg_speed = inc.speed_sum / max(1, inc.frame_count)
            summary = (
                f"Track {inc.track_id} observed for {ts - inc.start_time:.1f}s; "
                f"peak speed {inc.max_speed:.2f} m/s; peak threat {inc.threat_score:.0f}."
            )
            self.db.close_incident(
                inc.incident_id,
                {
                    "end_time": ts,
                    "duration": ts - inc.start_time,
                    "max_speed": inc.max_speed,
                    "avg_speed": avg_speed,
                    "frame_count": inc.frame_count,
                    "zones_entered": [],
                    "triggered_rules": sorted(inc.triggered_rules),
                    "entry_x": (inc.entry_xy or (None, None))[0],
                    "entry_y": (inc.entry_xy or (None, None))[1],
                    "exit_x": (inc.exit_xy or (None, None))[0],
                    "exit_y": (inc.exit_xy or (None, None))[1],
                    "has_clip": inc.clip_path is not None,
                    "has_thumb": inc.thumb_path is not None,
                    "summary": summary,
                    "hover_duration": inc.hover_duration,
                    "path_length": inc.path_length,
                    "behavior_tag": inc.behavior_tag,
                    "closest_approach": inc.closest_approach,
                    "zone_crossings": 0,
                    "threat_score": inc.threat_score,
                },
            )
            events.append({"type": "incident_end", "incident_id": inc.incident_id, "track_id": tid, "timestamp": ts})

        return events

    def _maybe_open_writer(self, inc: ActiveIncident, frame) -> None:
        if not self.clip_save_enabled:
            return
        h, w = frame.shape[:2]
        path = self.clips_dir / f"inc_{inc.incident_id:05d}.mp4"
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(path), fourcc, 20.0, (w, h))
        if writer.isOpened():
            inc.writer = writer
            inc.clip_path = str(path)
