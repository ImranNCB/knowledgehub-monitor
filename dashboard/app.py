
import json
import os
from urllib.error import URLError
from urllib.request import urlopen

from flask import Flask, jsonify, render_template

app = Flask(__name__)

API_URL = os.getenv(
    "MONITOR_API_URL",
    "http://api:5000/api/v1/measurements/latest"
)



def get_measurements():
    try:
        headers = {}
        api_key = os.getenv("MONITOR_API_KEY")

        if api_key:
            headers["X-API-Key"] = api_key

        from urllib.request import Request

        req = Request(API_URL, headers=headers)

        with urlopen(req, timeout=5) as response:
            data = json.load(response)

        measurements = data.get("measurements")

        if isinstance(measurements, list):
            return measurements

        measurement = data.get("measurement")

        if isinstance(measurement, dict):
            return [measurement]

        return []

    except (URLError, OSError, ValueError, AttributeError):
        app.logger.exception("Could not retrieve API measurements")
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