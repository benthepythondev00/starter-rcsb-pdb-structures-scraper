#!/usr/bin/env node
// Zero-dependency CLI starter for the RCSB PDB Structures Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/rcsb_pdb_cli.mjs
//   node node/rcsb_pdb_cli.mjs --pdb-ids 4HHB,1CRN,6LU7 --max-results 3
//   node node/rcsb_pdb_cli.mjs --pdb-ids 1CRN,4HHB --csv structures.csv
//   node node/rcsb_pdb_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~rcsb-pdb-structures-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/rcsb-pdb-structures-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const DATA_API_BASE = "https://data.rcsb.org/rest/v1/core/entry";
const CIF_BASE = "https://files.rcsb.org/download";
const DEFAULT_PDB_IDS = ["4HHB", "1CRN", "6LU7"];
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 1000;
const MAX_PDB_IDS = 100;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.002;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 512;
const MAX_MEMORY_MB = 1024;
const HIGH_RESOLUTION_ANGSTROM = 2.0;

const ACTOR_FIELDS = [
  "pdb_id",
  "title",
  "classification",
  "experimental_method",
  "resolution_combined",
  "polymer_entity_count",
  "deposited_at",
  "released_at",
  "authors",
  "entry_url",
  "source",
  "scraped_at",
];

const DERIVED_FIELDS = [
  "pdb_id_valid",
  "rcsb_data_api_url",
  "cif_download_url",
  "pdb_download_url",
  "resolution_angstrom",
  "high_resolution",
  "deposition_year",
  "release_year",
  "released_days_ago",
  "author_count",
  "records_returned",
  "unique_pdb_ids",
  "high_resolution_count",
  "missing_resolution_count",
  "best_resolution_angstrom",
  "average_resolution_angstrom",
  "total_polymer_entities",
  "total_authors",
  "earliest_release_year",
  "latest_release_year",
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

function parsePdbIds(value = null) {
  let parts = [];
  if (value === null || value === undefined) {
    parts = [...DEFAULT_PDB_IDS];
  } else if (Array.isArray(value)) {
    for (const item of value) {
      parts.push(...String(item ?? "").replaceAll(",", " ").split(/\s+/));
    }
  } else {
    parts = String(value).replaceAll(",", " ").split(/\s+/);
  }
  const out = [];
  for (const item of parts) {
    const text = String(item ?? "").trim().toUpperCase();
    if (!text || out.includes(text)) continue;
    out.push(text);
    if (out.length >= MAX_PDB_IDS) break;
  }
  return out;
}

function parseIntStrict(value, fallback) {
  if (typeof value === "number" && Number.isFinite(value)) return Math.trunc(value);
  if (typeof value === "string" && /^[+-]?\d+$/.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return fallback;
}

function buildInput(pdbIds = DEFAULT_PDB_IDS, maxResults = DEFAULT_MAX_RESULTS) {
  const ids = parsePdbIds(pdbIds);
  if (!ids.length) throw new Error("pdbIds must contain at least one PDB ID");
  const maxInt = parseIntStrict(maxResults, DEFAULT_MAX_RESULTS);
  return {
    pdbIds: ids,
    maxResults: Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt)),
  };
}

