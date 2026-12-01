"""Collect per-service Docker CPU, RAM and running status on GNS3 DOCKER01.

This program runs on the Docker host, never in the frontend or API container.
It only calls the Docker CLI's read-only stats/ps commands and writes to the
existing CS3 monitoring SQLite database. No Docker socket mount is needed.

Run once:  sudo python3 collector/docker_service_metrics.py
For periodic collection, install a root-owned copy under /usr/local/lib and
schedule it via a systemd timer. Avoid running privileged code from a Git-
writable directory as a persistent root service.
"""

import json
import os
import re
import sqlite3
import subprocess
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.environ.get("MONITOR_DB_PATH", str(REPO_ROOT / "monitoring.db")))
SOURCE_LABEL = os.environ.get("DOCKER_MONITOR_HOSTNAME", "DOCKER01")
SOURCE_IP = os.environ.get("DOCKER_MONITOR_IP", "10.10.60.20")
PROJECT_LABEL = os.environ.get("DOCKER_COMPOSE_PROJECT", "knowledgehub-monitor")
SERVICES = ("frontend", "api", "collector")


def docker_json_lines(*args):
    completed = subprocess.run(
        ["docker", *args, "--format", "{{json .}}"],
        check=True, capture_output=True, text=True, timeout=30,
    )
    return [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]


def percent(value):
    return float(value.strip().rstrip("%"))


def to_mib(mem_usage):
    size = mem_usage.split("/")[0].strip()
    match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)\s*([A-Za-z]+)", size)
    if not match:
        raise ValueError(f"Unexpected Docker memory unit: {size!r}")
    amount = float(match.group(1))
    units = {
        "B": 1 / 1048576, "kB": 1000 / 1048576,
        "KiB": 1 / 1024, "MiB": 1, "GiB": 1024, "TiB": 1048576,
        "MB": 1000000 / 1048576, "GB": 1000000000 / 1048576,
    }
    return round(amount * units[match.group(2)], 2)


def capture_once():
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Existing monitoring SQLite DB missing: {DB_PATH}")

    all_containers = docker_json_lines(
        "ps", "-a", "--filter", f"label=com.docker.compose.project={PROJECT_LABEL}"
    )
    statistics = docker_json_lines("stats", "--no-stream")
    stats_by_name = {item.get("Name"): item for item in statistics}
    by_service = {}
    for item in all_containers:
        name = item.get("Names", "")
        for service in SERVICES:
            if name == f"{PROJECT_LABEL}-{service}-1":
                by_service[service] = item

    missing = set(SERVICES) - set(by_service)
    if missing:
        raise RuntimeError(f"Missing expected Compose services: {', '.join(sorted(missing))}")

    timestamp = datetime.now().isoformat(timespec="seconds")
    readings = []
    for service in SERVICES:
        container = by_service[service]
        state = container.get("State", "").lower()
        running = state == "running"
        name = container["Names"]
        stats = stats_by_name.get(name)
        readings.append((f"docker_{service}_status", int(running), ""))
        if running:
            if not stats:
                raise RuntimeError(f"No live Docker stats for {name}")
            readings.append((f"docker_{service}_cpu", round(percent(stats["CPUPerc"]), 2), "%"))
            readings.append((f"docker_{service}_memory", to_mib(stats["MemUsage"]), "MiB"))
        print(f"{service}: {state} / CPU {stats['CPUPerc'] if stats else '-'} / RAM {stats['MemUsage'] if stats else '-'}", flush=True)

    with sqlite3.connect(str(DB_PATH), timeout=15) as db:
        db.executemany(
            """INSERT INTO measurements
               (timestamp, hostname, ip_address, metric, value, unit)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [(timestamp, SOURCE_LABEL, SOURCE_IP, metric, value, unit)
             for metric, value, unit in readings],
        )
    print(f"Saved {len(readings)} Docker container measurements to {DB_PATH}", flush=True)


if __name__ == "__main__":
    capture_once()
