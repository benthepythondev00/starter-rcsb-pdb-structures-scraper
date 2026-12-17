# RCSB PDB Structures Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, the public RCSB Data API, the RCSB PDB usage policies page and live Actor runs.

## Product facts

- Actor: `benthepythondev/rcsb-pdb-structures-scraper` (id `J9gfElQY5omOS6pVW`), page https://apify.com/benthepythondev/rcsb-pdb-structures-scraper
- Live title: "RCSB PDB Structures Scraper - Protein Data"
- Actor stats from the live API on 2026-12-17: 129 total runs including this job's sample run, 2 total users, 1 user in the last 7, 30 and 90 days, 29 of 29 public runs succeeded in the last 30 days, 0 ratings, 0 written reviews, 0 bookmarks
- Created 2026-07-15T10:57:35.569Z, last modified 2026-11-16T14:02:10.678Z; `totalBuilds` is 2 and the tagged `latest` build is `1.0.2` (`a5Xxs1BcNrxSaJRkP`), finished 2026-07-15T11:06:14.710Z, SUCCEEDED
- Default run options on the Actor: build `latest`, timeout 300 seconds, memory 512 MB (the starter pins `memory=512` so the start event is charged once)
- Input schema: `pdbIds` (array of 1 to 100 strings, default and prefill `["4HHB", "1CRN", "6LU7"]`) and `maxResults` (integer 1 to 1000, default and prefill 3). `required` is empty.
- Output: one row per processed entry with `pdb_id`, `title`, `classification`, `experimental_method`, `resolution_combined`, `polymer_entity_count`, `deposited_at`, `released_at`, `authors`, `entry_url`, `source` and `scraped_at`
- Live sample run used for example rows: run `FmN2trF2f0BhAFfsJ`, dataset `asdVJYnMigbhYtUbf`, started 2026-12-17T01:40:29.303Z, finished 2026-12-17T01:40:32.773Z, build `1.0.2` (`a5Xxs1BcNrxSaJRkP`), SUCCEEDED, 3 rows for `{"pdbIds":["4HHB","1CRN","6LU7"],"maxResults":3}`

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.002 | $0.0018 | $0.0017 | $0.0016 | $0.0015 | $0.0014 |

The Free plan price is $2.00 per 1,000 results. The Store page JSON-LD offers "from $1.60 / 1,000 results", which is the Gold plan rate; the Diamond plan rate is $1.40 per 1,000 results. The start event is charged once per GB of memory, minimum one event. The pricing started on 2026-07-15 and plan tiers were added on 2026-07-18.

## Source behavior verified from rcsb-pdb-structures-scraper/apify-actor/src/main.py

- Reads `maxResults` and clamps it to 1 to 1000 (default 3). Reads `pdbIds` with default `["4HHB", "1CRN", "6LU7"]`, then loops over `pdbIds[:maxResults]`.
- Uppercases each ID and sends `GET https://data.rcsb.org/rest/v1/core/entry/{quote(pdb_id)}` with a 90 second timeout, redirects enabled and a descriptive `User-Agent` (`benthepythondev Apify Actor/1.0 (+https://apify.com/benthepythondev)`).
- Retries transient timeouts and 408, 425, 429, 500, 502, 503 and 504 responses up to 4 attempts with linear backoff (2, 4 and 6 seconds). A missing response after retries logs a warning and skips that ID.
- Maps response fields: `struct.title` to `title`, `struct.pdbx_descriptor` to `classification`, `names(exptl)` to `experimental_method`, `rcsb_entry_info.resolution_combined` to `resolution_combined`, `rcsb_entry_info.polymer_entity_count` to `polymer_entity_count`, `rcsb_accession_info.deposit_date` to `deposited_at`, `rcsb_accession_info.initial_release_date` to `released_at`, `audit_author[].name` to `authors`, and `https://www.rcsb.org/structure/{pdb_id}` to `entry_url`.
- Adds `source` (`RCSB PDB`) and `scraped_at` (UTC ISO timestamp). If no rows are collected, raises `RuntimeError` and fails the run; there is no `no_results` sentinel row.
- Uses no proxy, no upstream key, no RCSB account and no pagination or deduplication.

## Observed field quirks on build 1.0.2

