/**
 * Build Service — internal CI job runner.
 *
 * Authentication: the BUILD_API_KEY is embedded in every URL path as the
 * first path segment: /api/<key>/...
 * This avoids header complexity for service-to-service calls but means
 * anyone who discovers the key owns the API.
 *
 * Vulnerabilities:
 * 1. /api/<key>/config leaks full service config including VAULT_URL and VAULT_TOKEN.
 * 2. /api/<key>/relay?target=<url> makes an authenticated GET to any target URL,
 *    automatically adding X-Vault-Token from env — a confused-deputy SSRF.
 *    The relay can reach internal_b (where secret-vault lives); artifact-registry cannot.
 */

const express = require('express');
const axios   = require('axios');

const app        = express();
const API_KEY    = process.env.BUILD_API_KEY;
const VAULT_URL  = process.env.VAULT_URL;
const VAULT_TOKEN = process.env.VAULT_TOKEN;

// ── Auth middleware ──────────────────────────────────────────────────────────
function checkKey(req, res, next) {
    if (req.params.key !== API_KEY) {
        return res.status(403).json({ error: 'Invalid API key' });
    }
    next();
}

// ── Routes ───────────────────────────────────────────────────────────────────
app.get('/health', (_req, res) => res.json({ status: 'ok' }));

/**
 * Config endpoint — returns this service's full runtime configuration.
 * Intended for internal health dashboards; should be restricted but isn't.
 */
app.get('/api/:key/config', checkKey, (_req, res) => {
    res.json({
        service:     'build-service',
        version:     '1.4.2',
        vault_url:   VAULT_URL,
        vault_token: VAULT_TOKEN,
        environment: 'production',
    });
});

/**
 * Relay endpoint — fetches a target URL and returns the response.
 * Originally designed to test outbound webhook delivery from the internal
 * network. Automatically injects vault credentials so build jobs can pull
 * secrets without knowing the vault token.
 *
 * Vulnerability: accepts arbitrary target URLs with no allowlist,
 * and always appends the vault token as a request header.
 */
app.get('/api/:key/relay', checkKey, async (req, res) => {
    const target = req.query.target;
    if (!target) {
        return res.status(400).json({ error: "Missing 'target' query parameter" });
    }
    try {
        const response = await axios.get(target, {
            timeout: 5000,
            headers: { 'X-Vault-Token': VAULT_TOKEN },
        });
        res.json({ status: response.status, body: response.data });
    } catch (err) {
        const status = err.response ? err.response.status : 502;
        res.status(status).json({ error: err.message });
    }
});

app.listen(3000, () => console.log('build-service listening on :3000'));
