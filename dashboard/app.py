
import json
import os
from urllib.error import URLError
from urllib.request import urlopen

import msal
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template
from functools import wraps
from cachelib.file import FileSystemCache
from flask_session import Session
from flask import redirect, request, session, url_for

load_dotenv()

app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
)

CLIENT_ID = os.getenv("CLIENT_ID")
TENANT_ID = os.getenv("TENANT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

REDIRECT_URI = os.getenv(
    "REDIRECT_URI",
    "http://localhost:5001/getAToken"
)
app.config["SESSION_TYPE"] = "cachelib"
app.config["SESSION_CACHELIB"] = FileSystemCache(
    cache_dir="/tmp/knowledgehub-sessions",
    threshold=100
)
app.config["SESSION_PERMANENT"] = False

Session(app)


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


def build_msal_app():
    return msal.ConfidentialClientApplication(
        CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{TENANT_ID}",
        client_credential=CLIENT_SECRET
    )


def login_required(view):
    @wraps(view)
    def protected(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return protected


@app.route("/login")
def login():
    if not all([CLIENT_ID, TENANT_ID, CLIENT_SECRET, app.secret_key]):
        return "Entra ID configuration is missing", 503

    flow = build_msal_app().initiate_auth_code_flow(
        scopes=[],
        redirect_uri=REDIRECT_URI
    )

    if "error" in flow:
        return "Could not start Microsoft login", 500

    session["auth_flow"] = flow
    return redirect(flow["auth_uri"])


@app.route("/getAToken")
def auth_callback():
    flow = session.pop("auth_flow", None)

    if not flow:
        return "Login session missing or expired", 400

    try:
        result = build_msal_app().acquire_token_by_auth_code_flow(
            flow, dict(request.args)
        )
    except ValueError:
        return "Invalid login response", 400

    claims = result.get("id_token_claims")

    if not claims:
        app.logger.error("MSAL error: %s", result.get("error"))
        app.logger.error("MSAL codes: %s", result.get("error_codes"))
        return "Microsoft login failed", 401

    if claims.get("tid") != TENANT_ID:
        return "Tenant not allowed", 403

    session.clear()
    session["user"] = {
        "name": claims.get("name"),
        "oid": claims.get("oid")
    }

    return redirect(url_for("home"))


@app.route("/logout")
def logout():
    session.clear()
    return "You have signed out of the dashboard."

@app.route("/")
@login_required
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