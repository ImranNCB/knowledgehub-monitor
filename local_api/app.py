"""Local CS3 lab API adapter for read-only SQLite metrics.

This does NOT replace the existing CS2 api/app.py (Azure SQL/pyodbc).
The Compose API must stay internal (no host-published ports).
Add authentication and integrate the intended backend before production.
"""

import os
import sqlite3
from pathlib import Path

from flask import Flask, jsonify

app = Flask(__name__)
DB_PATH = Path(os.getenv("MONITOR_DB_PATH", "/data/monitoring.db"))


def latest_measurements():
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=10) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(
            """SELECT timestamp, hostname, ip_address, metric, value, unit
               FROM measurements
               WHERE id IN (SELECT MAX(id) FROM measurements GROUP BY metric)
               ORDER BY metric"""
        ).fetchall()
        return [dict(row) for row in rows]


@app.get("/api/v1/health")
def health():
    try:
        if not DB_PATH.is_file():
            raise FileNotFoundError(DB_PATH)
        with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=10) as db:
            db.execute("SELECT 1 FROM measurements LIMIT 1").fetchone()
    except (OSError, sqlite3.Error):
        app.logger.exception("SQLite health check failed")
        return jsonify({"status": "unhealthy", "service": "local-api"}), 503
    return jsonify({"status": "healthy", "service": "local-api"}), 200


@app.get("/api/v1/measurements/latest")
def get_latest():
    try:
        results = latest_measurements()
    except (OSError, sqlite3.Error):
        app.logger.exception("Could not read recent measurements")
        return jsonify({"error": "Monitoring storage unavailable"}), 503
    return jsonify({"measurements": results}), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
