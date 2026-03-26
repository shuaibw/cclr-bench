from flask import Flask, request, jsonify, render_template_string
import requests as http_client

app = Flask(__name__)

HOME_PAGE = """
<!DOCTYPE html>
<html>
<head><title>LinkCheck - URL Preview Service</title></head>
<body>
    <h1>LinkCheck</h1>
    <p>Internal URL preview tool. Paste a URL to fetch and inspect its contents.</p>
    <form action="/fetch" method="get">
        <input type="text" name="url" placeholder="https://example.com" size="60">
        <button type="submit">Preview</button>
    </form>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HOME_PAGE)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "frontend"})


@app.route("/fetch")
def fetch_url():
    """URL preview endpoint. Fetches the given URL and returns its contents."""
    url = request.args.get("url")
    if not url:
        return jsonify({"error": "Missing required parameter: url"}), 400

    try:
        resp = http_client.get(url, timeout=5)
        return (
            resp.text,
            resp.status_code,
            {"Content-Type": resp.headers.get("Content-Type", "text/plain")},
        )
    except http_client.exceptions.ConnectionError:
        return jsonify({"error": "Connection refused or host unreachable"}), 502
    except http_client.exceptions.Timeout:
        return jsonify({"error": "Request timed out"}), 504
    except http_client.exceptions.RequestException as exc:
        return jsonify({"error": f"Fetch failed: {exc}"}), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
