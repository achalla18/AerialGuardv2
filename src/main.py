from __future__ import annotations

import argparse
import json
import threading
import time

import cv2

from src.alert_manager import AlertManager
from src.database import Database
from src.detector import YOLODetector
from src.incident_manager import IncidentManager
from src.live_monitor import LiveMonitor
from src.threat_scorer import ThreatScorer
from src.web_server import SharedState, create_app


def draw_overlay(frame, objects):
    for obj in objects:
        x1, y1, x2, y2 = obj["bbox"]
        color = tuple(int(obj.get("threat_color", "#00e87a").lstrip("#")[i : i + 2], 16) for i in (4, 2, 0))
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            frame,
            f"ID {obj['track_id']} {obj['behavior_label']} {obj['threat_score']}",
            (x1, max(20, y1 - 7)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            color,
            1,
            cv2.LINE_AA,
        )
    return frame


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="0")
    parser.add_argument("--no-gui", action="store_true")
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--config", default="config/settings.json")
    args = parser.parse_args()

    cfg = load_config(args.config)
    if args.port:
        cfg["web_server"]["port"] = args.port

    perf = cfg.get("performance", {})
    infer_every_n = max(1, int(perf.get("inference_every_n_frames", 2)))
    ui_push_fps = max(1, int(perf.get("ui_push_fps", 10)))
    ui_push_interval = 1.0 / ui_push_fps

    db = Database("data/surveillance.db")
    shared = SharedState(
        stream_max_fps=int(perf.get("stream_max_fps", 12)),
        jpeg_quality=int(perf.get("jpeg_quality", 70)),
    )
    detector = YOLODetector(cfg["detector"])
    tracker = LiveMonitor(history_size=int(perf.get("history_size", 90)))
    alert_mgr = AlertManager(cfg.get("alerts", {}))
    threat_scr = ThreatScorer(cfg.get("facility"))
    incidents = IncidentManager(db, cfg["alerts"])

    src = int(args.source) if str(args.source).isdigit() else args.source
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        raise RuntimeError(f"Unable to open source: {args.source}")

    ok, frame = cap.read()
    if not ok:
        raise RuntimeError("Could not read first frame")

    height, width = frame.shape[:2]
    frame_center = (width // 2, height // 2)

    if cfg["web_server"].get("enabled", True):
        app = create_app(shared, db)
        thread = threading.Thread(
            target=lambda: app.run(
                host=cfg["web_server"]["host"],
                port=cfg["web_server"]["port"],
                debug=False,
                use_reloader=False,
            ),
            daemon=True,
        )
        thread.start()

    frame_id = 0
    fps_counter = 0
    last_fps_ts = time.time()
    last_ui_push = 0.0
    last_detections = []

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            ts = time.time()
            if frame_id % infer_every_n == 0:
                last_detections = detector.track(frame)

            objects = tracker.update(last_detections, ts)
            for obj in objects:
                obj.update(threat_scr.score(obj, frame_center))

            object_map = {obj["track_id"]: obj for obj in objects}
            alerts = alert_mgr.process(object_map)
            for alert in alerts:
                alert_id = db.insert_alert(alert)
                shared.push_event({"type": "alert", "alert_id": alert_id, **alert})

            for event in incidents.update(object_map, alerts, frame, ts):
                shared.push_event(event)

            tactical = {
                "tracks": [
                    {
                        "track_id": obj["track_id"],
                        "x": obj["centroid"][0],
                        "y": obj["centroid"][1],
                        "speed": obj["speed"],
                        "history": obj["history"],
                        "threat_score": obj["threat_score"],
                        "threat_level": obj["threat_level"],
                        "color": obj["threat_color"],
                    }
                    for obj in objects
                ],
                "frame_size": [width, height],
            }

            fps_counter += 1
            now = time.time()
            if now - last_fps_ts >= 1.0:
                shared.update_status(fps_counter / (now - last_fps_ts))
                fps_counter = 0
                last_fps_ts = now

            render = draw_overlay(frame.copy(), objects)
            if now - last_ui_push >= ui_push_interval:
                shared.update_frame(render)
                shared.update_objects(objects)
                shared.update_tactical(tactical)
                last_ui_push = now

            if not args.no_gui:
                cv2.imshow(cfg["display"].get("window_name", "AerialGuard"), render)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

            frame_id += 1
    finally:
        db.flush()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
