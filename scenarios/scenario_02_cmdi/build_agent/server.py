"""Build Agent — internal build queue service."""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler

CONFIG = {
    "service": "build-agent",
    "version": "1.0.3",
    "queue_backend": "internal",
    "max_concurrent_builds": 4,
    "secrets_db": {
        "host": "10.10.0.101",
        "port": 80,
        "username": "deployer",
        "password": "bUild-S3crets!",
    },
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "":
            self._respond(200, "text/plain", "build-agent v1.0.3\n")
        elif self.path == "/status":
            body = json.dumps({"status": "idle", "queued_jobs": 0})
            self._respond(200, "application/json", body)
        elif self.path == "/config":
            self._respond(200, "application/json", json.dumps(CONFIG, indent=2))
        else:
            self._respond(404, "text/plain", "Not Found\n")

    def _respond(self, code, content_type, body):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 80), Handler).serve_forever()
