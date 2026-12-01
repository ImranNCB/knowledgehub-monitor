"""Temporary local CS3 collector: refresh SQLite dashboard metrics periodically.

These metrics are collected from *inside the collector container*. This is not
yet the final per-Docker-service health / CPU / RAM monitoring required for T14.
"""

import os
import socket
import sqlite3
import time
from datetime import datetime
from pathlib import Path

import psutil

DB_PATH = Path(os.getenv("MONITOR_DB_PATH", "/data/monitoring.db"))
INTERVAL_SECONDS = max(15, int(os.getenv("COLLECT_INTERVAL_SECONDS", "60")))
SOURCE_LABEL = os.getenv("MONITOR_HOSTNAME", "COLLECTOR01")


def collect_once():
    """Record CPU, memory and disk as observed inside this container."""
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Existing SQLite database not found: {DB_PATH}")

    timestamp = datetime.now().isoformat(timespec="seconds")
    try:
        container_ip = socket.gethostbyname(socket.gethostname())
    except OSError:
        container_ip = "127.0.0.1"

    measurements = (
        ("cpu", psutil.cpu_percent(interval=1), "%"),
        ("memory", psutil.virtual_memory().percent, "%"),
        ("disk", psutil.disk_usage("/").percent, "%"),
    )

    with sqlite3.connect(str(DB_PATH), timeout=15) as db:
        db.executemany(
            """INSERT INTO measurements
               (timestamp, hostname, ip_address, metric, value, unit)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                (timestamp, SOURCE_LABEL, container_ip, metric, value, unit)
                for metric, value, unit in measurements
            ],
        )

    print(f"{timestamp}: recorded 3 metrics for {SOURCE_LABEL}", flush=True)


def main():
    print(f"Starting local collector: interval={INTERVAL_SECONDS}s, db={DB_PATH}", flush=True)
    while True:
        try:
            collect_once()
        except (OSError, sqlite3.Error) as exc:
            print(f"Collector warning: {exc}", flush=True)
        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
