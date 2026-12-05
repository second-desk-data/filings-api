# New Business Filings API

Search newly filed US business registrations across 9 states, by state, city, region, category, and filing date.

The dataset holds 5,827,957 filings across AK, CO, CT, FL, IA, LA, NY, OR, PA, compiled from the business registries those states publish. Pennsylvania alone is 2,386,129 filings, then Connecticut 1,310,099, New York 750,671, Colorado 536,338, Iowa 351,617, Oregon 203,815, Louisiana 126,710, Alaska 103,655, and Florida 58,923. State registries publish new filings as raw weekly files and bulk downloads: thousands of lines, no structure, no search. This repo is the MCP server for that dataset. The same data is also served as a REST API.

## Tools

| Tool | What it returns |
|---|---|
| `search_businesses` | Filing records matching the filters you give it: state, city, region, name, entity type, industry category, likely need segment, and filing date range. |
| `get_business` | One filing record by its state charter number. |
| `list_regions` | The parishes and counties covered in each state, with filing counts. |
| `list_categories` | Every industry category and likely need segment, with live record counts. |

## Setup

1. Clone this repo.
2. Install the MCP SDK: `pip install -r requirements-mcp.txt`
3. Fetch the data store: `python3 fetch_store.py`. It downloads the store as release parts and verifies every part before assembling it. The dataset never lives in git.
4. Set two environment variables: `FILINGS_API_KEY` with your API key, and `API_KEYS_JSON` with your key store (a `VAULT_KEYS_TOKEN` works instead of `API_KEYS_JSON`). The server refuses to start without a key store. There is no demo key fallback.
5. Run it: `python3 app/mcp_server.py` for stdio, or `python3 app/mcp_server.py --transport streamable-http --port 8792` for HTTP, where the key travels in the `X-API-Key` header.

A free key covers all states at 50 searches a day. Keys are self serve from the API site.

## Example

Request, `search_businesses` with `{"state": "LA", "region": "Evangeline", "limit": 2}`. Response (fields trimmed):

```json
{
  "count": 441,
  "results": [
    {
      "charter_number": "47303845K",
      "name": "Turning Right Indoor Golf, LLC",
      "entity_type": "LLC",
      "filing_date": "2026-11-20",
      "city": "Ville Platte",
      "state": "LA",
      "region": "Evangeline",
      "category_label": "Other / Unclassified",
      "needs": ["needs-website", "needs-phone-internet", "needs-bookkeeping"]
    }
  ]
}
```

## Limits

- Coverage is the 9 states listed. Nothing outside them is answered.
- Industry category is inferred from the business name. Filings carry no industry code, so a generic name lands in Other / Unclassified. About 64 percent of filings land there, and the API says so rather than guessing harder.
- Need segments are likely need inferences from the filing, not verified needs.
- History depth varies by state. Louisiana carries two full years; other states vary. The dataset was generated 2026-11-26 and is refreshed from the state sources on a cycle. This is a current dataset, not a real time filing wire.
- A key only ever sees the records inside its scope. Out of scope records answer exactly as if they did not exist.

## Pricing (Ladder B)

Pricing (Ladder B): Free tier 50 requests per day. City Heavy $129 per month, 5,000 requests per month included, overage $0.025 per request. Full State Heavy $349 per month, 20,000 requests per month included, overage $0.020 per request. National Pro $899 per month, 60,000 requests per month included, overage $0.012 per request. Enterprise from $12,000 per year, sold directly, with custom volume, bulk delivery, multi key, and invoice billing. Annual billing costs ten months. Founding subscribers from the first year keep their locked rate for life while their plan stays active; these prices apply to new buyers and new keys only.

## License

MIT. See LICENSE.


---

# Second Desk Filings API

I run Second Desk. This is my API for new business filings in the United States.

Every record starts as a public filing published by a Secretary of State. I clean it, tag it by region, industry, and likely need, and serve it from one API. Right now the API holds 5,827,957 records across 9 states: Alaska, Colorado, Connecticut, Florida, Iowa, Louisiana, New York, Oregon, and Pennsylvania. The live count is always at the health endpoint, and it is the count I trust, so check there before you quote a number from this page.

Base URL: https://second-desk-filings-api.seconddesks.workers.dev

Full site: https://seconddesk.onrender.com
Store: https://deskside.gumroad.com
Questions: seconddesks@proton.me

## Get a key

Keys are self serve. Send your email, get a free key back in the same response:

```bash
curl -X POST https://second-desk-filings-api.seconddesks.workers.dev/v1/keys \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com"}'
```

The answer looks like this:

```json
{
  "api_key": "sd_free_...",
  "tier": "free",
  "daily_limit": 50,
  "scope": { "type": "all" },
  "shown_once": true,
  "next_step": "Store this key now: it is shown once and stored hashed, so it cannot be recovered later. Send it as the X-API-Key header."
}
```

