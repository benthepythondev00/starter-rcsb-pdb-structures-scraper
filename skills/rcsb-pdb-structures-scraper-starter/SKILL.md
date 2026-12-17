---
name: rcsb-pdb-structures-scraper-starter
description: Look up RCSB Protein Data Bank structures by PDB ID with the RCSB PDB Structures Scraper Apify Actor. Returns JSON rows with pdb_id, title, classification, experimental_method, resolution_combined, polymer_entity_count, deposited_at, released_at, authors, entry_url, source, scraped_at plus derived pdb_id_valid, rcsb_data_api_url, cif_download_url, pdb_download_url, resolution_angstrom, high_resolution, deposition_year, release_year, released_days_ago, author_count and run totals. Use for structural biology catalogs, CSV exports, metadata enrichment and agent workflows in Python or Node.js. No RCSB API key needed.
---

# RCSB PDB Structures Scraper Starter

## What this skill does

This skill runs the public [RCSB PDB Structures Scraper Apify Actor](https://apify.com/benthepythondev/rcsb-pdb-structures-scraper) and returns Protein Data Bank entry metadata as structured JSON. Each row carries `pdb_id`, `title`, `classification`, `experimental_method`, `resolution_combined`, `polymer_entity_count`, `deposited_at`, `released_at`, `authors`, `entry_url`, `source` and `scraped_at` plus starter fields `pdb_id_valid`, `rcsb_data_api_url`, `cif_download_url`, `pdb_download_url`, `resolution_angstrom`, `high_resolution`, `deposition_year`, `release_year`, `released_days_ago`, `author_count`, `records_returned`, `unique_pdb_ids`, `high_resolution_count`, `missing_resolution_count`, `best_resolution_angstrom`, `average_resolution_angstrom`, `total_polymer_entities`, `total_authors`, `earliest_release_year` and `latest_release_year`. The Actor reads the public keyless `https://data.rcsb.org/rest/v1/core/entry/{PDB_ID}` endpoint, so only a free Apify token is needed.

Use it when a task asks for RCSB PDB or Protein Data Bank entry metadata, structure resolution, deposition or release dates, author lists or canonical structure and download links, or a CSV of PDB records for a catalog, spreadsheet, database or agent workflow. The Actor looks up the supplied `pdbIds` (1 to 100 IDs, default `["4HHB", "1CRN", "6LU7"]`) and saves at most `maxResults` rows (default 3, schema maximum 1000). It does not perform keyword search, sequence search, ligand search, citation lookups, coordinate downloads or change detection, and current build 1.0.2 returned `classification: null` and `experimental_method: []` on the live sample entries.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/rcsb_pdb_cli.py --pdb-ids 4HHB,1CRN,6LU7 --max-results 3 --output structures.json --csv structures.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~rcsb-pdb-structures-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00605&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"pdbIds":["4HHB","1CRN","6LU7"],"maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/rcsb_pdb_cli.mjs --pdb-ids 4HHB,1CRN,6LU7 --max-results 3 --output structures.json --csv structures.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `pdbIds` | array of strings | 1 to 100 PDB entry IDs. Actor default and prefill is `["4HHB", "1CRN", "6LU7"]`. The CLI accepts comma or space separated IDs, trims, uppercases and deduplicates them, then caps at 100. |
| `maxResults` | integer | 1 to 1000 processed IDs. Actor default and prefill is 3. The Actor loops over `pdbIds[:maxResults]`. |

The CLI also accepts `--max-charge`, `--timeout`, `--memory` (512 to 1024), `--token`, `--output`, `--csv` and `--dry-run`.

## Output fields

| Field | Meaning |
| --- | --- |
| `pdb_id` | Uppercase PDB entry identifier, for example `4HHB`. |
| `title` | Entry title from the RCSB entry response. |
| `classification` | Entry classification when the Actor receives one; `null` on the live sample rows with build 1.0.2. |
| `experimental_method` | Experimental method list; `[]` on the live sample rows with build 1.0.2. |
| `resolution_combined` | Resolution as delivered by the Actor; live rows contain a list such as `[1.74]`. |
| `polymer_entity_count` | Number of polymer entities reported for the entry. |
| `deposited_at` | Deposit timestamp from `rcsb_accession_info.deposit_date`. |
| `released_at` | Initial release timestamp from `rcsb_accession_info.initial_release_date`. |
| `authors` | Author names from `audit_author`. |
| `entry_url` | Canonical RCSB structure page, `https://www.rcsb.org/structure/{pdb_id}`. |
| `source` | Constant `RCSB PDB`. |
| `scraped_at` | UTC ISO timestamp when the Actor built the row. |
| `pdb_id_valid` | `true` when the ID is 4 alphanumeric characters after uppercasing. |
| `rcsb_data_api_url` | `https://data.rcsb.org/rest/v1/core/entry/{pdb_id}`, or `null` when `pdb_id` is empty. |
| `cif_download_url` | `https://files.rcsb.org/download/{pdb_id}.cif`, or `null` when `pdb_id` is empty. |
| `pdb_download_url` | `https://files.rcsb.org/download/{pdb_id}.pdb`, or `null` when `pdb_id` is empty. |
| `resolution_angstrom` | First numeric value from `resolution_combined`, or `null`. |
| `high_resolution` | `true` when `resolution_angstrom` is 2.0 or less, `false` when higher, `null` when missing. |
| `deposition_year` | UTC year parsed from `deposited_at`, or `null`. |
| `release_year` | UTC year parsed from `released_at`, or `null`. |
| `released_days_ago` | Whole days from `released_at` to `scraped_at`, clamped to 0, or `null`. |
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

## Cost rule

The Free Apify plan charges $0.002 per result ($2.00 per 1,000 results) plus a $0.00005 Actor Start event. Gold plans pay $0.0016 per result ($1.60 per 1,000 from the Store page) and $0.00004 per start event; Diamond is $0.0014 per result. The starter computes `maxTotalChargeUsd` as `ceil(memory / 1024) * $0.00005 + min(len(pdbIds), maxResults) * $0.002`, sets `memory=512` so the start event is charged once, and prints the request with `--dry-run` before spending. Default input caps at `$0.00605`; 20 IDs with `maxResults=20` caps at `$0.04005`; 100 IDs with `maxResults=1000` caps at `$0.20005`. Apify charges only for rows actually saved.

## Limits and data quirks

The Actor processes IDs in `pdbIds[:maxResults]` sequentially, one GET per ID to `https://data.rcsb.org/rest/v1/core/entry/{pdb_id}`, with up to 4 attempts and linear backoff for transient errors. It skips an ID that fails after retries; if at least one row is returned the run succeeds, otherwise the run fails and no sentinel row is saved. It does not deduplicate IDs, so the starter cleans duplicates before calling the Actor. Only the first numeric value of `resolution_combined` becomes `resolution_angstrom`. Current build 1.0.2 returned `classification: null` and `experimental_method: []` on the default sample rows; the starter preserves those values and does not guess them. RCSB data files and programmatic APIs are under CC0 1.0 unless an integrated external resource applies its own terms.

## Data rights

The RCSB PDB [usage policies page](https://www.rcsb.org/pages/policies) states that the wwPDB policy makes PDB archive data files available under the CC0 1.0 Universal Public Domain Dedication and that RCSB PDB programmatic API data carry the same license unless they originate from an integrated external resource. Preserve `source`, `scraped_at`, `entry_url` and author names when republishing, and cite the original PDB entry and publication where possible. This is an independent MIT-licensed starter, not an official RCSB PDB, wwPDB or Apify product.

## Files

- `python/rcsb_pdb_cli.py` and `node/rcsb_pdb_cli.mjs`: zero-dependency CLIs with `--pdb-ids`, `--max-results`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `FmN2trF2f0BhAFfsJ`
- `docs/starter-research.md`: live pricing, adjacent listings, RCSB data rights and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
