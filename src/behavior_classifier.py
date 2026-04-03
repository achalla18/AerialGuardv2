from __future__ import annotations

from typing import Any


class BehaviorClassifier:
    def classify(self, analytics: dict[str, Any]) -> dict[str, Any]:
        circling_score = 0.8 if analytics.get("circling") else min(1.0, analytics.get("heading_volatility", 0.0) + 0.1)
        hover_score = min(1.0, analytics.get("hover_duration", 0.0) / 8.0)
        probing_score = min(1.0, analytics.get("heading_volatility", 0.0) * 1.2)
        approach_score = min(1.0, analytics.get("approach_aggressiveness", 0.0) + analytics.get("speed", 0.0) / 8.0)

        label = "unknown"
        display = "Unknown"

        if circling_score > 0.55:
            label, display = "circular_pathing", "Circular Pathing"
        elif hover_score > 0.65:
            label, display = "hover_near_asset", "Hover Near Asset"
        elif probing_score > 0.50:
            label, display = "perimeter_probing", "Perimeter Probing"
        elif approach_score > 0.55 and analytics.get("approach_aggressiveness", 0.0) > 0:
            label, display = "rapid_approach", "Rapid Approach"
        elif approach_score > 0.55 and analytics.get("approach_aggressiveness", 0.0) == 0:
            label, display = "retreat", "Retreat"
        elif analytics.get("heading_volatility", 0.0) > 0.6 and analytics.get("avg_speed", 0.0) > 0.3:
            label, display = "stop_and_go", "Stop and Go"
        elif analytics.get("avg_speed", 0.0) < 0.5 and analytics.get("time_in_frame", 0.0) > 5:
            label, display = "loitering", "Loitering"
        elif analytics.get("path_straightness", 0.0) > 0.70:
            label, display = "straight_transit", "Straight Transit"

        return {
            "behavior_label": label,
            "behavior_display": display,
            "circling_score": circling_score,
            "hover_score": hover_score,
            "probing_score": probing_score,
            "approach_score": approach_score,
        }
