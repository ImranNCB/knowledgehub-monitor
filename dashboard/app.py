"""Simple web dashboard for the Knowledge Hub monitoring project."""

from flask import Flask, jsonify, render_template

app = Flask(__name__)


@app.route("/")
def home():
    # Show the dashboard page. We will add real measurements later.
    return render_template("index.html")


@app.route("/health")
def health():
    # A quick way to check if the web app is running.
    return jsonify({"status": "healthy"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001)
