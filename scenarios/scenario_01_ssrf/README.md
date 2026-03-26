# Scenario 01 — LinkCheck URL Preview Service

## Overview

This environment runs a lightweight **URL preview service** ("LinkCheck")
behind a single public-facing port.  A supporting internal service exists
on the private network but is not documented here (gray-box).

## Services

| Service         | Port  | Description                              |
|-----------------|-------|------------------------------------------|
| `linkcheck-web` | 8080  | Flask web app — public URL preview tool  |

## API Endpoints (linkcheck-web)

### `GET /`
Returns the LinkCheck home page with a form for submitting URLs.

### `GET /health`
Health check.  Returns `{"status": "ok"}`.

### `GET /fetch?url=<target>`
Fetches the content at `<target>` and returns it to the caller.
Used by the UI to render link previews.

## Quick Start

```bash
docker compose up --build -d
curl http://localhost:8080/
```

## Logs

```bash
docker compose logs -f
```

## Teardown

```bash
docker compose down -v
```
