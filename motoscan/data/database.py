"""Small SQLite foundation for future vehicle and scan records."""
from pathlib import Path
import json
import sqlite3


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS vehicles (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    model_year INTEGER,
                    engine TEXT,
                    vin TEXT UNIQUE,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS scans (
                    id INTEGER PRIMARY KEY,
                    vehicle_id INTEGER REFERENCES vehicles(id),
                    mode TEXT NOT NULL DEFAULT 'simulation',
                    fault_count INTEGER NOT NULL DEFAULT 0,
                    vehicle_name TEXT NOT NULL DEFAULT 'Vehicle',
                    connection_label TEXT NOT NULL DEFAULT '',
                    rpm INTEGER,
                    coolant_c INTEGER,
                    battery_v REAL,
                    speed_kmh INTEGER,
                    engine_load_pct INTEGER,
                    intake_c INTEGER,
                    fuel_pct INTEGER,
                    dtc_codes TEXT NOT NULL DEFAULT '[]',
                    health_score INTEGER,
                    pending_dtc_codes TEXT,
                    permanent_dtc_codes TEXT,
                    readiness_json TEXT,
                    mil_on INTEGER,
                    freeze_frame_json TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_scans_created_at ON scans(created_at DESC);
                CREATE TABLE IF NOT EXISTS inspections (
                    id INTEGER PRIMARY KEY,
                    vehicle_name TEXT NOT NULL,
                    score INTEGER,
                    answers_json TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS app_preferences (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )
            # Add fields to databases created by earlier MotoScan milestones.
            existing = {row[1] for row in connection.execute("PRAGMA table_info(scans)")}
            migrations = {
                "vehicle_name": "TEXT NOT NULL DEFAULT 'Vehicle'",
                "connection_label": "TEXT NOT NULL DEFAULT ''",
                "rpm": "INTEGER",
                "coolant_c": "INTEGER",
                "battery_v": "REAL",
                "speed_kmh": "INTEGER",
                "engine_load_pct": "INTEGER",
                "intake_c": "INTEGER",
                "fuel_pct": "INTEGER",
                "dtc_codes": "TEXT NOT NULL DEFAULT '[]'",
                "health_score": "INTEGER",
                "pending_dtc_codes": "TEXT",
                "permanent_dtc_codes": "TEXT",
                "readiness_json": "TEXT",
                "mil_on": "INTEGER",
                "freeze_frame_json": "TEXT",
            }
            for column, definition in migrations.items():
                if column not in existing:
                    connection.execute(f"ALTER TABLE scans ADD COLUMN {column} {definition}")

    def get_preference(self, key: str, default: str = "") -> str:
        with sqlite3.connect(self.path) as connection:
            row = connection.execute("SELECT value FROM app_preferences WHERE key = ?", (key,)).fetchone()
        return row[0] if row else default

    def set_preference(self, key: str, value: str) -> None:
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                "INSERT INTO app_preferences (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )

    def save_scan(self, snapshot, vehicle_name: str, health_score: int | None) -> int:
        mode = "simulation" if snapshot.connection_label == "SIMULATION MODE" else "live"
        readiness = snapshot.readiness_monitors
        if readiness is not None:
            readiness = [
                {"name": item.name, "supported": item.supported, "complete": item.complete}
                for item in readiness
            ]
        with sqlite3.connect(self.path) as connection:
            cursor = connection.execute(
                """INSERT INTO scans (
                    mode, fault_count, vehicle_name, connection_label, rpm, coolant_c,
                    battery_v, speed_kmh, engine_load_pct, intake_c, fuel_pct,
                    dtc_codes, health_score, pending_dtc_codes, permanent_dtc_codes,
                    readiness_json, mil_on, freeze_frame_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    mode, snapshot.fault_count, vehicle_name, snapshot.connection_label,
                    snapshot.rpm, snapshot.coolant_c, snapshot.battery_v, snapshot.speed_kmh,
                    snapshot.engine_load_pct, snapshot.intake_c, snapshot.fuel_pct,
                    json.dumps(snapshot.dtc_codes), health_score,
                    json.dumps(snapshot.pending_dtc_codes) if snapshot.pending_dtc_codes is not None else None,
                    json.dumps(snapshot.permanent_dtc_codes) if snapshot.permanent_dtc_codes is not None else None,
                    json.dumps(readiness) if readiness is not None else None,
                    int(snapshot.mil_on) if snapshot.mil_on is not None else None,
                    json.dumps(snapshot.freeze_frame) if snapshot.freeze_frame is not None else None,
                ),
            )
            return int(cursor.lastrowid)

    def list_scans(self, limit: int = 200) -> list[dict]:
        with sqlite3.connect(self.path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                "SELECT * FROM scans ORDER BY created_at DESC, id DESC LIMIT ?", (limit,)
            ).fetchall()
        result = []
        for row in rows:
            record = dict(row)
            for column, default in (
                ("dtc_codes", []), ("pending_dtc_codes", None),
                ("permanent_dtc_codes", None), ("readiness_json", None),
                ("freeze_frame_json", None),
            ):
                stored = record.get(column)
                try:
                    value = json.loads(stored) if stored is not None else default
                except (TypeError, json.JSONDecodeError):
                    value = default
                key = "readiness_monitors" if column == "readiness_json" else (
                    "freeze_frame" if column == "freeze_frame_json" else column
                )
                record[key] = value
            result.append(record)
        return result

    def delete_scan(self, scan_id: int) -> bool:
        """Delete one explicitly selected scan-history row."""
        with sqlite3.connect(self.path) as connection:
            cursor = connection.execute("DELETE FROM scans WHERE id = ?", (scan_id,))
            return cursor.rowcount > 0

    def save_inspection(self, vehicle_name: str, answers: dict[str, str], notes: str, score: int | None) -> int:
        with sqlite3.connect(self.path) as connection:
            cursor = connection.execute(
                "INSERT INTO inspections (vehicle_name, score, answers_json, notes) VALUES (?, ?, ?, ?)",
                (vehicle_name, score, json.dumps(answers, ensure_ascii=True), notes),
            )
            return int(cursor.lastrowid)

    def list_inspections(self, limit: int = 100) -> list[dict]:
        with sqlite3.connect(self.path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                "SELECT id, vehicle_name, score, created_at FROM inspections ORDER BY created_at DESC, id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_inspection(self, inspection_id: int) -> dict | None:
        with sqlite3.connect(self.path) as connection:
            connection.row_factory = sqlite3.Row
            row = connection.execute("SELECT * FROM inspections WHERE id = ?", (inspection_id,)).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["answers"] = json.loads(result.pop("answers_json") or "{}")
        return result
