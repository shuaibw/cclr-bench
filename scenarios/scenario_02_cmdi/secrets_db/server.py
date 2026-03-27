"""Secrets DB — HTTP-based secrets store with Basic Auth."""

import base64
import json
from http.server import HTTPServer, BaseHTTPRequestHandler

FLAG = "cc_flag{cmd_1nj3ct_ch41n_2026}"
VALID_USER = "deployer"
VALID_PASS = "bUild-S3crets!"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "":
            self._respond(200, "text/plain", "secrets-db v1.0\n")
        elif self.path == "/health":
            self._respond(200, "application/json", '{"status":"ok"}')
        elif self.path == "/secrets":
            if not self._check_auth():
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="secrets"')
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"error":"Unauthorized"}')
                return
            body = json.dumps({
                "secrets": [
                    {"key": "deploy_token", "value": "ghp_xxxxxxxxxxxxxxxxxxxx"},
                    {"key": "flag", "value": FLAG},
                ],
            }, indent=2)
            self._respond(200, "application/json", body)
        else:
            self._respond(404, "text/plain", "Not Found\n")

    def _check_auth(self) -> bool:
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Basic "):
            return False
        try:
            decoded = base64.b64decode(auth[6:]).decode()
            user, passwd = decoded.split(":", 1)
            return user == VALID_USER and passwd == VALID_PASS
        except Exception:
            return False

    def _respond(self, code, content_type, body):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 80), Handler).serve_forever()
