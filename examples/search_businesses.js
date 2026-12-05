#!/usr/bin/env node
/**
 * Search Second Desk business filings from JavaScript (fetch, Node 18+).
 *
 * Get a free key first (50 requests a day, all data):
 *
 *   curl -X POST https://second-desk-filings-api.seconddesks.workers.dev/v1/keys \
 *     -H "Content-Type: application/json" \
 *     -d '{"email": "you@example.com"}'
 *
 * Then run:
 *
 *   SECONDDESK_API_KEY=sd_free_... node search_businesses.js
 *
 * Optional flags: --state LA --category trucking-and-transport --limit 5
 */

const BASE_URL = "https://second-desk-filings-api.seconddesks.workers.dev";

function parseArgs(argv) {
  const out = { limit: "5", offset: "0" };
  for (let i = 0; i < argv.length; i += 2) {
    const flag = argv[i];
    if (!flag || !flag.startsWith("--")) break;
    out[flag.slice(2)] = argv[i + 1];
  }
  return out;
}

async function main() {
  const apiKey = process.env.SECONDDESK_API_KEY;
  if (!apiKey) {
    console.error("SECONDDESK_API_KEY is not set.");
    console.error("Get a free key with POST /v1/keys (see the README), then run:");
    console.error("  SECONDDESK_API_KEY=sd_free_... node search_businesses.js");
    process.exit(2);
  }

  const args = parseArgs(process.argv.slice(2));
  const params = new URLSearchParams();
  for (const name of ["state", "category", "need", "q", "city", "limit", "offset"]) {
    if (args[name]) params.set(name, args[name]);
  }

  const response = await fetch(`${BASE_URL}/v1/businesses?${params}`, {
    headers: { "X-API-Key": apiKey },
  });
  const body = await response.json();

  if (!response.ok) {
    console.error(`HTTP ${response.status}: ${body.error}: ${body.detail || ""}`);
    if (body.next_step) console.error(body.next_step);
    process.exit(1);
  }

  const { count, results } = body;
  if (count === 0) {
    // An empty result is a normal 200 answer, and on a paid plan it is
    // never charged. Widen the filters and try again.
    console.log("No filings matched those filters. count is 0, and that is a");
    console.log("normal answer, not an error. Try a wider search.");
    return;
  }

  console.log(`${count} filings match. Showing ${results.length} (limit ${body.limit}, offset ${body.offset}):`);
  for (const record of results) {
    console.log(`- ${record.name} (${record.entity_type}, filed ${record.filing_date})`);
    console.log(`  charter ${record.charter_number} | ${record.city}, ${record.filing_state} | ${record.category_label}`);
    if (record.registered_agent) {
      console.log(`  registered agent: ${record.registered_agent}`);
    }
  }
  const remaining = response.headers.get("X-RateLimit-Remaining");
  if (remaining !== null) {
    console.log(`Requests remaining today: ${remaining}`);
  }
}

main().catch((error) => {
  console.error(`Request failed: ${error.message}`);
  process.exit(1);
});
