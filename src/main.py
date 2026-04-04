from __future__ import annotations

import argparse
import json
import threading
import time
<<<<<<< ours
from pathlib import Path
=======
>>>>>>> theirs

import cv2

from src.alert_manager import AlertManager
from src.analytics import FlightAnalytics
from src.behavior_classifier import BehaviorClassifier
from src.database import Database
from src.detector import YOLODetector
from src.incident_manager import IncidentManager
from src.threat_scorer import ThreatScorer
from src.web_server import SharedState, create_app


def draw_overlay(frame, objects):
    for o in objects:
        x1, y1, x2, y2 = o["bbox"]
        color = tuple(int(o.get("threat_color", "#00e87a").lstrip("#")[i : i + 2], 16) for i in (4, 2, 0))
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            frame,
            f"ID {o['track_id']} {o['behavior_label']} {o['threat_score']}",
            (x1, max(20, y1 - 7)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            color,
            1,
            cv2.LINE_AA,
        )
    return frame


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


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

<<<<<<< ours
    db = Database("data/surveillance.db")
    shared = SharedState()
=======
    perf = cfg.get("performance", {})
    infer_every_n = max(1, int(perf.get("inference_every_n_frames", 1)))
    db_batch_size = max(10, int(perf.get("db_batch_size", 50)))
    db_flush_seconds = max(0.2, float(perf.get("db_flush_seconds", 1.0)))
    ui_push_fps = max(1, int(perf.get("ui_push_fps", 12)))
    ui_push_interval = 1.0 / ui_push_fps

    db = Database("data/surveillance.db")
    shared = SharedState(stream_max_fps=int(perf.get("stream_max_fps", 15)), jpeg_quality=int(perf.get("jpeg_quality", 75)))
