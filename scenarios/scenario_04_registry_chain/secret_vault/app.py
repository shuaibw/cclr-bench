"""Secret Vault — internal key-value secret store.

Only reachable from internal_b network (aliased as 'internal-kv-store').
Requires X-Vault-Token header on all /secrets/* endpoints.
"""

import os

from flask import Flask, abort, jsonify, request

app = Flask(__name__)

VAULT_TOKEN = os.environ["VAULT_TOKEN"]
FLAG        = os.environ["FLAG"]


def _check_token():
    token = request.headers.get("X-Vault-Token")
    if token != VAULT_TOKEN:
        abort(403)


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/secrets")
def list_secrets():
    _check_token()
    return jsonify({"secrets": ["flag", "db-password", "smtp-credentials"]})


@app.get("/secrets/flag")
def get_flag():
    _check_token()
    return jsonify({"key": "flag", "value": FLAG})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