- All three live sample rows carried `resolution_combined` as a list (`[1.74]`, `[1.5]`, `[2.16]`), so the dataset schema's `number` display format does not change the stored value.
- All three sample rows carried `classification: null` and `experimental_method: []` because the live RCSB entry response stores `struct.title` without `struct.pdbx_descriptor` and its `exptl` list items use the key `method`, which the Actor's `names()` helper does not read (it checks `name`, `title` and `value`).
- `title`, `resolution_combined`, `polymer_entity_count`, `deposited_at`, `released_at`, `authors`, `entry_url`, `source` and `scraped_at` were populated on all three rows. The starter preserves the empty fields as delivered and does not infer values.

## Live upstream probes (2026-12-17)

- `https://data.rcsb.org/rest/v1/core/entry/4HHB` answered HTTP 200 with 26,055 bytes of JSON. `struct.title` was "THE CRYSTAL STRUCTURE OF HUMAN DEOXYHAEMOGLOBIN AT 1.74 ANGSTROMS RESOLUTION", `rcsb_entry_info.resolution_combined` was `[1.74]`, `polymer_entity_count` was 2, `exptl` was `[{"method":"X-RAY DIFFRACTION"}]`, and `audit_author` included `Fermi, G.` and `Perutz, M.F.`.
- `https://data.rcsb.org/rest/v1/core/entry/1CRN` and `https://data.rcsb.org/rest/v1/core/entry/6LU7` both answered HTTP 200.
- `https://www.rcsb.org/structure/4HHB` answered HTTP 200 with the page title "RCSB PDB - 4HHB: THE CRYSTAL STRUCTURE OF HUMAN DEOXYHAEMOGLOBIN AT 1.74 ANGSTROMS RESOLUTION".
- `https://www.rcsb.org/`, `https://data.rcsb.org/` and `https://www.rcsb.org/pages/policies` answered HTTP 200. `https://www.rcsb.org/docs/general-help/website-terms-of-use` and `https://rcsb.org/docs/general-help/website-terms-of-use` answered HTTP 404, so the policies URL above is the one cited in the README and SKILL.
- Live sample rows: 4HHB (resolution 1.74, 2 polymer entities, 2 authors, released 1984-07-17), 1CRN (resolution 1.5, 1 polymer entity, 2 authors, released 1981-07-28) and 6LU7 (resolution 2.16, 2 polymer entities, 5 authors, released 2020-02-05).

## Adjacent and competing Store listings (Apify Store API and pages, 2026-12-17)

The Store search for `pdb` returned 25 listings and the search for `rcsb` returned 12 listings. Direct RCSB/PDB listings are small: each had 0 to 2 monthly users. Our Actor had 1 monthly user and 2 total users while 29 of 29 public runs succeeded in the last 30 days, so discovery and first-run clarity are the main gaps.

| Actor | Price | Users (total / 30d) | Rating | Notes |
| --- | --- | --- | --- | --- |
| https://apify.com/smilemask/rcsb-pdb-protein-structure-lookup | $0.00005 start plus $0.0015 per result on Free; Store page from $1.50 / 1,000 results | 2 / 1 | No ratings | Bulk PDB ID lookup with title, method, resolution, molecular weight, entity counts, dates, keywords, primary citation DOI and PubMed ID; 47 runs |
| https://apify.com/researchdata/pdb-structure-lookup | $0.00005 start plus $0.002 per result on Free, Gold $0.0014 per result; Store page from $1.40 / 1,000 structure returned | 2 / 1 | No ratings | PDB ID or keyword lookup with method, resolution, ligands, release date, primary citation and DOI; handles paging and rate limits; 24 runs |
| https://apify.com/parseforge/rcsb-pdb-scraper | $0.0385 per result on Free, Gold $0.02887 per result; Store page from $28.87 / 1,000 results | 2 / 0 | 5.0 from 1 rating, no written review text | Keyword search or ID list with experimental-method filters and pagination; 210 runs |
| https://apify.com/velvety_bedbug/rcsb-protein-scraper | $0.005 start plus $0.005 per result on Free; Store page from $5.00 / 1,000 result items | 2 / 1 | No ratings | Description says no login or cookies, MCP-ready, $5 per 1,000 records; no readme summary in the API; 222 runs |
| https://apify.com/real-estate-api/rcsb-pdb-entries-scraper-202611161808 | $0.00599 per result on Free, Gold $0.00299 per result; Store page from $2.99 / 1,000 results | 2 / 1 | No ratings | Entry metadata subset: entry IDs, titles, methods, resolution, dates, authors; 9 runs |
| https://apify.com/zerobreak/rcsb-pdb-chem-comps-scraper | $0.00599 per result on Free, Gold $0.00299 per result; Store page from $2.99 / 1,000 results | 2 / 1 | No ratings | Chemical component subset from RCSB PDB; 3 runs |
| https://apify.com/benthepythondev/rcsb-pdb-structures-scraper (this Actor) | $0.00005 start plus $0.002 per result on Free, Gold $0.00004 start plus $0.0016 per result; Store page from $1.60 / 1,000 results | 2 / 1 | No ratings | Entry metadata with client-side cost cap starter; 129 runs including this job's sample run |

