from __future__ import annotations

import json
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any

import cv2
from flask import Flask, Response, jsonify, render_template, request, send_file

from .database import Database


class SharedState:
    def __init__(self, stream_max_fps: int = 15, jpeg_quality: int = 75) -> None:
        self.lock = threading.Lock()
        self.frame_jpg: bytes | None = None
        self.objects: list[dict[str, Any]] = []
        self.tactical: dict[str, Any] = {"tracks": [], "frame_size": [1280, 720]}
        self.status: dict[str, Any] = {"fps": 0, "risk_score": 0, "object_count": 0, "uptime": 0}
        self.events: deque[dict[str, Any]] = deque(maxlen=500)
        self.start_ts = time.time()
        self.stream_interval = 1 / max(1, stream_max_fps)
        self.jpeg_quality = max(30, min(95, int(jpeg_quality)))
        self._last_encoded = 0.0

    def update_frame(self, frame) -> None:
        now = time.time()
        if now - self._last_encoded < self.stream_interval:
            return
        ok, jpg = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), self.jpeg_quality])
        if ok:
            with self.lock:
                self.frame_jpg = jpg.tobytes()
                self._last_encoded = now

    def update_objects(self, objects: list[dict[str, Any]]) -> None:
        with self.lock:
            self.objects = objects
            risk = max([o.get("threat_score", 0) for o in objects], default=0)
            self.status["risk_score"] = risk
            self.status["object_count"] = len(objects)
            self.status["uptime"] = int(time.time() - self.start_ts)

    def update_tactical(self, tactical: dict[str, Any]) -> None:
        with self.lock:
            self.tactical = tactical

    def update_status(self, fps: float) -> None:
        with self.lock:
            self.status["fps"] = fps

    def push_event(self, event: dict[str, Any]) -> None:
        with self.lock:
            self.events.append(event)


def create_app(shared: SharedState, db: Database, clips_dir: str = "data/clips") -> Flask:
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    clips_dir = str(Path(clips_dir))

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/video_feed")
    def video_feed():
        def gen():
            while True:
                with shared.lock:
                    frame = shared.frame_jpg
                if frame is None:
                    time.sleep(0.04)
                    continue
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n")
                time.sleep(shared.stream_interval)

        return Response(gen(), mimetype="multipart/x-mixed-replace; boundary=frame")

    @app.get("/api/events")
    def events():
        def stream():
            last_idx = 0
            while True:
                with shared.lock:
                    evs = list(shared.events)
                if last_idx < len(evs):
                    for e in evs[last_idx:]:
                        yield f"event: {e.get('type', 'status')}\ndata: {json.dumps(e)}\n\n"
                    last_idx = len(evs)
                else:
                    yield "event: heartbeat\ndata: {}\n\n"
                time.sleep(1.0)

        return Response(stream(), mimetype="text/event-stream")

    @app.get("/api/status")
    def api_status():
        incidents_today = db.count_incidents()
        with shared.lock:
            st = dict(shared.status)
        st["incidents_today"] = incidents_today
        st["db_ok"] = True
        return jsonify(st)

    @app.get("/api/objects")
    def api_objects():
        with shared.lock:
            objs = list(shared.objects)
        objs.sort(key=lambda x: x.get("threat_score", 0), reverse=True)
        return jsonify(objs)

    @app.get("/api/zones")
    def api_zones():
        return jsonify({"zones": [], "status": "disabled"})

    @app.get("/api/tactical")
    def api_tactical():
        with shared.lock:
            payload = dict(shared.tactical)
        return jsonify(payload)

    @app.get("/api/overview")
    def api_overview():
        with shared.lock:
            status = dict(shared.status)
            objects = list(shared.objects)
            tactical = dict(shared.tactical)
        status["incidents_today"] = db.count_incidents()
        status["db_ok"] = True
        objects.sort(key=lambda x: x.get("threat_score", 0), reverse=True)
        return jsonify({"status": status, "objects": objects, "tactical": tactical})

    @app.get("/api/incidents")
    def api_incidents():
        limit = int(request.args.get("limit", 50))
        offset = int(request.args.get("offset", 0))
        return jsonify(db.get_incidents(limit=limit, offset=offset))

    @app.get("/api/incidents/<int:incident_id>")
    def api_incident(incident_id: int):
        inc = db.get_incident(incident_id)
        if inc is None:
            return jsonify({"error": "not found"}), 404
        points = db.get_track_history(track_id=inc["track_id"], limit=1000)
        alerts = [a for a in db.get_alert_queue(status=None, limit=2000) if a.get("incident_id") == incident_id or a.get("track_id") == inc["track_id"]]
        return jsonify({"incident": inc, "track_points": points, "alerts": alerts})

    @app.get("/api/incidents/<int:incident_id>/clip")
    def api_clip(incident_id: int):
        path = Path(clips_dir) / f"inc_{incident_id:05d}.mp4"
        if not path.exists():
            return jsonify({"error": "clip not found"}), 404
        return send_file(path, mimetype="video/mp4")

    @app.get("/api/incidents/<int:incident_id>/thumb")
    def api_thumb(incident_id: int):
        path = Path(clips_dir) / f"inc_{incident_id:05d}_thumb.jpg"
        if not path.exists():
            return jsonify({"error": "thumb not found"}), 404
        return send_file(path, mimetype="image/jpeg")

    @app.get("/api/alerts/queue")
    def api_alerts_queue():
        status = request.args.get("status")
        limit = int(request.args.get("limit", 100))
        return jsonify(db.get_alert_queue(status=status, limit=limit))

    @app.post("/api/alerts/<int:alert_id>/status")
    def api_alert_status(alert_id: int):
        payload = request.json or {}
        status = payload.get("status", "resolved")
        db.update_alert_status(alert_id, status)
        return jsonify({"ok": True})

    return app
