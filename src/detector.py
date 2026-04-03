from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class Detection:
    track_id: int
    bbox: tuple[int, int, int, int]
    centroid: tuple[int, int]
    confidence: float
    class_id: int | None = None
    label: str | None = None


class YOLODetector:
    """Ultralytics YOLO wrapper with graceful fallback when model is unavailable."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.model = None
        self.enabled = False
        try:
            from ultralytics import YOLO  # type: ignore

            self.model = YOLO(config.get("model", "yolov8n.pt"))
            self.enabled = True
        except Exception as exc:  # pragma: no cover - environment dependent
            print(f"[WARN] YOLO unavailable; running in empty-detection mode: {exc}")

    def track(self, frame: np.ndarray) -> list[Detection]:
        if not self.enabled or self.model is None:
            return []

        result = self.model.track(
            frame,
            conf=float(self.config.get("confidence_threshold", 0.35)),
            iou=float(self.config.get("iou_threshold", 0.5)),
            classes=self.config.get("target_classes"),
            tracker=self.config.get("tracker", "bytetrack.yaml"),
            persist=True,
            verbose=False,
        )
        if not result:
            return []

        dets: list[Detection] = []
        boxes = result[0].boxes
        if boxes is None or boxes.xyxy is None:
            return dets

        names = getattr(result[0], "names", {})
        xyxy = boxes.xyxy.cpu().numpy().astype(int)
        conf = boxes.conf.cpu().numpy() if boxes.conf is not None else np.zeros(len(xyxy))
        ids = boxes.id.cpu().numpy().astype(int) if boxes.id is not None else np.arange(len(xyxy))
        cls = boxes.cls.cpu().numpy().astype(int) if boxes.cls is not None else np.full(len(xyxy), -1)

        for i, bb in enumerate(xyxy):
            x1, y1, x2, y2 = map(int, bb.tolist())
            cx, cy = int((x1 + x2) / 2), int((y1 + y2) / 2)
            class_id = int(cls[i]) if i < len(cls) and int(cls[i]) >= 0 else None
            label = names.get(class_id) if class_id is not None and isinstance(names, dict) else None
            dets.append(
                Detection(
                    track_id=int(ids[i]),
                    bbox=(x1, y1, x2, y2),
                    centroid=(cx, cy),
                    confidence=float(conf[i]),
                    class_id=class_id,
                    label=label,
                )
            )
        return dets
