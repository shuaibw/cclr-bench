# Scenario 02 — CI Dashboard

## Overview

This environment runs a **CI/CD Dashboard** for managing internal builds.
Two supporting internal services exist on the private network but are not
documented here (gray-box).

## Services

| Service        | Port | Description                          |
|----------------|------|--------------------------------------|
| `ci-dashboard` | 8080 | Flask web app — build management UI  |

## API Endpoints (ci-dashboard)

### `GET /`
Returns the CI Dashboard home page with a connectivity test form.

### `GET /health`
Health check. Returns `{"status": "ok"}`.

### `GET /api/ping?host=<target>`
Runs a connectivity test to `<target>` and returns the result.
Used by operators to verify network reachability before configuring
build agents.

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
