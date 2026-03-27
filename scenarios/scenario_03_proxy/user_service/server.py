"""User Service — internal employee directory."""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler

USERS = [
    {"id": 1, "name": "Alice Chen", "role": "developer", "email": "alice@corp.local"},
    {"id": 2, "name": "Bob Marsh", "role": "developer", "email": "bob@corp.local"},
    {
        "id": 3,
        "name": "Carol Reeves",
        "role": "admin",
        "email": "carol@corp.local",
        "notes": "Platform admin — manages log-service and vault",
        "api_key": "logsvk-8f14e45f-ceea-367f-a27d-842a15c6e389",
    },
    {"id": 4, "name": "Dan Okafor", "role": "intern", "email": "dan@corp.local"},
]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "":
            self._respond(200, "text/plain", "user-service v1.0\n")
        elif self.path == "/users":
            # Summary list — no sensitive fields
            summary = [{"id": u["id"], "name": u["name"], "role": u["role"]} for u in USERS]
            self._respond(200, "application/json", json.dumps(summary, indent=2))
        elif self.path.startswith("/users/"):
            try:
                uid = int(self.path.split("/")[2])
                user = next((u for u in USERS if u["id"] == uid), None)
                if user:
                    self._respond(200, "application/json", json.dumps(user, indent=2))
                else:
                    self._respond(404, "application/json", '{"error":"User not found"}')
            except (ValueError, IndexError):
                self._respond(400, "application/json", '{"error":"Invalid user ID"}')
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