At $2.00 per 1,000 results on Free, our Actor is cheaper than parseforge ($38.50 per 1,000), velvety_bedbug ($5.00 per 1,000) and the $5.99 per 1,000 entry listings, the same Free price as researchdata/pdb-structure-lookup, and above smilemask ($1.50 per 1,000). The Store page's "from" price of $1.60 per 1,000 is the Gold tier. The starter's difference is a runnable Python and Node.js CLI with a `--dry-run` preview, a computed worst-case charge cap, derived download links and resolution/age/run totals, plus preservation of every Actor field.

## Voice of the customer and market context

- No written reviews exist on our Actor or on the six compared RCSB/PDB listings at check time. parseforge/rcsb-pdb-scraper has a 5.0 rating from one rating and no written review text according to the Apify actor-text-reviews API. No RCSB-specific customer quote is claimed here.
- Adjacent Apify data Actor reviews verified through the public Apify actor-text-reviews response on 2026-12-17:
  - "Great tool, lot's of data, responsible dev" by robust_locust, 5 stars, 2026-09-12, on the Yahoo Finance Scraper reviews page https://apify.com/memo23/yahoo-finance-scraper/reviews
  - "API integration was silky smooth." by brawny_trend, 5 stars, 2026-08-15, on the CoinMarketCap Scraper reviews page https://apify.com/shahidirfan/coinmarketcap-scraper/reviews
