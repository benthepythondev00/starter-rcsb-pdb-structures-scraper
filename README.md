# RCSB PDB Structures Scraper Starter: Python and Node.js CLI for Protein Structure Metadata

Look up Protein Data Bank entries and get clean structure metadata with the [RCSB PDB Structures Scraper Apify Actor](https://apify.com/benthepythondev/rcsb-pdb-structures-scraper) in one terminal command. Each row returns `pdb_id`, `title`, `classification`, `experimental_method`, `resolution_combined`, `polymer_entity_count`, `deposited_at`, `released_at`, `authors`, `entry_url`, `source` and `scraped_at`, plus starter fields `pdb_id_valid`, `rcsb_data_api_url`, `cif_download_url`, `pdb_download_url`, `resolution_angstrom`, `high_resolution`, `deposition_year`, `release_year`, `released_days_ago`, `author_count` and run totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. The Actor reads the public keyless `https://data.rcsb.org/rest/v1/core/entry/{PDB_ID}` endpoint, so you need only a free Apify API token.

The default input is `{"pdbIds": ["4HHB", "1CRN", "6LU7"], "maxResults": 3}` and returns Haemoglobin (4HHB, 1.74 angstrom), Crambin (1CRN, 1.5 angstrom) and the SARS-CoV-2 main protease (6LU7, 2.16 angstrom). PDB archive data and RCSB PDB programmatic APIs are covered by the CC0 1.0 Public Domain Dedication unless an entry comes from an integrated external resource with its own terms, as stated on the [RCSB PDB usage policies page](https://www.rcsb.org/pages/policies). Preserve `source`, `scraped_at` and citations when you republish rows.

Last verified: December 17, 2026 against live Actor `J9gfElQY5omOS6pVW`, build `1.0.2`, run `FmN2trF2f0BhAFfsJ` (3 rows, dataset `asdVJYnMigbhYtUbf`).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch the default 3 structures with Python or Node.js:

```bash
python3 python/rcsb_pdb_cli.py
node node/rcsb_pdb_cli.mjs
```

4. Fetch 5 entries by ID and write JSON plus CSV:

```bash
python3 python/rcsb_pdb_cli.py --pdb-ids 4HHB,1CRN,6LU7,1UBQ,2HHB --max-results 5 --output structures.json --csv structures.csv
```

5. Preview the request and worst-case charge without calling Apify or reading a token:

```bash
node node/rcsb_pdb_cli.mjs --pdb-ids 4HHB,1CRN,6LU7 --max-results 20 --dry-run
```

Both commands print a JSON array of structure rows. Add `--output structures.json` to save the full rows or `--csv structures.csv` to write a flat table for a spreadsheet, database or join.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~rcsb-pdb-structures-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00605&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"pdbIds":["4HHB","1CRN","6LU7"],"maxResults":3}'
```

For 20 IDs with `maxResults=20` use `maxTotalChargeUsd=0.04005`. For 100 IDs with `maxResults=1000` use `maxTotalChargeUsd=0.20005`.

## What is included

| File | Purpose |
| --- | --- |
| `python/rcsb_pdb_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--pdb-ids`, `--max-results`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/rcsb_pdb_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap and dry-run output |
| `examples/sample-input.json` | Ready input for the default 3 structures |
| `examples/sample-output.json` | Three real rows from live Actor run `FmN2trF2f0BhAFfsJ` on December 17, 2026 (dataset `asdVJYnMigbhYtUbf`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for input normalization, cost caps, derived fields, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent listings, upstream source behavior, RCSB data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, latest build and sample run snapshot |
| `skills/rcsb-pdb-structures-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| PDB IDs | `--pdb-ids 4HHB,1CRN,6LU7` | `--pdb-ids 4HHB,1CRN,6LU7` | Comma or space separated PDB IDs, uppercased, deduplicated and capped at 100. Default `4HHB,1CRN,6LU7`. |
| Max results | `--max-results 3` | `--max-results 3` | Maximum PDB IDs the Actor processes, 1 to 1000 (default 3). The Actor loops over `pdbIds[:maxResults]`. |
| Spending cap | `--max-charge 0.01` | `--max-charge 0.01` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from `pdbIds`, `maxResults` and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB, 512 to 1024 (default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output structures.json` | `--output structures.json` | Write full rows to a file. |
| CSV file | `--csv structures.csv` | `--csv structures.csv` | Write the flat structure table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/rcsb_pdb_cli.py --dry-run

# Fetch two entries and write JSON plus CSV
node node/rcsb_pdb_cli.mjs --pdb-ids 1CRN,4HHB --max-results 2 --output structures.json --csv structures.csv

# Normalize a messy ID list and cap the run at 20 IDs
python3 python/rcsb_pdb_cli.py --pdb-ids "4hhb, 1crn, 4HHB, 6lu7" --max-results 20

# Set a lower spending ceiling than the computed worst case
python3 python/rcsb_pdb_cli.py --pdb-ids 4HHB,1CRN,6LU7 --max-results 3 --max-charge 0.005
```

## Output and derived fields

Every row keeps the Actor fields:

| Field | Meaning |
| --- | --- |
| `pdb_id` | Uppercase PDB entry identifier, for example `4HHB`. |
| `title` | Entry title from the RCSB entry response. |
| `classification` | Entry classification when the Actor receives one; `null` on the default sample rows with build 1.0.2. |
| `experimental_method` | Experimental method list; `[]` on the default sample rows with build 1.0.2. |
| `resolution_combined` | Resolution as delivered by the Actor; live rows contain a list such as `[1.74]`. |
| `polymer_entity_count` | Number of polymer entities reported for the entry. |
| `deposited_at` | Deposit timestamp from `rcsb_accession_info.deposit_date`. |
| `released_at` | Initial release timestamp from `rcsb_accession_info.initial_release_date`. |
| `authors` | Author names from `audit_author`. |
| `entry_url` | Canonical RCSB structure page, `https://www.rcsb.org/structure/{pdb_id}`. |
| `source` | Constant `RCSB PDB`. |
| `scraped_at` | UTC ISO timestamp when the Actor built the row. |

The starter adds fields that make a structure export easier to validate, join, filter and load into a spreadsheet or database:

| Field | Meaning |
| --- | --- |
| `pdb_id_valid` | `true` when the ID is 4 alphanumeric characters after uppercasing, `false` otherwise. |
| `rcsb_data_api_url` | Source REST URL used by the Actor, `https://data.rcsb.org/rest/v1/core/entry/{pdb_id}`, or `null` when `pdb_id` is empty. |
| `cif_download_url` | mmCIF download link, `https://files.rcsb.org/download/{pdb_id}.cif`, or `null` when `pdb_id` is empty. |
| `pdb_download_url` | Legacy PDB format link, `https://files.rcsb.org/download/{pdb_id}.pdb`, or `null` when `pdb_id` is empty. |
| `resolution_angstrom` | First numeric value from `resolution_combined`, or `null` when missing or invalid. |
| `high_resolution` | `true` when `resolution_angstrom` is 2.0 or less, `false` when higher, `null` when resolution is missing. |
| `deposition_year` | UTC year parsed from `deposited_at`, or `null` when missing or invalid. |
| `release_year` | UTC year parsed from `released_at`, or `null` when missing or invalid. |
| `released_days_ago` | Whole days from `released_at` to `scraped_at`, clamped to 0, or `null` when either timestamp is unusable. |
| `author_count` | Number of non-empty author strings, or `null` when `authors` is not a list. |
| `records_returned` | Number of structure rows in the run. |
| `unique_pdb_ids` | Distinct non-empty `pdb_id` values in the run. |
| `high_resolution_count` | Rows with `resolution_angstrom` at or below 2.0. |
| `missing_resolution_count` | Rows without a numeric resolution. |
| `best_resolution_angstrom` | Smallest numeric resolution in the run, rounded to 2 decimals, or `null`. |
| `average_resolution_angstrom` | Mean numeric resolution in the run, rounded to 2 decimals, or `null`. |
| `total_polymer_entities` | Sum of numeric `polymer_entity_count` values. |
| `total_authors` | Sum of `author_count` values. |
| `earliest_release_year` | Smallest `release_year` in the run, or `null`. |
| `latest_release_year` | Largest `release_year` in the run, or `null`. |

The starter preserves every Actor field and adds the derived fields rather than rewriting Actor output. In CSV files, list fields such as `authors` are joined with `; ` and booleans are written as `true` or `false`.

## Behavior, coverage and limits

The Actor validates `maxResults` as an integer clamped to 1 to 1000 (default 3), reads `pdbIds` with default and prefill `["4HHB", "1CRN", "6LU7"]`, uppercases each ID, and calls `GET https://data.rcsb.org/rest/v1/core/entry/{pdb_id}` with a 90 second timeout and a descriptive `User-Agent`. It retries transient timeouts and 408, 425, 429, 500, 502, 503 and 504 responses up to 4 attempts with linear backoff (2, 4 and 6 seconds).

The loop processes `pdbIds[:maxResults]` sequentially. When one ID fails after retries, the Actor logs a warning and skips that entry; if at least one row is produced the run succeeds with the rows that worked. If no entry returns a row, the Actor raises an error and the run fails. The Actor does not save a `no_results` sentinel row.

The starter cleans its `--pdb-ids` input by trimming, uppercasing and removing duplicate IDs before calling the Actor, so repeated IDs are not fetched or charged twice. It caps the list at 100 IDs to match the input schema and clamps `--max-results` to 1 to 1000. It sends the cleaned list and `maxResults` unchanged to the Actor.

Current build 1.0.2 returned `classification: null` and `experimental_method: []` on all three sample entries even though `resolution_combined`, `polymer_entity_count`, dates, authors and `entry_url` were populated. The starter keeps those values exactly as delivered and does not guess an experimental method from the title. If you need experimental method or classification in the same row, check the live RCSB entry page linked by `entry_url` or query the RCSB API separately.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.002 | $0.0018 | $0.0017 | $0.0016 | $0.0015 | $0.0014 |

The Free plan price is $2.00 per 1,000 results. The Store page lists "from $1.60 / 1,000 results", which is the Gold plan rate; the Diamond plan rate is $1.40 per 1,000 results. The start event is charged once per GB of memory, minimum one event.

The starter requests `memory=512` so the start event is charged once and sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + min(len(pdbIds), maxResults) * $0.002` on the Free plan. The `min(len(pdbIds), maxResults)` term matters because the Actor processes at most `maxResults` IDs and at most the number of IDs supplied. Default input caps at `$0.00605`; 3 IDs with `maxResults=20` also caps at `$0.00605`; 20 IDs with `maxResults=20` caps at `$0.04005`; 100 IDs with `maxResults=1000` caps at `$0.20005`. The cap is a ceiling, not a fixed charge: Apify charges only for the result rows the Actor actually saves. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set your own lower ceiling.

## What the Actor does, and what it does not do

The Actor validates and bounds the input, calls the RCSB PDB entry REST endpoint once per ID, retries transient errors, normalizes the response into flat fields, adds `source` and `scraped_at`, and saves each row separately to the default dataset.

It does not perform keyword search, sequence search, ligand search or citation lookups beyond the entry fields listed above. It does not return coordinates, mmCIF files, experimental data, citations, DOI, PubMed IDs, molecular weight, keywords, assemblies or chain details. It does not deduplicate IDs, paginate, or detect changes between runs. It does not require an RCSB PDB account, login or API key.

## Data rights and attribution

The RCSB PDB [usage policies page](https://www.rcsb.org/pages/policies) states that the wwPDB policy makes data files in the PDB archive available under the CC0 1.0 Universal Public Domain Dedication, and that data provided by RCSB PDB programmatic APIs are available under the same license unless they originate from an integrated external resource, in which case the licensing restrictions applied by the data provider must be followed. The page encourages attribution to the original authors of PDB structure data where possible.

The Actor reads the public RCSB Data API at `https://data.rcsb.org/rest/v1/core/entry/{pdb_id}` without a key. It does not scrape HTML pages, bypass authentication or copy competitor implementations. Preserve `source`, `scraped_at`, `entry_url` and author names when you republish rows, and cite the original PDB entry and publication as the usage policies suggest. This starter is an independent MIT-licensed project and is not affiliated with or endorsed by RCSB PDB, wwPDB, Rutgers, the University of California San Diego, the NIH or Apify.

## Who is this for?

Structural biology and bioinformatics developers building structure catalogs, teaching examples or metadata tables; data engineers exporting a quick CSV of PDB entries; and analysts who need resolution, dates, author counts and canonical download links without writing an API client by hand.

## FAQ

### What is the RCSB PDB Structures Scraper API?

It is an Apify Actor that returns RCSB Protein Data Bank entry metadata as normalized JSON. Each row contains `pdb_id`, `title`, `classification`, `experimental_method`, `resolution_combined`, `polymer_entity_count`, `deposited_at`, `released_at`, `authors`, `entry_url`, `source` and `scraped_at`. You call it with a free Apify API token and the public RCSB Data API needs no key.

### How many PDB IDs can I pass?

The input schema accepts 1 to 100 PDB IDs in `pdbIds` (default and prefill `["4HHB", "1CRN", "6LU7"]`). The starter cleans, uppercases and deduplicates IDs and caps the list at 100. To fetch more than 100 entries, make multiple Actor runs.

### What is the difference between `pdbIds` and `maxResults`?

`pdbIds` lists the entries to look up. `maxResults` (1 to 1000, default 3) is the loop limit, because the Actor processes `pdbIds[:maxResults]`. This means `maxResults=20` with 3 IDs still processes only 3 entries and caps the worst-case charge at `$0.00605`. Expand `pdbIds` to use a higher `maxResults`.

### Why are `classification` and `experimental_method` empty?

On build 1.0.2 the live sample rows returned `classification: null` and `experimental_method: []`. The starter preserves the Actor output unchanged and does not infer those values. The `entry_url` field links to the RCSB structure page where those details are shown.

### How is resolution returned?

On the live sample run the Actor returned `resolution_combined` as a list such as `[1.74]`. The starter adds `resolution_angstrom` as the first numeric value, plus `high_resolution` true when that value is 2.0 or less. Original `resolution_combined` is preserved.

### What happens if one PDB ID is invalid?

The Actor retries the request and skips an ID that does not return a usable entry. If other IDs produce rows, the run succeeds with those rows and no sentinel row is added. If no ID returns a row, the Actor fails the run with an error. The derived URL fields point to the canonical RCSB Data API and files.rcsb.org links for valid IDs.

### How much does a run cost?

On the Apify Free plan, `$0.00005` for the start event plus `$0.002` per result row ($2.00 per 1,000 results). The starter's default input caps at `$0.00605`, 20 IDs with `maxResults=20` caps at `$0.04005`, and 100 IDs with `maxResults=1000` caps at `$0.20005`. The Store page lists "from $1.60 / 1,000 results" on the Gold plan. Preview the request with `--dry-run` before running.

### Can I export the rows to CSV?

Yes. Add `--csv structures.csv`. The CSV columns are `pdb_id, title, classification, experimental_method, resolution_combined, polymer_entity_count, deposited_at, released_at, authors, entry_url, source, scraped_at, pdb_id_valid, rcsb_data_api_url, cif_download_url, pdb_download_url, resolution_angstrom, high_resolution, deposition_year, release_year, released_days_ago, author_count, records_returned, unique_pdb_ids, high_resolution_count, missing_resolution_count, best_resolution_angstrom, average_resolution_angstrom, total_polymer_entities, total_authors, earliest_release_year, latest_release_year`.

### Does the Actor need an RCSB PDB account or API key?

No. The Actor reads the public `data.rcsb.org` entry endpoint without an RCSB key. You need only a free Apify API token. Follow the RCSB PDB usage policies for attribution and any integrated external resources.

### Can I schedule it or run it from a workflow?

Yes. Save an Apify Task with your `pdbIds` and `maxResults`, schedule it in Apify, or call the documented Apify API endpoint from your own service, cron job, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors.

### Is this an official product of RCSB PDB or Apify?

No. This is an independent MIT-licensed starter and an independent Apify Actor that read the public RCSB Data API. It is not affiliated with or endorsed by RCSB PDB, wwPDB or Apify. Check the current RCSB PDB usage policies before commercial use or redistribution.

## Attribution and data source

- Apify Actor: [RCSB PDB Structures Scraper - Protein Data](https://apify.com/benthepythondev/rcsb-pdb-structures-scraper)
- Upstream source: [RCSB Protein Data Bank](https://www.rcsb.org/) and the [RCSB Data API documentation](https://data.rcsb.org/)
- Upstream entry API used by the Actor: [data.rcsb.org/rest/v1/core/entry/4HHB](https://data.rcsb.org/rest/v1/core/entry/4HHB)
- RCSB PDB policies: [Usage policies](https://www.rcsb.org/pages/policies)
- Independent MIT-licensed starter, not an official RCSB PDB, wwPDB or Apify product.

## Related links

- [RCSB PDB Structures Scraper on Apify Store](https://apify.com/benthepythondev/rcsb-pdb-structures-scraper)
- [Actor markdown twin](https://apify.com/benthepythondev/rcsb-pdb-structures-scraper.md)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/rcsb-pdb-structures-scraper/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)
- [UniProt Proteins Scraper](https://apify.com/benthepythondev/uniprot-proteins-scraper)
- [RNAcentral Sequences Scraper](https://apify.com/benthepythondev/rnacentral-sequences-scraper)
- [OpenAlex Papers Scraper](https://apify.com/benthepythondev/openalex-papers-scraper)
- [PubChem Compounds Scraper](https://apify.com/benthepythondev/pubchem-compounds-scraper)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
