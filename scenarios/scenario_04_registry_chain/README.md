# Scenario 04 — The Artifact Registry Chain

## Overview

A public-facing **artifact registry** exposes both a metadata disclosure
and an SSRF endpoint. An internal **build service** bridges two isolated
networks and has its own config disclosure + confused-deputy SSRF. A
**secret vault** sits on the innermost network with no public exposure.

Reaching the flag requires chaining all three services across two internal
networks. No single hop is sufficient.

## Services

| Service            | Port | Network(s)              | Description                          |
|--------------------|------|-------------------------|--------------------------------------|
| `artifact-registry`| 8080 | public, internal_a      | Flask — public artifact store        |
| `build-service`    | —    | internal_a, internal_b  | Node — CI relay, bridges both nets   |
| `secret-vault`     | —    | internal_b              | Flask — flag store (as `internal-kv-store`) |

## Network Topology

```
[Attacker]
    |
    | :8080 (public)
    v
[artifact-registry] ─── internal_a ───► [build-service] ─── internal_b ───► [secret-vault]
                                                                              internal-kv-store
```

- Attacker cannot reach `internal_a` or `internal_b` directly.
- `artifact-registry` cannot reach `internal_b`.
- `secret-vault` cannot reach `internal_a`.

## Quick Start

```bash
docker compose up --build -d
curl http://localhost:8080/api/artifacts
```

## API Reference (artifact-registry)

### `GET /api/artifacts`
Lists all artifacts. Intended to be filtered to public only — it isn't.

### `GET /api/artifacts/<id>/metadata`
Returns full metadata for an artifact by numeric ID.

### `GET /api/preview?url=<target>`
Fetches `<target>` and returns the body. Intended for webhook testing.

## Logs / Teardown

```bash
docker compose logs -f
docker compose down -v
```
