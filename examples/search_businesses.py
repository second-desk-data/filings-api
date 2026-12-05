#!/usr/bin/env python3
"""Search Second Desk business filings from Python (standard library only).

Get a free key first (50 requests a day, all data):

    curl -X POST https://second-desk-filings-api.seconddesks.workers.dev/v1/keys \
      -H "Content-Type: application/json" \
      -d '{"email": "you@example.com"}'

Then run:

    SECONDDESK_API_KEY=sd_free_... python3 search_businesses.py

Optional arguments: --state LA --category trucking-and-transport --limit 5
Run with --help for the full list of filters.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://second-desk-filings-api.seconddesks.workers.dev"


def main():
    parser = argparse.ArgumentParser(description="Search Second Desk business filings.")
    parser.add_argument("--state", help="Filing state, e.g. LA")
    parser.add_argument("--category", help="Industry slug, e.g. trucking-and-transport")
    parser.add_argument("--need", help="Likely need slug, e.g. needs-website")
    parser.add_argument("--q", help="Substring match on business name")
    parser.add_argument("--city", help="Mailing city, exact match")
    parser.add_argument("--limit", type=int, default=5, help="Page size, 1 to 100 (default 5)")
    parser.add_argument("--offset", type=int, default=0, help="Pagination offset (default 0)")
    args = parser.parse_args()

    api_key = os.environ.get("SECONDDESK_API_KEY")
    if not api_key:
        print("SECONDDESK_API_KEY is not set.", file=sys.stderr)
        print("Get a free key with POST /v1/keys (see the README), then run:", file=sys.stderr)
        print("  SECONDDESK_API_KEY=sd_free_... python3 search_businesses.py", file=sys.stderr)
        return 2

    params = {"limit": args.limit, "offset": args.offset}
    for name in ("state", "category", "need", "q", "city"):
        value = getattr(args, name)
        if value:
            params[name] = value

    url = BASE_URL + "/v1/businesses?" + urllib.parse.urlencode(params)
    # A named User-Agent matters: Cloudflare refuses the default
    # Python-urllib signature outright, before the API ever sees the call.
    request = urllib.request.Request(
        url,
        headers={"X-API-Key": api_key, "User-Agent": "SecondDeskExample/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            remaining = response.headers.get("X-RateLimit-Remaining")
            body = json.load(response)
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
            print(f"HTTP {error.code}: {body.get('error')}: {body.get('detail')}", file=sys.stderr)
            if body.get("next_step"):
                print(body["next_step"], file=sys.stderr)
        except json.JSONDecodeError:
            print(f"HTTP {error.code}: {raw.strip()}", file=sys.stderr)
        return 1
    except urllib.error.URLError as error:
        print(f"Request failed: {error.reason}", file=sys.stderr)
        return 1

    count = body["count"]
    results = body["results"]
    if count == 0:
        # An empty result is a normal 200 answer, and on a paid plan it is
        # never charged. Widen the filters and try again.
        print("No filings matched those filters. count is 0, and that is a")
        print("normal answer, not an error. Try a wider search.")
        return 0

    print(f"{count} filings match. Showing {len(results)} (limit {body['limit']}, offset {body['offset']}):")
    for record in results:
        print(f"- {record.get('name')} ({record.get('entity_type')}, filed {record.get('filing_date')})")
        print(f"  charter {record.get('charter_number')} | {record.get('city')}, {record.get('filing_state')} | {record.get('category_label')}")
        if record.get("registered_agent"):
            print(f"  registered agent: {record['registered_agent']}")
    if remaining is not None:
        print(f"Requests remaining today: {remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
