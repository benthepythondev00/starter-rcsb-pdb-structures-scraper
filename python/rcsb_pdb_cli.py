#!/usr/bin/env python3
"""Zero-dependency CLI starter for the RCSB PDB Structures Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/rcsb_pdb_cli.py
    python3 python/rcsb_pdb_cli.py --pdb-ids 4HHB,1CRN,6LU7 --max-results 3
    python3 python/rcsb_pdb_cli.py --pdb-ids 1CRN,4HHB --csv structures.csv
    python3 python/rcsb_pdb_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~rcsb-pdb-structures-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/rcsb-pdb-structures-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
DATA_API_BASE = "https://data.rcsb.org/rest/v1/core/entry"
CIF_BASE = "https://files.rcsb.org/download"
DEFAULT_PDB_IDS = ("4HHB", "1CRN", "6LU7")
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 1000
MAX_PDB_IDS = 100
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.002
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 512
MAX_MEMORY_MB = 1024
HIGH_RESOLUTION_ANGSTROM = 2.0

ACTOR_FIELDS = [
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
]

DERIVED_FIELDS = [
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
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS

PDB_ID_RE = re.compile(r"^[0-9A-Z]{4}$")


def parse_pdb_ids(value: Any = None) -> List[str]:
    """Clean, uppercase and deduplicate PDB IDs in first-seen order."""
    if value is None:
        parts = list(DEFAULT_PDB_IDS)
    elif isinstance(value, str):
        parts = value.replace(",", " ").split()
    else:
        parts = []
        for item in value:
            parts.extend(str(item or "").replace(",", " ").split())
    out: List[str] = []
    for item in parts:
        text = str(item or "").strip().upper()
        if not text or text in out:
            continue
        out.append(text)
        if len(out) >= MAX_PDB_IDS:
            break
    return out


def build_input(
    pdb_ids: Any = DEFAULT_PDB_IDS, max_results: Any = DEFAULT_MAX_RESULTS
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    ids = parse_pdb_ids(pdb_ids)
    if not ids:
        raise ValueError("pdbIds must contain at least one PDB ID")
    try:
        max_int = int(max_results)
    except (TypeError, ValueError):
        max_int = DEFAULT_MAX_RESULTS
    return {
        "pdbIds": ids,
        "maxResults": max(1, min(MAX_RESULTS_LIMIT, max_int)),
    }


def max_rows(actor_input: Dict[str, Any]) -> int:
    """The Actor processes at most min(len(pdbIds), maxResults) entries."""
    ids = actor_input.get("pdbIds") or []
    try:
        limit = int(actor_input.get("maxResults") or 0)
    except (TypeError, ValueError):
        limit = 0
    return max(0, min(len(ids), limit))


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus one result per allowed row."""
    rows = max_rows(actor_input)
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + rows * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _parse_iso(value: Any) -> Optional[datetime]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _number(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    text = str(value).strip()
    if not text:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _json_number(value: Optional[float]) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _entry_id(row: Dict[str, Any]) -> Optional[str]:
    value = row.get("pdb_id")
    if value is None:
        return None
    text = str(value).strip().upper()
    return text or None


def pdb_id_valid(value: Any) -> bool:
    if value is None:
        return False
    return bool(PDB_ID_RE.fullmatch(str(value).strip().upper()))


def rcsb_api_url(pdb_id: Any) -> Optional[str]:
    if pdb_id is None:
        return None
    text = str(pdb_id).strip().upper()
    if not text:
        return None
    return f"{DATA_API_BASE}/{quote(text, safe='-_.~')}"


def download_url(pdb_id: Any, extension: str) -> Optional[str]:
    if pdb_id is None:
        return None
    text = str(pdb_id).strip().upper()
    if not text:
        return None
    return f"{CIF_BASE}/{quote(text, safe='-_.~')}.{extension}"


def resolution_angstrom(row: Dict[str, Any]) -> Any:
    value = row.get("resolution_combined")
    if isinstance(value, (list, tuple)):
        for item in value:
            number = _number(item)
            if number is not None:
                return _json_number(number)
        return None
    return _json_number(_number(value))


def high_resolution(row: Dict[str, Any]) -> Optional[bool]:
    number = _number(resolution_angstrom(row))
    if number is None:
        return None
    return number <= HIGH_RESOLUTION_ANGSTROM


def year_of(value: Any) -> Optional[int]:
    parsed = _parse_iso(value)
    return parsed.year if parsed is not None else None


def released_days_ago(released_at: Any, scraped_at: Any) -> Optional[int]:
    released = _parse_iso(released_at)
    scraped = _parse_iso(scraped_at)
    if released is None or scraped is None:
        return None
    seconds = (scraped - released).total_seconds()
    return max(0, int(seconds // 86400))


def author_count(row: Dict[str, Any]) -> Optional[int]:
    authors = row.get("authors")
    if not isinstance(authors, (list, tuple)):
        return None
    return sum(1 for name in authors if isinstance(name, str) and name.strip())


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    entry_id = _entry_id(row)
    return {
        "pdb_id_valid": pdb_id_valid(entry_id),
        "rcsb_data_api_url": rcsb_api_url(entry_id),
        "cif_download_url": download_url(entry_id, "cif"),
        "pdb_download_url": download_url(entry_id, "pdb"),
        "resolution_angstrom": resolution_angstrom(row),
        "high_resolution": high_resolution(row),
        "deposition_year": year_of(row.get("deposited_at")),
        "release_year": year_of(row.get("released_at")),
        "released_days_ago": released_days_ago(row.get("released_at"), row.get("scraped_at")),
        "author_count": author_count(row),
    }


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    resolutions = [
        value
        for value in (_number(resolution_angstrom(row)) for row in rows)
        if value is not None
    ]
    high_count = sum(1 for value in resolutions if value <= HIGH_RESOLUTION_ANGSTROM)
    entity_values = [
        value
        for value in (_number(row.get("polymer_entity_count")) for row in rows)
        if value is not None
    ]
    author_values = [
        value
        for value in (author_count(row) for row in rows)
        if value is not None
    ]
    release_years = [
        value
        for value in (year_of(row.get("released_at")) for row in rows)
        if value is not None
    ]
    ids = {_entry_id(row) for row in rows if _entry_id(row)}
    average = round(sum(resolutions) / len(resolutions), 2) if resolutions else None
    return {
        "records_returned": len(rows),
        "unique_pdb_ids": len(ids),
        "high_resolution_count": high_count,
        "missing_resolution_count": len(rows) - len(resolutions),
        "best_resolution_angstrom": _json_number(round(min(resolutions), 2)) if resolutions else None,
        "average_resolution_angstrom": _json_number(average),
        "total_polymer_entities": int(sum(entity_values)) if entity_values else 0,
        "total_authors": int(sum(author_values)) if author_values else 0,
        "earliest_release_year": min(release_years) if release_years else None,
        "latest_release_year": max(release_years) if release_years else None,
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field and add derived structure fields plus run totals."""
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        normalized.append({**row, **_row_fields(row)})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return "; ".join(_csv_cell(item) for item in value if item is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_cell(row.get(column)) for column in CSV_COLUMNS])


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-rcsb-pdb-structures-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 structure records returned"
    stats = run_stats(rows)
    summary = f"{stats['records_returned']} structure record(s)"
    if stats["best_resolution_angstrom"] is not None:
        summary += (
            f", {stats['high_resolution_count']} high resolution (<= 2.0 A), "
            f"best {stats['best_resolution_angstrom']} A"
        )
    return summary


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Look up RCSB PDB structures with the RCSB PDB Structures Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--pdb-ids",
        default=",".join(DEFAULT_PDB_IDS),
        help='Comma or space separated PDB IDs, up to 100 (default "4HHB,1CRN,6LU7")',
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum PDB IDs the Actor processes, 1-1000 (default 3)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help="Apify run memory in MB, 512-1024 (default 512)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB or args.memory > MAX_MEMORY_MB:
        print(
            f"Input error: --memory must be between {MIN_MEMORY_MB} and {MAX_MEMORY_MB}",
            file=sys.stderr,
        )
        return 2
    try:
        payload = build_input(pdb_ids=args.pdb_ids, max_results=args.max_results)
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
