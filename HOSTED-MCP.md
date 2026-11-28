# Hosted MCP endpoint — status and remaining step (tally item 100)

Consolidation update, 2026-11-28: the canonical REST service is
`la-new-business-filings-api.onrender.com` (9 states, 5,827,957
records, self-serve keys live at POST /v1/keys). The older
`filings-api.onrender.com` service (8 states, no key endpoint) is
legacy. `app/server.py` now points the agent card's `api_base` at the
canonical service and its `mcp_endpoint` at this MCP service
(`https://filings-mcp.onrender.com/mcp`).

## What is in this repo, ready

- `render.yaml` defines the second web service, `filings-mcp`:
  Docker runtime from `Dockerfile.mcp`, started with
  `python3 app/mcp_server.py --transport streamable-http --host 0.0.0.0`,
  free plan, health check on `/health`, `API_KEYS_JSON` and
  `VAULT_KEYS_TOKEN` both `sync: false` (dashboard only, never
  committed) — the same two key-store routes as the REST service.
- `Dockerfile.mcp` builds the MCP image on the repo's store route:
  `fetch_store.py` downloads and verifies the deploy store from this
  repo's release assets during the build, exactly like the REST
  image, plus the pinned MCP SDK from `requirements-mcp.txt`.
- `app/mcp_server.py` hosting changes:
  - the streamable-http listen port defaults to the `PORT`
    environment variable (Render assigns it), falling back to 8792;
  - a plain `GET /health` route (dataset totals) sits alongside the
    MCP endpoint at `/mcp`, so the host health check has a 200 to
    probe (an MCP protocol endpoint alone does not answer one);
  - self-serve keys issued by `POST /v1/keys` authenticate here too,
    resolved against the same issued-keys store as the REST server
    (`ISSUED_KEYS_PATH`, else `data/issued_keys.json`), with quota
    keyed by the key hash — the same fallback the REST `authed()`
    path uses. Key-store resolution otherwise stays the stage-two
    rule: `API_KEYS_JSON`, else the private vault fetch via
    `VAULT_KEYS_TOKEN`, else refuse to start. No demo fallback.
- Tests: `tests/run_tests_mcp_http.py` boots the exact hosted
  configuration (streamable-http, port from `PORT`, header keys)
  against a fixture store and checks `/health`, the tool list, an
  authed tool call, and the no-key error.

## Honest limits of the hosted shape

- A separately hosted MCP service has its own ephemeral filesystem,
  so self-serve keys issued by the REST service do NOT validate
  there (their hashed store lives in the REST service's filesystem).
  Static keys from `API_KEYS_JSON` — or the vault store, when the
  same `VAULT_KEYS_TOKEN` is set on both services — validate on
  both.
- Proposal only (not built): close that gap with a shared durable
  key store by extending the existing vault pattern — the REST
  service already fetches its static store from the private
  second-desk-vault release at startup. The issued-keys store could
  ride the same private repo (REST publishes hashed issued keys
  there with a write-scoped token; MCP re-fetches on an interval).
  That needs a write token and a small sync loop on both services;
  it is a design step for the operator to approve, not part of this
  deploy.
- Free plan: spins down after about 15 minutes idle and cold starts
  on the next request, same as the REST service. The image carries
  the same ~6.7 GB store, so the first build is slow.

## Remaining step (exactly one, operator dashboard step)

No Render API key exists on file for this lane (checked 2026-11-28:
environment, lane config files, and the credential store — the store
holds only a Render dashboard login, no API key), so service
creation cannot be done from the shell. In the Render dashboard:
apply this repo's updated blueprint (New > Blueprint, or the
existing blueprint's sync), which creates `filings-mcp` from
`render.yaml`; on the new service set `API_KEYS_JSON` to the same
real key-store JSON as the REST service OR set `VAULT_KEYS_TOKEN`
to the same value the REST service uses (one of the two is required
or the service refuses to start, by design). Then verify live:
`GET https://filings-mcp.onrender.com/health` answers 200, and one
MCP `search_businesses` call with a valid `X-API-Key` header
returns data.
