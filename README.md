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
