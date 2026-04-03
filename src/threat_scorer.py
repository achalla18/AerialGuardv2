from __future__ import annotations

from datetime import datetime
from typing import Any


class ThreatScorer:
    def __init__(self, facility_cfg: dict[str, Any] | None = None):
        self.facility_cfg = facility_cfg or {"open_hour": 6, "close_hour": 22}

    def score(self, analytics: dict[str, Any], behavior: dict[str, Any], alert_count: int = 0) -> dict[str, Any]:
        confidence = analytics.get("confidence", 0.0) * 15
        duration = min(1.0, analytics.get("time_in_frame", 0.0) / 60.0) * 20
        hover = behavior.get("hover_score", 0.0) * 15
        circ_probe = max(behavior.get("circling_score", 0.0), behavior.get("probing_score", 0.0)) * 10
        proximity = max(0.0, 15 - analytics.get("closest_approach", 9999) / 40.0)
        irregularity = (1.0 - analytics.get("path_straightness", 1.0)) * 10
        alert_pts = min(alert_count * 2, 10)
        now_h = datetime.utcnow().hour
        after_hours = 5 if not (self.facility_cfg["open_hour"] <= now_h < self.facility_cfg["close_hour"]) else 0
        uncertainty_penalty = -analytics.get("uncertainty_score", 0.0) * 10

        raw = confidence + duration + hover + circ_probe + proximity + irregularity + alert_pts + after_hours + uncertainty_penalty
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
