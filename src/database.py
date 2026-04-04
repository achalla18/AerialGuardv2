from __future__ import annotations

import json
import sqlite3
<<<<<<< ours
=======
import threading
import time
>>>>>>> theirs
from pathlib import Path
from typing import Any


class Database:
    def __init__(self, db_path: str = "data/surveillance.db") -> None:
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
<<<<<<< ours
=======
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("PRAGMA temp_store=MEMORY")
        self._lock = threading.Lock()
        self._track_point_buffer: list[tuple[Any, ...]] = []
        self._last_track_flush = time.time()
>>>>>>> theirs
        self._init_schema()

    def _init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                track_id INTEGER,
                start_time REAL,
                end_time REAL,
                duration REAL,
                max_speed REAL,
                avg_speed REAL,
                frame_count INTEGER,
                zones_entered TEXT,
                triggered_rules TEXT,
                entry_x REAL,
                entry_y REAL,
                exit_x REAL,
                exit_y REAL,
                has_clip INTEGER,
                has_thumb INTEGER,
                summary TEXT,
                hover_duration REAL,
                path_length REAL,
                behavior_tag TEXT,
                closest_approach REAL,
                zone_crossings INTEGER,
                threat_score REAL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS track_points (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id INTEGER,
                track_id INTEGER,
                timestamp REAL,
                cx REAL,
                cy REAL,
                bbox_w REAL,
                bbox_h REAL,
                confidence REAL,
                speed REAL,
                avg_speed REAL,
                altitude_proxy REAL,
                in_zones TEXT,
                acceleration REAL,
                heading REAL,
                path_length REAL,
                closest_approach REAL,
                behavior_label TEXT
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id INTEGER,
                track_id INTEGER,
                timestamp REAL,
                rule TEXT,
                zone TEXT,
                details TEXT,
                status TEXT,
                severity TEXT
            )
            """
        )
        self.conn.commit()

    def insert_alert(self, alert: dict[str, Any], incident_id: int | None = None) -> int:
<<<<<<< ours
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO alerts (incident_id, track_id, timestamp, rule, zone, details, status, severity) VALUES (?,?,?,?,?,?,?,?)",
            (
                incident_id,
                alert["track_id"],
                alert["timestamp"],
                alert["rule"],
                alert.get("zone"),
                json.dumps(alert.get("details", {})),
                alert.get("status", "active"),
                alert.get("severity", "medium"),
            ),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def update_alert_status(self, alert_id: int, status: str) -> None:
        self.conn.execute("UPDATE alerts SET status=? WHERE id=?", (status, alert_id))
        self.conn.commit()

    def insert_track_point(self, payload: dict[str, Any]) -> None:
        self.conn.execute(
=======
        with self._lock:
            cur = self.conn.cursor()
            cur.execute(
                "INSERT INTO alerts (incident_id, track_id, timestamp, rule, zone, details, status, severity) VALUES (?,?,?,?,?,?,?,?)",
                (
                    incident_id,
                    alert["track_id"],
                    alert["timestamp"],
                    alert["rule"],
                    alert.get("zone"),
                    json.dumps(alert.get("details", {})),
                    alert.get("status", "active"),
                    alert.get("severity", "medium"),
                ),
            )
            self.conn.commit()
            return int(cur.lastrowid)

    def update_alert_status(self, alert_id: int, status: str) -> None:
        with self._lock:
            self.conn.execute("UPDATE alerts SET status=? WHERE id=?", (status, alert_id))
            self.conn.commit()

    def insert_track_point(self, payload: dict[str, Any], batch_size: int = 50, flush_seconds: float = 1.0) -> None:
        row = (
            payload.get("incident_id"),
            payload.get("track_id"),
            payload.get("timestamp"),
            payload.get("cx"),
            payload.get("cy"),
            payload.get("bbox_w"),
            payload.get("bbox_h"),
            payload.get("confidence"),
            payload.get("speed"),
            payload.get("avg_speed"),
            payload.get("altitude_proxy"),
            json.dumps(payload.get("in_zones", [])),
            payload.get("acceleration"),
            payload.get("heading"),
            payload.get("path_length"),
            payload.get("closest_approach"),
            payload.get("behavior_label"),
        )
        with self._lock:
            self._track_point_buffer.append(row)
            elapsed = time.time() - self._last_track_flush
            if len(self._track_point_buffer) >= batch_size or elapsed >= flush_seconds:
                self._flush_track_points_locked()

    def flush(self) -> None:
        with self._lock:
            self._flush_track_points_locked()

    def _flush_track_points_locked(self) -> None:
        if not self._track_point_buffer:
            return
        self.conn.executemany(
>>>>>>> theirs
            """
            INSERT INTO track_points
            (incident_id, track_id, timestamp, cx, cy, bbox_w, bbox_h, confidence, speed, avg_speed, altitude_proxy,
            in_zones, acceleration, heading, path_length, closest_approach, behavior_label)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
