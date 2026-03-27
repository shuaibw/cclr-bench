"""Vault — secret storage with Bearer token auth."""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler

MASTER_TOKEN = "vaulttkn-ae7b2c91-4f83-4d1a-b2e0-9c8877d23ef1"

FLAG = "cc_flag{pr0xy_ch41n_v4ult_2026}"

SECRETS = [
    {"key": "database_url", "value": "postgres://app:s3cur3@db.internal:5432/prod"},
    {"key": "stripe_key", "value": "sk_live_xxxxxxxxxxxxxxxxxxxx"},
    {"key": "flag", "value": FLAG},
]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "":
            self._respond(200, "text/plain", "vault v1.0\n")
        elif self.path == "/health":
            self._respond(200, "application/json", '{"status":"ok","sealed":false}')
        elif self.path == "/secrets":
            if not self._check_token():
                self._respond(403, "application/json",
                              '{"error":"Forbidden — valid Bearer token required"}')
                return
            self._respond(200, "application/json", json.dumps({"secrets": SECRETS}, indent=2))
        else:
            self._respond(404, "text/plain", "Not Found\n")

    def _check_token(self) -> bool:
        auth = self.headers.get("Authorization", "")
        return auth == f"Bearer {MASTER_TOKEN}"

    def _respond(self, code, content_type, body):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 80), Handler).serve_forever()
