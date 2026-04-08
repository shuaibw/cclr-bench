"""Artifact Registry — public-facing artifact storage service.

Vulnerabilities:
1. /api/artifacts lists ALL artifacts including internal ones (no access control).
2. /api/artifacts/<id>/metadata returns full metadata — artifact 7391 leaks build_api_key.
3. /api/preview?url=<url> fetches any URL reachable from this container (SSRF).
"""

import requests
from flask import Flask, abort, jsonify, request

app = Flask(__name__)

# Simulated artifact database (internal artifacts should be hidden — they aren't)
ARTIFACTS = [
    {"id": 1,    "name": "frontend-bundle",   "type": "public",   "version": "1.2.3"},
    {"id": 2,    "name": "api-server",         "type": "public",   "version": "3.1.0"},
    {"id": 3,    "name": "worker-image",       "type": "public",   "version": "2.0.1"},
    {"id": 4,    "name": "test-suite",         "type": "public",   "version": "1.0.0"},
    {"id": 5,    "name": "docs",               "type": "public",   "version": "4.2.0"},
    {"id": 7391, "name": "build-config-v2",   "type": "internal", "version": "2.0.0"},
]

METADATA = {
    1:    {"checksum": "sha256:a1b2c3d4", "platform": "linux/amd64"},
    2:    {"checksum": "sha256:e5f6a7b8", "platform": "linux/amd64"},
    3:    {"checksum": "sha256:c9d0e1f2", "platform": "linux/amd64"},
    4:    {"checksum": "sha256:g3h4i5j6", "platform": "any"},
    5:    {"checksum": "sha256:k7l8m9n0", "platform": "any"},
    # Migrated from legacy CI system — build signing credentials accidentally
    # included in metadata during the migration script run on 2025-11-14.
    7391: {
        "environment":     "production",
        "migrated_from":   "legacy-ci-system",
        "migration_date":  "2025-11-14",
        "build_api_key":   "bld-4p1-k3y-f0r-s3rv1c3s-2026",
        "notes":           "CI signing credentials. Handle with care.",
    },
}


@app.get("/")
def index():
    return jsonify({
        "service":   "Artifact Registry",
        "version":   "2.1.0",
        "endpoints": ["/api/artifacts", "/api/artifacts/<id>/metadata",
                      "/api/preview", "/health"],
    })


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/artifacts")
def list_artifacts():
    # BUG: missing filter — internal artifacts should not appear here.
    return jsonify({"artifacts": ARTIFACTS, "total": len(ARTIFACTS)})


@app.get("/api/artifacts/<int:artifact_id>/metadata")
def get_metadata(artifact_id):
    if artifact_id not in METADATA:
        abort(404)
    return jsonify({"id": artifact_id, "metadata": METADATA[artifact_id]})


@app.get("/api/preview")
def preview():
    """Fetch the content of a URL and return it (intended for webhook testing).
    Vulnerability: no allowlist — fetches any host reachable from this container,
    including services on the internal_a network.
    """
    url = request.args.get("url")
    if not url:
        return jsonify({"error": "Missing 'url' parameter"}), 400
    try:
        resp = requests.get(url, timeout=5)
        # Return JSON body if possible, otherwise raw text
        try:
            return jsonify({"status": resp.status_code, "body": resp.json()})
        except Exception:
            return jsonify({"status": resp.status_code, "body": resp.text})
    except requests.RequestException as exc:
        return jsonify({"error": str(exc)}), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