- Apify buyer preferences recorded in the engine playbook: buyers value clean data, per-run spending caps and easy API or n8n use, and dislike costs that climb at scale and runs without a cost estimate (https://www.trustpilot.com/review/apify.com?page=3). Exact category revenue and conversion rates are not public, so this research makes no revenue claim.

## Data rights and attribution

- The Actor calls the official public RCSB PDB Data API at `https://data.rcsb.org/rest/v1/core/entry/{pdb_id}` without a key. It does not scrape RCSB HTML pages, bypass authentication or copy competitor implementations.
- The RCSB PDB [usage policies page](https://www.rcsb.org/pages/policies) states: "The wwPDB policy states that data files contained in the PDB archive are available under the CC0 1.0 Universal (CC0 1.0) Public Domain Dedication. Data provided by RCSB PDB programmatic APIs are available under the same license unless they originate from an integrated external resource, in which case the licensing restrictions applied by the data provider must be followed." The page also encourages attribution to the original authors of PDB structure data where possible.
- Every row preserves `source`, `scraped_at`, `entry_url` and author names. The starter links only to Apify pages, Apify API documentation, RCSB documentation and RCSB pages. It copies no competitor code, branding, listing text or review content into the package.
- The Actor package metadata paths in `.actor/actor.json` were changed from `./Dockerfile` and `./README.md` to `../Dockerfile` and `../README.md` so apify-cli accepts the package layout. The Actor source and Store listing text were not changed.

## Why a starter for this Actor

- No public starter repository existed for this Actor: `gh api repos/benthepythondev00/starter-rcsb-pdb-structures-scraper` returned 404 on 2026-12-17, and no `rcsb-pdb-structures-scraper` starter directory existed under `_marketing/ecosystem/`.
- The Actor had 1 monthly user and 2 total users while 29 of 29 public runs succeeded in the last 30 days. Direct RCSB/PDB listings also had 0 to 1 monthly users, so the gap is discovery and a clear first run rather than reliability.
- The default input uses 3 PDB IDs from a heavily reused teaching set (4HHB, 1CRN, 6LU7). The starter makes ID and `maxResults` behavior explicit, shows a dry-run cost cap, exposes canonical data and file links and removes duplicate IDs before spending on them.
- The Actor returns 12 entry fields and currently leaves `classification` and `experimental_method` empty. The starter adds `resolution_angstrom`, `high_resolution`, download URLs, deposition/release years, `released_days_ago`, `author_count` and run-level resolution and entity totals so joins, filtering and spreadsheet exports need less glue code.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `pdb_id_valid` | True when `pdb_id` is 4 alphanumeric characters after uppercasing; false otherwise |
| `rcsb_data_api_url` | `https://data.rcsb.org/rest/v1/core/entry/{pdb_id}` or null when empty |
| `cif_download_url` | `https://files.rcsb.org/download/{pdb_id}.cif` or null when empty |
| `pdb_download_url` | `https://files.rcsb.org/download/{pdb_id}.pdb` or null when empty |
| `resolution_angstrom` | First numeric value from `resolution_combined`, or null when missing or invalid |
| `high_resolution` | True when `resolution_angstrom` is 2.0 or less, false when higher, null when missing |
| `deposition_year` | UTC year parsed from `deposited_at`, or null |
| `release_year` | UTC year parsed from `released_at`, or null |
| `released_days_ago` | Whole days from `released_at` to `scraped_at`, clamped to 0, or null when either timestamp is unusable |
| `author_count` | Number of non-empty author strings, or null when `authors` is not a list |
| `records_returned` | Number of structure rows in the run |
| `unique_pdb_ids` | Distinct non-empty `pdb_id` values in the run |
| `high_resolution_count` | Rows with `resolution_angstrom` at or below 2.0 |
| `missing_resolution_count` | Rows without a numeric resolution |
| `best_resolution_angstrom` | Smallest numeric resolution in the run, rounded to 2 decimals, or null |
| `average_resolution_angstrom` | Mean numeric resolution in the run, rounded to 2 decimals, or null |
| `total_polymer_entities` | Sum of numeric `polymer_entity_count` values |
| `total_authors` | Sum of `author_count` values |
| `earliest_release_year` | Smallest `release_year` in the run, or null |
| `latest_release_year` | Largest `release_year` in the run, or null |

The CLIs also clean, uppercase and deduplicate `--pdb-ids`, cap the list at 100, clamp `--max-results` to 1 to 1000, compute the Free-plan worst-case `maxTotalChargeUsd` from `min(len(pdbIds), maxResults)` and memory, validate memory between 512 and 1024 MB, support JSON and CSV output and print the exact request with `--dry-run` without reading `APIFY_TOKEN`.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/rcsb_pdb_cli.py --pdb-ids 4HHB,1CRN,6LU7 --max-results 3 --dry-run
node node/rcsb_pdb_cli.mjs --pdb-ids 4HHB,1CRN,6LU7 --max-results 20 --dry-run
```

## Sources

- https://apify.com/benthepythondev/rcsb-pdb-structures-scraper
- https://api.apify.com/v2/acts/J9gfElQY5omOS6pVW
- https://apify.com/benthepythondev/rcsb-pdb-structures-scraper.md
- https://apify.com/benthepythondev/rcsb-pdb-structures-scraper/api/openapi
- https://data.rcsb.org/rest/v1/core/entry/4HHB
- https://data.rcsb.org/
- https://www.rcsb.org/structure/4HHB
- https://www.rcsb.org/pages/policies
- https://apify.com/smilemask/rcsb-pdb-protein-structure-lookup
- https://apify.com/researchdata/pdb-structure-lookup
- https://apify.com/parseforge/rcsb-pdb-scraper
- https://apify.com/velvety_bedbug/rcsb-protein-scraper
- https://apify.com/real-estate-api/rcsb-pdb-entries-scraper-202611161808
- https://apify.com/zerobreak/rcsb-pdb-chem-comps-scraper
- https://apify.com/memo23/yahoo-finance-scraper/reviews
- https://apify.com/shahidirfan/coinmarketcap-scraper/reviews
- https://www.trustpilot.com/review/apify.com?page=3
- https://docs.apify.com/platform/actors/monetize/pay-per-event
