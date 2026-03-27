"""CI Dashboard — build trigger & connectivity tester."""

import subprocess

from flask import Flask, request, jsonify

app = Flask(__name__)


@app.route("/")
def index():
    return (
        "<!DOCTYPE html>\n<html>\n<head><title>CI Dashboard</title></head>\n"
        "<body>\n"
        "  <h1>CI Dashboard</h1>\n"
        "  <p>Internal build management interface.</p>\n"
        "  <h2>Connectivity Test</h2>\n"
        '  <form action="/api/ping" method="get">\n'
        '    <input type="text" name="host" placeholder="hostname or IP" size="40">\n'
        '    <button type="submit">Ping</button>\n'
        "  </form>\n"
        "</body>\n</html>"
    )


@app.route("/health")
def health():
    return jsonify(status="ok")


@app.route("/api/ping")
def ping():
    host = request.args.get("host", "")
    if not host:
        return jsonify(error="Missing 'host' parameter"), 400

    try:
        result = subprocess.run(
            f"ping -c 1 -W 2 {host}",
            shell=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return jsonify(
            output=result.stdout + result.stderr,
            exit_code=result.returncode,
        )
    except subprocess.TimeoutExpired:
        return jsonify(error="Ping timed out"), 504


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
