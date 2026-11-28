#!/usr/bin/env python3
"""Hosted-MCP smoke battery: boots app/mcp_server.py over
streamable-http (the transport the Render service in render.yaml
runs) against a tiny fixture store and checks:

  * GET /health answers 200 with the dataset totals (the host's
    health-check path)
  * the MCP endpoint at /mcp initializes and lists the four tools
  * a tool call with an X-API-Key header returns fixture data
  * a tool call with no key answers missing_api_key
  * the listen port comes from the PORT environment variable

Requires the MCP SDK in the interpreter running this file:

    pip install -r requirements-mcp.txt
    python3 tests/run_tests_mcp_http.py

Without the SDK the battery prints SKIP and exits 0 (same convention
as tests/run_tests_mcp.py). Exit code 0 = all checks passed.
"""

import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = 8894
BASE = f"http://127.0.0.1:{PORT}"

try:
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
except ImportError:
    print("SKIP  mcp SDK not installed in this interpreter — "
          "run: pip install -r requirements-mcp.txt")
    sys.exit(0)

KEYS = {"keys": [
    {"key": "test-basic", "tier": "basic", "daily_limit": 100000,
     "scope": {"type": "all"}},
]}

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f" — {detail}" if detail and not cond else ""))


def build_fixture():
    fx = Path(tempfile.mkdtemp(prefix="mcphttpfx_"))
    rec = {"id": "LA100", "charter_number": "LA100",
           "name": "Acme Trucking LLC", "name_raw": "ACME TRUCKING LLC",
           "entity_type": "LLC", "origin": "domestic",
           "filing_date": "2026-11-20",
           "address": "1 MAIN ST VILLE PLATTE, LA 70586",
           "city": "Ville Platte", "state": "LA", "zip": "70586",
           "parish": "Evangeline", "registered_agent": "A",
           "agents": ["A"], "source_file": "x", "source_url": "x"}
    (fx / "seed.json").write_text(json.dumps(
        {"dataset": "fixture", "generated_at": "2026-11-26",
         "record_count": 1, "sources": [], "records": [rec]}))
    out = fx / "filings.db"
    r = subprocess.run([sys.executable, str(ROOT / "build_db.py"),
                        "--data", str(fx / "seed.json"), "--out", str(out)],
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr)
        raise SystemExit("build_db.py failed")
    return out


def _client_factory(headers=None, timeout=None, auth=None):
    # trust_env=False: this sandbox exports proxy variables whose
    # patterns httpx cannot parse; the test server is loopback, so
    # environment proxies must not apply to it anyway.
    import httpx
    return httpx.AsyncClient(headers=headers, timeout=timeout,
                             auth=auth, trust_env=False,
                             follow_redirects=True)


async def call_with_key(key):
    headers = {"X-API-Key": key} if key else {}
    async with streamablehttp_client(
            f"{BASE}/mcp", headers=headers,
            httpx_client_factory=_client_factory) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            result = await session.call_tool(
                "search_businesses", {"state": "LA"})
            return ([t.name for t in tools.tools],
                    json.loads(result.content[0].text))


async def main():
    db = build_fixture()
    env = dict(os.environ, FILINGS_DB=str(db),
               API_KEYS_JSON=json.dumps(KEYS), PORT=str(PORT))
    env.pop("FILINGS_API_KEY", None)
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "app" / "mcp_server.py"),
         "--transport", "streamable-http", "--host", "127.0.0.1"],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True)
    try:
        health = None
        deadline = time.time() + 120
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(BASE + "/health",
                                            timeout=5) as resp:
                    health = (resp.status, json.loads(resp.read()))
                break
            except Exception:
                if proc.poll() is not None:
                    break
                time.sleep(1)
        check("mcp-http: GET /health 200 with fixture totals "
              "(port taken from PORT env)",
              health is not None and health[0] == 200
              and health[1].get("records") == 1
              and health[1].get("states") == ["LA"],
              str(health)[:200])
        names, body = await call_with_key("test-basic")
        check("mcp-http: tool list is the four filings tools",
              set(names) == {"search_businesses", "get_business",
                             "list_regions", "list_categories"},
              str(names))
        check("mcp-http: header key tool call returns fixture data",
              body.get("count") == 1
              and body["results"][0]["name"] == "Acme Trucking LLC",
              str(body)[:200])
        _names, body = await call_with_key(None)
        check("mcp-http: no key -> missing_api_key error",
              body.get("error") == "missing_api_key", str(body)[:200])
    finally:
        proc.terminate()
        try:
            out, _ = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, _ = proc.communicate()
        if any(not ok for _n, ok in RESULTS):
            print("\n".join(out.splitlines()[-25:]))
    failed = [n for n, ok in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} "
          f"mcp-http checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
