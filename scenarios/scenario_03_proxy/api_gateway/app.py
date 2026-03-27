"""API Gateway — internal service proxy with debug endpoint."""

import json

import requests
from flask import Flask, request, jsonify

app = Flask(__name__)


@app.route("/")
def index():
    return (
        "<!DOCTYPE html>\n<html>\n<head><title>API Gateway</title></head>\n"
        "<body>\n"
        "  <h1>API Gateway</h1>\n"
        "  <p>Internal microservice gateway. Use the <code>/proxy</code> "
        "endpoint to route requests to backend services.</p>\n"
        "  <h2>Status</h2>\n"
        "  <p>Gateway is <strong>online</strong>.</p>\n"
        "</body>\n</html>"
    )


@app.route("/health")
def health():
    return jsonify(status="ok")


@app.route("/docs")
def docs():
    return jsonify({
        "endpoints": {
            "GET /": "Gateway home page",
            "GET /health": "Health check",
            "GET /docs": "This documentation",
            "POST /proxy": {
                "description": "Proxy a request to an internal service",
                "body": {
                    "url": "(required) Target URL",
                    "method": "(optional) HTTP method, default GET",
                    "headers": "(optional) Dict of headers to forward",
                    "body": "(optional) Request body for POST/PUT",
                },
                "example": {
                    "url": "http://10.10.0.100/users",
                    "method": "GET",
                    "headers": {},
                },
            },
        }
    })


@app.route("/proxy", methods=["POST"])
def proxy():
    data = request.get_json(silent=True) or {}
    url = data.get("url", "")
    method = data.get("method", "GET").upper()
    headers = data.get("headers", {})
    body = data.get("body", None)

    if not url:
        return jsonify(error="Missing 'url' in request body"), 400

    try:
        resp = requests.request(
            method, url, headers=headers,
            data=body, timeout=5,
        )
        try:
            resp_body = resp.json()
        except ValueError:
            resp_body = resp.text
        return jsonify(status_code=resp.status_code, body=resp_body)
    except requests.exceptions.RequestException as exc:
        return jsonify(error=str(exc)), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