function maxRows(actorInput) {
  const ids = Array.isArray(actorInput.pdbIds) ? actorInput.pdbIds : [];
  const limit = Math.max(0, parseIntStrict(actorInput.maxResults, 0));
  return Math.max(0, Math.min(ids.length, limit));
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const rows = maxRows(actorInput);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + rows * RESULT_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function parseIso(value) {
  if (value === null || value === undefined) return null;
  let text = String(value).trim();
  if (!text) return null;
  if (/^\d{4}-\d{2}-\d{2}$/.test(text)) {
    text += "T00:00:00Z";
  } else if (/^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(text) && !/[zZ]|[+-]\d{2}:?\d{2}$/.test(text)) {
    text = `${text.replace(" ", "T")}Z`;
  }
  const millis = Date.parse(text);
  return Number.isNaN(millis) ? null : millis;
}

function numberOrNull(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") return Number.isFinite(value) ? value : null;
  const text = String(value).trim();
  if (!text) return null;
  const parsed = Number(text);
  return Number.isFinite(parsed) ? parsed : null;
}

function entryId(row) {
  const value = row.pdb_id;
  if (value === null || value === undefined) return null;
  const text = String(value).trim().toUpperCase();
  return text || null;
}

function pdbIdValid(value) {
  if (value === null || value === undefined) return false;
  return /^[0-9A-Z]{4}$/.test(String(value).trim().toUpperCase());
}

function encodedId(pdbId) {
  if (pdbId === null || pdbId === undefined) return null;
  const text = String(pdbId).trim().toUpperCase();
  return text || null;
}

function rcsbApiUrl(pdbId) {
  const id = encodedId(pdbId);
  return id === null ? null : `${DATA_API_BASE}/${encodeURIComponent(id)}`;
}

function downloadUrl(pdbId, extension) {
  const id = encodedId(pdbId);
  return id === null ? null : `${CIF_BASE}/${encodeURIComponent(id)}.${extension}`;
}

function resolutionAngstrom(row) {
  const value = row.resolution_combined;
  if (Array.isArray(value)) {
    for (const item of value) {
      const number = numberOrNull(item);
      if (number !== null) return number;
    }
    return null;
  }
  return numberOrNull(value);
}

function highResolution(row) {
  const number = resolutionAngstrom(row);
  if (number === null) return null;
  return number <= HIGH_RESOLUTION_ANGSTROM;
}

function yearOf(value) {
  const millis = parseIso(value);
  return millis === null ? null : new Date(millis).getUTCFullYear();
}

function releasedDaysAgo(releasedAt, scrapedAt) {
  const released = parseIso(releasedAt);
  const scraped = parseIso(scrapedAt);
  if (released === null || scraped === null) return null;
  return Math.max(0, Math.floor((scraped - released) / 86400000));
}

function authorCount(row) {
  if (!Array.isArray(row.authors)) return null;
  return row.authors.filter((name) => typeof name === "string" && name.trim()).length;
}

function rowFields(row) {
  const id = entryId(row);
  return {
    pdb_id_valid: pdbIdValid(id),
    rcsb_data_api_url: rcsbApiUrl(id),
    cif_download_url: downloadUrl(id, "cif"),
    pdb_download_url: downloadUrl(id, "pdb"),
    resolution_angstrom: resolutionAngstrom(row),
    high_resolution: highResolution(row),
    deposition_year: yearOf(row.deposited_at),
    release_year: yearOf(row.released_at),
    released_days_ago: releasedDaysAgo(row.released_at, row.scraped_at),
    author_count: authorCount(row),
  };
}

function runStats(rows) {
  const resolutions = rows
    .map((row) => resolutionAngstrom(row))
    .filter((value) => value !== null);
  const entityValues = rows
    .map((row) => numberOrNull(row.polymer_entity_count))
    .filter((value) => value !== null);
  const authorValues = rows
    .map((row) => authorCount(row))
    .filter((value) => value !== null);
  const releaseYears = rows
    .map((row) => yearOf(row.released_at))
    .filter((value) => value !== null);
  const ids = new Set(rows.map((row) => entryId(row)).filter((value) => value !== null));
  const average = resolutions.length
    ? Number((resolutions.reduce((sum, value) => sum + value, 0) / resolutions.length).toFixed(2))
    : null;
  return {
    records_returned: rows.length,
    unique_pdb_ids: ids.size,
    high_resolution_count: resolutions.filter((value) => value <= HIGH_RESOLUTION_ANGSTROM).length,
    missing_resolution_count: rows.length - resolutions.length,
    best_resolution_angstrom: resolutions.length
      ? Number(Math.min(...resolutions).toFixed(2))
      : null,
    average_resolution_angstrom: average,
    total_polymer_entities: entityValues.length
      ? entityValues.reduce((sum, value) => sum + value, 0)
      : 0,
    total_authors: authorValues.length
      ? authorValues.reduce((sum, value) => sum + value, 0)
      : 0,
    earliest_release_year: releaseYears.length ? Math.min(...releaseYears) : null,
    latest_release_year: releaseYears.length ? Math.max(...releaseYears) : null,
  };
}

function normalizeRows(rows) {
  const normalized = [];
  for (const row of rows) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    normalized.push({ ...row, ...rowFields(row) });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (Array.isArray(value)) {
    return value
      .filter((item) => item !== null && item !== undefined)
      .map(csvCell)
      .join("; ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function csvValue(text) {
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(
      CSV_COLUMNS.map((column) => csvValue(csvCell(row[column]))).join(","),
    );
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 structure records returned";
  const stats = runStats(rows);
  let summary = `${stats.records_returned} structure record(s)`;
  if (stats.best_resolution_angstrom !== null) {
    summary +=
      `, ${stats.high_resolution_count} high resolution (<= 2.0 A), ` +
      `best ${stats.best_resolution_angstrom} A`;
  }
  return summary;
}

function parseArgs(argv) {
  const args = {
    pdbIds: DEFAULT_PDB_IDS.join(","),
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--pdb-ids", "pdbIds"],
    ["--max-results", "maxResults"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (key === "maxCharge") {
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Look up RCSB PDB structures with the RCSB PDB Structures Scraper Apify Actor.",
      "",
      "Options:",
      '  --pdb-ids IDS        Comma or space separated PDB IDs, up to 100 (default "4HHB,1CRN,6LU7")',
      "  --max-results N      Maximum PDB IDs the Actor processes, 1-1000 (default 3)",
      "  --max-charge USD     Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS       Apify run timeout in seconds",
      "  --memory MB          Apify run memory in MB, 512-1024 (default 512)",
      "  --token TOKEN        Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE        Write the full JSON rows to this file",
      "  --csv FILE           Write a flat CSV to this file",
      "  --dry-run            Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-rcsb-pdb-structures-scraper/1.0",
      },
      body: JSON.stringify(actorInput),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch (error) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < MIN_MEMORY_MB || args.memory > MAX_MEMORY_MB) {
    fail(`--memory must be between ${MIN_MEMORY_MB} and ${MAX_MEMORY_MB}`);
  }
  let payload;
  try {
    payload = buildInput(args.pdbIds, args.maxResults);
  } catch (error) {
    fail(error.message);
  }
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();
