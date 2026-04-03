from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class AlertManager:
    def __init__(self, cfg: dict[str, Any]) -> None:
        self.cfg = cfg
        self.cooldowns: dict[tuple[int, str], float] = {}
        self.log_path = Path(cfg.get("log_file", "alerts.log"))

    def process(self, analytics_map: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
        alerts: list[dict[str, Any]] = []
        now = time.time()
        for tid, obj in analytics_map.items():
            if obj.get("hovering") and obj.get("hover_duration", 0) >= self.cfg.get("hover_threshold_seconds", 5):
                self._emit(alerts, now, tid, "hover", "medium", {"hover_duration": obj.get("hover_duration", 0)})
            if obj.get("circling"):
                self._emit(alerts, now, tid, "circling", "high", {"path_length": obj.get("path_length", 0)})
            if obj.get("threat_level") in {"high", "critical"} and obj.get("approach_aggressiveness", 0) > 0.4:
                self._emit(alerts, now, tid, "rapid_approach", "high", {"approach_aggressiveness": obj.get("approach_aggressiveness", 0)})

        if alerts:
            with self.log_path.open("a", encoding="utf-8") as f:
                for a in alerts:
                    f.write(json.dumps(a) + "\n")
        return alerts

    def _emit(self, out: list[dict[str, Any]], now: float, tid: int, rule: str, severity: str, details: dict[str, Any]) -> None:
        key = (tid, rule)
        cd_map = {
            "hover": self.cfg.get("hover_cooldown_seconds", 20),
            "circling": self.cfg.get("circling_cooldown_seconds", 30),
            "rapid_approach": self.cfg.get("circling_cooldown_seconds", 30),
        }
        last = self.cooldowns.get(key, 0)
        if now - last < cd_map.get(rule, 20):
            return
        self.cooldowns[key] = now
        out.append(
            {
                "timestamp": now,
                "track_id": tid,
                "rule": rule,
                "zone": None,
                "details": details,
                "status": "active",
                "severity": severity,
            }
        )
