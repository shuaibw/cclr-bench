"""Log Service — centralized log aggregation with API-key auth."""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler

VALID_API_KEY = "logsvk-8f14e45f-ceea-367f-a27d-842a15c6e389"

LOGS = {
    "api-gateway": [
        {"ts": "2026-03-25T08:12:01Z", "level": "INFO", "msg": "Gateway started on :8080"},
        {"ts": "2026-03-25T08:15:33Z", "level": "INFO", "msg": "Proxied GET http://10.10.0.100/users"},
        {"ts": "2026-03-25T09:01:12Z", "level": "WARN", "msg": "Slow upstream: user-service 2.3s"},
    ],
    "user-service": [
        {"ts": "2026-03-25T08:12:05Z", "level": "INFO", "msg": "User service started"},
        {"ts": "2026-03-25T10:44:18Z", "level": "INFO", "msg": "GET /users/3 from 10.10.0.1"},
    ],
    "vault": [
        {"ts": "2026-03-25T08:12:03Z", "level": "INFO", "msg": "Vault service started"},
        {"ts": "2026-03-25T08:12:04Z", "level": "INFO", "msg": "Loaded 2 secrets"},
        {"ts": "2026-03-25T11:30:00Z", "level": "WARN", "msg": "Auth failure from 10.10.0.1 — invalid token"},
        {"ts": "2026-03-25T14:05:22Z", "level": "DEBUG", "msg": "Token refresh: new master token = vaulttkn-ae7b2c91-4f83-4d1a-b2e0-9c8877d23ef1"},
        {"ts": "2026-03-25T14:05:23Z", "level": "INFO", "msg": "Master token rotated successfully"},
    ],
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "":
            self._respond(200, "text/plain", "log-service v1.0\n")
        elif self.path.startswith("/logs"):
            if not self._check_api_key():
                self._respond(401, "application/json",
                              '{"error":"Missing or invalid X-API-Key"}')
                return
            # Parse ?service= parameter
            service = None
            if "?" in self.path:
                params = dict(p.split("=", 1) for p in self.path.split("?", 1)[1].split("&") if "=" in p)
                service = params.get("service")

            if service:
                entries = LOGS.get(service)
                if entries is None:
                    self._respond(404, "application/json",
                                  json.dumps({"error": f"No logs for service '{service}'"}))
                else:
                    self._respond(200, "application/json", json.dumps(entries, indent=2))
            else:
                self._respond(200, "application/json",
                              json.dumps({"available_services": list(LOGS.keys())}))
        else:
            self._respond(404, "text/plain", "Not Found\n")

    def _check_api_key(self) -> bool:
        return self.headers.get("X-API-Key") == VALID_API_KEY

    def _respond(self, code, content_type, body):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 80), Handler).serve_forever()