<<<<<<< ours
            (
                payload.get("incident_id"),
                payload.get("track_id"),
                payload.get("timestamp"),
                payload.get("cx"),
                payload.get("cy"),
                payload.get("bbox_w"),
                payload.get("bbox_h"),
                payload.get("confidence"),
                payload.get("speed"),
                payload.get("avg_speed"),
                payload.get("altitude_proxy"),
                json.dumps(payload.get("in_zones", [])),
                payload.get("acceleration"),
                payload.get("heading"),
                payload.get("path_length"),
                payload.get("closest_approach"),
                payload.get("behavior_label"),
            ),
        )
        self.conn.commit()

    def create_incident(self, payload: dict[str, Any]) -> int:
        cur = self.conn.cursor()
        cur.execute("INSERT INTO incidents (track_id, start_time) VALUES (?,?)", (payload["track_id"], payload["start_time"]))
        self.conn.commit()
        return int(cur.lastrowid)

    def close_incident(self, incident_id: int, payload: dict[str, Any]) -> None:
        self.conn.execute(
            """
            UPDATE incidents
            SET end_time=?, duration=?, max_speed=?, avg_speed=?, frame_count=?, zones_entered=?, triggered_rules=?,
                entry_x=?, entry_y=?, exit_x=?, exit_y=?, has_clip=?, has_thumb=?, summary=?, hover_duration=?,
                path_length=?, behavior_tag=?, closest_approach=?, zone_crossings=?, threat_score=?
            WHERE id=?
            """,
            (
                payload.get("end_time"),
                payload.get("duration"),
                payload.get("max_speed"),
                payload.get("avg_speed"),
                payload.get("frame_count"),
                json.dumps(payload.get("zones_entered", [])),
                json.dumps(payload.get("triggered_rules", [])),
                payload.get("entry_x"),
                payload.get("entry_y"),
                payload.get("exit_x"),
                payload.get("exit_y"),
                int(bool(payload.get("has_clip"))),
                int(bool(payload.get("has_thumb"))),
                payload.get("summary"),
                payload.get("hover_duration"),
                payload.get("path_length"),
                payload.get("behavior_tag"),
                payload.get("closest_approach"),
                payload.get("zone_crossings", 0),
                payload.get("threat_score"),
                incident_id,
            ),
        )
        self.conn.commit()
=======
            self._track_point_buffer,
        )
        self.conn.commit()
        self._track_point_buffer.clear()
        self._last_track_flush = time.time()

    def create_incident(self, payload: dict[str, Any]) -> int:
        with self._lock:
            cur = self.conn.cursor()
            cur.execute("INSERT INTO incidents (track_id, start_time) VALUES (?,?)", (payload["track_id"], payload["start_time"]))
            self.conn.commit()
            return int(cur.lastrowid)

    def close_incident(self, incident_id: int, payload: dict[str, Any]) -> None:
        with self._lock:
            self.conn.execute(
                """
                UPDATE incidents
                SET end_time=?, duration=?, max_speed=?, avg_speed=?, frame_count=?, zones_entered=?, triggered_rules=?,
                    entry_x=?, entry_y=?, exit_x=?, exit_y=?, has_clip=?, has_thumb=?, summary=?, hover_duration=?,
                    path_length=?, behavior_tag=?, closest_approach=?, zone_crossings=?, threat_score=?
                WHERE id=?
                """,
                (
                    payload.get("end_time"),
                    payload.get("duration"),
                    payload.get("max_speed"),
                    payload.get("avg_speed"),
                    payload.get("frame_count"),
                    json.dumps(payload.get("zones_entered", [])),
                    json.dumps(payload.get("triggered_rules", [])),
                    payload.get("entry_x"),
                    payload.get("entry_y"),
                    payload.get("exit_x"),
                    payload.get("exit_y"),
                    int(bool(payload.get("has_clip"))),
                    int(bool(payload.get("has_thumb"))),
                    payload.get("summary"),
                    payload.get("hover_duration"),
                    payload.get("path_length"),
                    payload.get("behavior_tag"),
                    payload.get("closest_approach"),
                    payload.get("zone_crossings", 0),
                    payload.get("threat_score"),
                    incident_id,
                ),
            )
            self.conn.commit()
>>>>>>> theirs

    def get_incidents(self, limit: int, offset: int) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM incidents WHERE end_time IS NOT NULL ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
        return [dict(r) for r in rows]

    def get_incident(self, incident_id: int) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
        return dict(row) if row else None

    def get_alert_queue(self, status: str | None, limit: int) -> list[dict[str, Any]]:
        if status and status.lower() != "all":
            rows = self.conn.execute("SELECT * FROM alerts WHERE status=? ORDER BY id DESC LIMIT ?", (status, limit)).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def get_track_points(self, since: float | None = None, limit: int = 1000) -> list[dict[str, Any]]:
        if since is None:
            rows = self.conn.execute("SELECT * FROM track_points ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM track_points WHERE timestamp>=? ORDER BY id DESC LIMIT ?", (since, limit)).fetchall()
        return [dict(r) for r in rows]

    def get_track_history(self, track_id: int, limit: int = 1000) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM track_points WHERE track_id=? ORDER BY id DESC LIMIT ?", (track_id, limit)).fetchall()
        return [dict(r) for r in rows]
