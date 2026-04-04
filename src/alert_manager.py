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
            if obj.get("time_in_frame", 0) >= self.cfg.get("presence_alert_seconds", 12):
                self._emit(alerts, now, tid, "persistent_presence", "medium", {"time_in_frame": obj.get("time_in_frame", 0)})
            if obj.get("threat_level") in {"high", "critical"}:
                self._emit(alerts, now, tid, "high_risk_track", "high", {"threat_score": obj.get("threat_score", 0)})

        if alerts:
            with self.log_path.open("a", encoding="utf-8") as f:
                for a in alerts:
                    f.write(json.dumps(a) + "\n")
        return alerts

    def _emit(self, out: list[dict[str, Any]], now: float, tid: int, rule: str, severity: str, details: dict[str, Any]) -> None:
        key = (tid, rule)
        cd_map = {
            "persistent_presence": self.cfg.get("presence_cooldown_seconds", 20),
            "high_risk_track": self.cfg.get("high_risk_cooldown_seconds", 15),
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
