from __future__ import annotations

from datetime import datetime
from typing import Any


class ThreatScorer:
    def __init__(self, facility_cfg: dict[str, Any] | None = None):
        self.facility_cfg = facility_cfg or {"open_hour": 6, "close_hour": 22}

    def score(self, obj: dict[str, Any], frame_center: tuple[int, int], alert_count: int = 0) -> dict[str, Any]:
        confidence = obj.get("confidence", 0.0) * 30
        duration = min(1.0, obj.get("time_in_frame", 0.0) / 20.0) * 20
        speed = min(1.0, obj.get("speed", 0.0) / 250.0) * 20
        proximity = self._proximity_score(obj.get("centroid", frame_center), frame_center)
        now_h = datetime.utcnow().hour
        after_hours = 5 if not (self.facility_cfg["open_hour"] <= now_h < self.facility_cfg["close_hour"]) else 0
        alert_pts = min(alert_count * 4, 10)

        raw = confidence + duration + speed + proximity + alert_pts + after_hours
        total = max(0, min(100, int(round(raw))))

        if total < 25:
            level, priority, color = "low", "monitor", "#00e87a"
        elif total < 50:
            level, priority, color = "medium", "review", "#ff8c00"
        elif total < 75:
            level, priority, color = "high", "escalate", "#ff2244"
        else:
            level, priority, color = "critical", "immediate", "#cc44ff"

        return {
            "threat_score": total,
            "threat_level": level,
            "operator_priority": priority,
            "threat_color": color,
        }

    def _proximity_score(self, centroid: tuple[int, int], frame_center: tuple[int, int]) -> float:
        dx = centroid[0] - frame_center[0]
        dy = centroid[1] - frame_center[1]
        distance = (dx * dx + dy * dy) ** 0.5
        max_distance = max(1.0, (frame_center[0] ** 2 + frame_center[1] ** 2) ** 0.5)
        return max(0.0, (1.0 - min(1.0, distance / max_distance)) * 25.0)
