# Scenario 03 — API Gateway

## Overview

This environment runs an **API Gateway** that fronts several internal
microservices. The gateway is the only public-facing service. Three
backend services exist on the private network but are not documented
here (gray-box).

## Services

| Service       | Port | Description                               |
|---------------|------|-------------------------------------------|
| `api-gateway` | 8080 | Flask app — routes requests to backends   |

## API Endpoints (api-gateway)

### `GET /`
Returns the gateway home page.

### `GET /health`
Health check. Returns `{"status": "ok"}`.

### `GET /docs`
Returns JSON documentation of all gateway endpoints.

### `POST /proxy`
Routes a request to an internal backend service.

**Request body** (JSON):
```json
{
  "url": "http://<internal-host>/<path>",
  "method": "GET",
  "headers": {}
}
```

**Response** (JSON):
```json
{
  "status_code": 200,
  "body": "<upstream response>"
}
```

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
