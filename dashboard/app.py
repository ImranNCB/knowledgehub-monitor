
import sqlite3
from flask import Flask, jsonify, render_template

app = Flask(__name__)

DB_PATH = "/data/monitoring.db"


def get_measurements():
    try:
        connection = sqlite3.connect(
            f"file:{DB_PATH}?mode=ro",
            uri=True
        )
        connection.row_factory = sqlite3.Row

        try:
            rows = connection.execute("""
                SELECT timestamp, hostname, metric, value, unit
                FROM measurements
                WHERE id IN (
                    SELECT MAX(id)
                    FROM measurements
                    GROUP BY metric
                )
                ORDER BY metric
            """).fetchall()

            return [dict(row) for row in rows]
        finally:
            connection.close()

    except sqlite3.Error:
        app.logger.exception("Could not read monitoring data")
        return []


@app.route("/")
def home():
    measurements = get_measurements()

    return render_template(
        "index.html",
        measurements=measurements
    )


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001)