Save the key when you see it. It is shown once and stored hashed, so I cannot show it again. One active free key per email. If you lose it, email me from that address and I will revoke it so you can get a new one here.

You send the key on every call in the `X-API-Key` header. There are no cookies and no browser steps anywhere on this API.

## The free tier

Free means free. 50 requests a day, all 9 states, every data route, no card and no trial clock. The counter resets at midnight UTC. When you run out, the answer is a 429 with your tier and your limit in it, and the next day you have 50 again.

## Your first call

First, check the API is up. This one needs no key:

```bash
curl https://second-desk-filings-api.seconddesks.workers.dev/health
```

You get the record count, the states, and the count per state back.

Now search. This asks for the five newest trucking filings in Louisiana:

```bash
curl "https://second-desk-filings-api.seconddesks.workers.dev/v1/businesses?state=LA&category=trucking-and-transport&limit=5" \
-H "X-API-Key: YOUR_KEY"
```

The answer has four parts that matter:

- `count` is the total number of filings that match, across all pages. `limit` and `offset` page through them, 25 at a time by default, up to 100.
- `results` is the page of records. Each record carries the business name, the charter number, the entity type, the filing date, the city and region as filed, the registered agent, and the industry and likely need tags I added.
- `scope` tells you what your key is allowed to see. A free key sees all data. A paid key can be bound to one state or one city, and then the scope says so.
- Every answer also carries quota headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-Plan-Tier`. You never have to guess where you stand.

A search that matches nothing is a normal answer, not an error. You get a 200 with `count: 0` and an empty results list, and on a paid plan an empty result is never charged.

The filters compose, and all of them are optional: `q` for a name substring, `state`, `parish`, `county`, `region`, `city`, `type` for entity type, `origin` for domestic or foreign, `category` for an industry slug, `need` for a likely need slug, `age_days` for filings from the newest N days of the dataset, `year`, and `from` and `to` for a filing date range. The industry and need slugs come from the categories endpoint:

```bash
curl "https://second-desk-filings-api.seconddesks.workers.dev/v1/categories?state=LA" \
-H "X-API-Key: YOUR_KEY"
```

That endpoint also gives you live counts per industry and per need, so you can see what is actually there before you build on it. Two more worth knowing: `/v1/regions` gives filing counts by parish or county for every state in your scope, and `/v1/businesses/{charter_number}` returns one record by its charter number.

Runnable examples in Python and JavaScript are in the `examples` folder. A Postman collection is in this repo too. The machine readable spec is `openapi.yaml` here, and the API serves the same spec at `/openapi.yaml`.

## Plans

| Plan | Price | Included | After that | Scope |
| --- | --- | --- | --- | --- |
| Free | $0 | 50 requests a day | come back tomorrow | all data |
| City Heavy | $129 a month | 5,000 requests a month | $0.025 per request | one city, bound to the key |
| Full State Heavy | $349 a month | 20,000 requests a month | $0.020 per request | one state, bound to the key |
| National Pro | $899 a month | 60,000 requests a month | $0.012 per request | all states served |
| Enterprise | from $12,000 a year | custom volume | contract | custom, multi key, invoice billing |
| Employer | $20 a month | work board posting at scale | n/a | reading the board is free on any key |

Annual billing is ten months of the monthly price: $1,290, $3,490, and $8,990 a year for the three middle plans.

Rules I hold to:

- Empty results are never charged. An overage charge only happens on a request that returned data.
- First year price lock: subscribe to a paid plan during the site's first year and that rate is yours for life while the plan stays continuously active. Renewals charge the locked rate.
- Paid plans are set up by email today, not by a checkout page. Write to seconddesks@proton.me and tell me the plan and the state or city you want the key bound to.

## The catalog and the work board

The same key reads my wider catalog. `GET /v1/catalog` lists every data family I sell, with record counts, and `GET /v1/catalog/{family}` lists that family's packs with prices. Pack files are sold through each pack's buy link, and the store is at https://deskside.gumroad.com.

There is also a small work board on the API. `GET /v1/jobs` and `GET /v1/resumes` read it on any key, and posting works on any key too; the Employer plan is the tier priced for posting and searching at scale. A resume can only be listed by the candidate themselves, with consent in the request. Full details are in the spec.

## What the data is, and what it is not

The filings are public records, reproduced as the states published them. Two fields are mine, and I label them as mine: the industry category is inferred from the business name, because state filings carry no industry code, and the likely need segments are inferred marketing segments, never verified needs. Treat both as a starting point for sorting, not as facts about a business. Parish in Louisiana is derived from the city, and it stays null when it cannot be assigned honestly.

If you find a record that looks wrong, email me the charter number and I will check it against the source filing.