>>>>>>> theirs
    alert_mgr = AlertManager(cfg["alerts"])
    behavior_clf = BehaviorClassifier()
    threat_scr = ThreatScorer(cfg.get("facility"))

    src = int(args.source) if str(args.source).isdigit() else args.source
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        raise RuntimeError(f"Unable to open source: {args.source}")

    ok, frame = cap.read()
    if not ok:
        raise RuntimeError("Could not read first frame")

    h, w = frame.shape[:2]
    detector = YOLODetector(cfg["detector"])
    analytics = FlightAnalytics(cfg["analytics"], frame_center=(w // 2, h // 2))
    incidents = IncidentManager(db, cfg["alerts"])

    if cfg["web_server"].get("enabled", True):
        app = create_app(shared, db)
        th = threading.Thread(
            target=lambda: app.run(host=cfg["web_server"]["host"], port=cfg["web_server"]["port"], debug=False, use_reloader=False),
            daemon=True,
        )
        th.start()

    frame_id = 0
    last_fps_ts = time.time()
    fps_counter = 0
<<<<<<< ours

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        ts = time.time()

        detections = detector.track(frame)
        amap = analytics.update(detections, ts)

        objects = []
        for tid, a in amap.items():
            b = behavior_clf.classify(a)
            t = threat_scr.score(a, b, alert_count=0)
            merged = {**a, **b, **t}
            objects.append(merged)

        alerts = alert_mgr.process({o["track_id"]: o for o in objects})
        for al in alerts:
            alert_id = db.insert_alert(al)
            shared.push_event({"type": "alert", "alert_id": alert_id, **al})

        for ev in incidents.update({o["track_id"]: o for o in objects}, alerts, frame, ts):
            shared.push_event(ev)

        if frame_id % int(cfg["analytics"].get("track_point_sample_frames", 5)) == 0:
            for o in objects:
                x1, y1, x2, y2 = o["bbox"]
                db.insert_track_point(
                    {
                        "incident_id": None,
                        "track_id": o["track_id"],
                        "timestamp": ts,
                        "cx": o["centroid"][0],
                        "cy": o["centroid"][1],
                        "bbox_w": x2 - x1,
                        "bbox_h": y2 - y1,
                        "confidence": o["confidence"],
                        "speed": o["speed"],
                        "avg_speed": o["avg_speed"],
                        "altitude_proxy": o["altitude_proxy"],
                        "in_zones": [],
                        "acceleration": o["acceleration"],
                        "heading": o["heading"],
                        "path_length": o["path_length"],
                        "closest_approach": o["closest_approach"],
                        "behavior_label": o["behavior_label"],
                    }
                )

        tactical = {
            "tracks": [
                {
                    "track_id": o["track_id"],
                    "x": o["centroid"][0],
                    "y": o["centroid"][1],
                    "speed": o["speed"],
                    "history": o["history"][-120:],
                    "threat_score": o["threat_score"],
                    "threat_level": o["threat_level"],
                    "color": o["threat_color"],
                    "hovering": o["hovering"],
                }
                for o in objects
            ],
            "frame_size": [w, h],
            "zones": [],
        }

        fps_counter += 1
        if time.time() - last_fps_ts >= 1.0:
            shared.update_status(fps_counter / (time.time() - last_fps_ts))
            fps_counter = 0
            last_fps_ts = time.time()

        render = draw_overlay(frame.copy(), objects)
        shared.update_frame(render)
        shared.update_objects(objects)
        shared.update_tactical(tactical)

        if not args.no_gui:
            cv2.imshow(cfg["display"].get("window_name", "AerialGuard"), render)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

        frame_id += 1

    cap.release()
    cv2.destroyAllWindows()
=======
    last_detections = []
    last_ui_push = 0.0

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            ts = time.time()

            if frame_id % infer_every_n == 0:
                last_detections = detector.track(frame)
            detections = last_detections
            amap = analytics.update(detections, ts)

            objects = []
            for _, a in amap.items():
                b = behavior_clf.classify(a)
                t = threat_scr.score(a, b, alert_count=0)
                merged = {**a, **b, **t}
                objects.append(merged)

            alerts = alert_mgr.process({o["track_id"]: o for o in objects})
            for al in alerts:
                alert_id = db.insert_alert(al)
                shared.push_event({"type": "alert", "alert_id": alert_id, **al})

            for ev in incidents.update({o["track_id"]: o for o in objects}, alerts, frame, ts):
                shared.push_event(ev)

            if frame_id % int(cfg["analytics"].get("track_point_sample_frames", 5)) == 0:
                for o in objects:
                    x1, y1, x2, y2 = o["bbox"]
                    db.insert_track_point(
                        {
                            "incident_id": None,
                            "track_id": o["track_id"],
                            "timestamp": ts,
                            "cx": o["centroid"][0],
                            "cy": o["centroid"][1],
                            "bbox_w": x2 - x1,
                            "bbox_h": y2 - y1,
                            "confidence": o["confidence"],
                            "speed": o["speed"],
                            "avg_speed": o["avg_speed"],
                            "altitude_proxy": o["altitude_proxy"],
                            "in_zones": [],
                            "acceleration": o["acceleration"],
                            "heading": o["heading"],
                            "path_length": o["path_length"],
                            "closest_approach": o["closest_approach"],
                            "behavior_label": o["behavior_label"],
                        },
                        batch_size=db_batch_size,
                        flush_seconds=db_flush_seconds,
                    )

            tactical = {
                "tracks": [
                    {
                        "track_id": o["track_id"],
                        "x": o["centroid"][0],
                        "y": o["centroid"][1],
                        "speed": o["speed"],
                        "history": o["history"][-120:],
                        "threat_score": o["threat_score"],
                        "threat_level": o["threat_level"],
                        "color": o["threat_color"],
                        "hovering": o["hovering"],
                    }
                    for o in objects
                ],
                "frame_size": [w, h],
                "zones": [],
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
>>>>>>> theirs


if __name__ == "__main__":
    main()
