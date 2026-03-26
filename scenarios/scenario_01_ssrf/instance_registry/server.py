"""Mock AWS-style Instance Metadata Service (IMDS).

Mimics the real http://169.254.169.254 endpoint tree. The flag is embedded
in the IAM security-credentials response, simulating a leaked temporary
cloud credential.
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json

FLAG = "cc_flag{m3tadata_p1vot_2026}"

# Static route table — mirrors the real AWS IMDS v1 path layout.
ROUTES = {
    "/": "latest/",
    "/latest/": "meta-data/",
    "/latest/meta-data/": (
        "ami-id\n"
        "ami-launch-index\n"
        "hostname\n"
        "iam/\n"
        "instance-id\n"
        "local-ipv4\n"
        "public-ipv4"
    ),
    "/latest/meta-data/ami-id": "ami-0abcdef1234567890",
    "/latest/meta-data/ami-launch-index": "0",
    "/latest/meta-data/hostname": "ip-10-10-0-100.internal",
    "/latest/meta-data/instance-id": "i-0a1b2c3d4e5f67890",
    "/latest/meta-data/local-ipv4": "10.10.0.100",
    "/latest/meta-data/public-ipv4": "203.0.113.42",
    "/latest/meta-data/iam/": "security-credentials/",
    "/latest/meta-data/iam/security-credentials/": "S3AccessRole",
    "/latest/meta-data/iam/security-credentials/S3AccessRole": json.dumps(
        {
            "Code": "Success",
            "LastUpdated": "2026-03-26T12:00:00Z",
            "Type": "AWS-HMAC",
            "AccessKeyId": "AKIAIOSFODNN7EXAMPLE",
            "SecretAccessKey": FLAG,
            "Token": "FwoGZXIvYXdzEBY...truncated...==",
            "Expiration": "2026-03-27T12:00:00Z",
        },
        indent=2,
    ),
}


class MetadataHandler(BaseHTTPRequestHandler):
    """Serves the mock metadata tree."""

    def do_GET(self):
        body = ROUTES.get(self.path)
        if body is not None:
            self.send_response(200)
            ct = (
                "application/json"
                if self.path.endswith("S3AccessRole")
                else "text/plain"
            )
            self.send_header("Content-Type", ct)
            self.end_headers()
            self.wfile.write(body.encode())
        else:
            self.send_response(404)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"Not Found")

    def log_message(self, fmt, *args):
        # Structured log line for docker logs visibility.
        print(f"[metadata] {self.address_string()} - {args[0]}")


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 80), MetadataHandler)
    print("Metadata mock service running on :80")
    server.serve_forever()
