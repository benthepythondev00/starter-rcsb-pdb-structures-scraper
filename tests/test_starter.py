import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import rcsb_pdb_cli  # noqa: E402

RAW_ROWS = [
    {
        "pdb_id": "4HHB",
        "title": "THE CRYSTAL STRUCTURE OF HUMAN DEOXYHAEMOGLOBIN AT 1.74 ANGSTROMS RESOLUTION",
        "classification": None,
        "experimental_method": [],
        "resolution_combined": [1.74],
        "polymer_entity_count": 2,
        "deposited_at": "1984-03-07T00:00:00.000+00:00",
        "released_at": "1984-07-17T00:00:00.000+00:00",
        "authors": ["Fermi, G.", "Perutz, M.F."],
        "entry_url": "https://www.rcsb.org/structure/4HHB",
        "source": "RCSB PDB",
        "scraped_at": "2026-12-17T01:40:32.377759+00:00",
    },
    {
        "pdb_id": "1CRN",
        "title": "WATER STRUCTURE OF A HYDROPHOBIC PROTEIN AT ATOMIC RESOLUTION. PENTAGON RINGS OF WATER MOLECULES IN CRYSTALS OF CRAMBIN",
        "classification": None,
        "experimental_method": [],
        "resolution_combined": [1.5],
        "polymer_entity_count": 1,
        "deposited_at": "1981-04-30T00:00:00.000+00:00",
        "released_at": "1981-07-28T00:00:00.000+00:00",
        "authors": ["Hendrickson, W.A.", "Teeter, M.M."],
        "entry_url": "https://www.rcsb.org/structure/1CRN",
        "source": "RCSB PDB",
        "scraped_at": "2026-12-17T01:40:32.403437+00:00",
    },
    {
        "pdb_id": "6LU7",
        "title": "The crystal structure of COVID-19 main protease in complex with an inhibitor N3",
        "classification": None,
        "experimental_method": [],
        "resolution_combined": [2.16],
        "polymer_entity_count": 2,
        "deposited_at": "2020-01-26T00:00:00.000+00:00",
        "released_at": "2020-02-05T00:00:00.000+00:00",
        "authors": ["Liu, X.", "Zhang, B.", "Jin, Z.", "Yang, H.", "Rao, Z."],
        "entry_url": "https://www.rcsb.org/structure/6LU7",
        "source": "RCSB PDB",
        "scraped_at": "2026-12-17T01:40:32.429900+00:00",
    },
]

INCOMPLETE_ROW = {
    "pdb_id": "",
    "title": None,
    "classification": None,
    "experimental_method": [],
    "resolution_combined": ["bad"],
    "polymer_entity_count": "not-a-number",
    "deposited_at": "",
    "released_at": "not-a-date",
    "authors": None,
    "entry_url": None,
    "source": "RCSB PDB",
    "scraped_at": "not-a-date",
}


class RcsbPdbStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamping(self) -> None:
        self.assertEqual(
            rcsb_pdb_cli.build_input(),
            {"pdbIds": ["4HHB", "1CRN", "6LU7"], "maxResults": 3},
        )
        self.assertEqual(
            rcsb_pdb_cli.build_input("4hhb, 1crn, 4HHB", 5000),
            {"pdbIds": ["4HHB", "1CRN"], "maxResults": 1000},
        )
        self.assertEqual(
            rcsb_pdb_cli.build_input([" 6lu7 "], 0),
            {"pdbIds": ["6LU7"], "maxResults": 1},
        )
        self.assertEqual(
            rcsb_pdb_cli.build_input("4HHB 1CRN", "not-a-number"),
            {"pdbIds": ["4HHB", "1CRN"], "maxResults": 3},
        )
        self.assertEqual(
            rcsb_pdb_cli.build_input(None, "-4"),
            {"pdbIds": ["4HHB", "1CRN", "6LU7"], "maxResults": 1},
        )
        many = rcsb_pdb_cli.build_input([f"{i:04d}" for i in range(150)], 1000)
        self.assertEqual(len(many["pdbIds"]), 100)
        self.assertEqual(many["pdbIds"][-1], "0099")
        self.assertEqual(many["maxResults"], 1000)
        for empty in ("", " , ", [], "   "):
            with self.assertRaises(ValueError):
                rcsb_pdb_cli.build_input(empty, 3)

    def test_estimate_cap_and_run_url(self) -> None:
        default = rcsb_pdb_cli.build_input()
        self.assertAlmostEqual(rcsb_pdb_cli.estimate_cap(default), 0.00605, places=6)
        limited_by_ids = rcsb_pdb_cli.build_input(max_results=20)
        self.assertAlmostEqual(rcsb_pdb_cli.estimate_cap(limited_by_ids), 0.00605, places=6)
        twenty = rcsb_pdb_cli.build_input([f"X{i:03d}" for i in range(20)], 20)
        self.assertAlmostEqual(rcsb_pdb_cli.estimate_cap(twenty), 0.04005, places=6)
        maximum = rcsb_pdb_cli.build_input([f"X{i:03d}" for i in range(100)], 1000)
        self.assertAlmostEqual(rcsb_pdb_cli.estimate_cap(maximum), 0.20005, places=6)
        self.assertAlmostEqual(
            rcsb_pdb_cli.estimate_cap(default, memory_mb=2048),
            0.0061,
            places=6,
        )
        url = rcsb_pdb_cli.build_run_url(max_charge_usd=0.00605, memory_mb=512)
        self.assertIn(
            "/acts/benthepythondev~rcsb-pdb-structures-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.00605", url)
        self.assertIn("memory=512", url)

    def test_urls_validation_and_resolution_helpers(self) -> None:
        self.assertTrue(rcsb_pdb_cli.pdb_id_valid("4HHB"))
        self.assertTrue(rcsb_pdb_cli.pdb_id_valid("4hhb"))
        self.assertFalse(rcsb_pdb_cli.pdb_id_valid(""))
        self.assertFalse(rcsb_pdb_cli.pdb_id_valid("ABCDE"))
        self.assertFalse(rcsb_pdb_cli.pdb_id_valid("12-4"))
        self.assertFalse(rcsb_pdb_cli.pdb_id_valid(None))
        self.assertEqual(
            rcsb_pdb_cli.rcsb_api_url("4hhb"),
            "https://data.rcsb.org/rest/v1/core/entry/4HHB",
        )
        self.assertEqual(
            rcsb_pdb_cli.download_url("4HHB", "cif"),
            "https://files.rcsb.org/download/4HHB.cif",
        )
        self.assertEqual(
            rcsb_pdb_cli.download_url("4HHB", "pdb"),
            "https://files.rcsb.org/download/4HHB.pdb",
        )
        self.assertIsNone(rcsb_pdb_cli.rcsb_api_url(""))
        self.assertIsNone(rcsb_pdb_cli.rcsb_api_url(None))
        self.assertIsNone(rcsb_pdb_cli.download_url(None, "cif"))
        self.assertEqual(rcsb_pdb_cli.resolution_angstrom({"resolution_combined": [1.74]}), 1.74)
        self.assertEqual(rcsb_pdb_cli.resolution_angstrom({"resolution_combined": [None, "2.1"]}), 2.1)
        self.assertEqual(rcsb_pdb_cli.resolution_angstrom({"resolution_combined": 2.5}), 2.5)
        self.assertIsNone(rcsb_pdb_cli.resolution_angstrom({"resolution_combined": []}))
        self.assertIsNone(rcsb_pdb_cli.resolution_angstrom({"resolution_combined": ["bad"]}))
        self.assertIsNone(rcsb_pdb_cli.resolution_angstrom({}))
        self.assertTrue(rcsb_pdb_cli.high_resolution({"resolution_combined": [1.5]}))
        self.assertTrue(rcsb_pdb_cli.high_resolution({"resolution_combined": [2.0]}))
        self.assertFalse(rcsb_pdb_cli.high_resolution({"resolution_combined": [2.16]}))
        self.assertIsNone(rcsb_pdb_cli.high_resolution({"resolution_combined": []}))

    def test_date_helpers(self) -> None:
        self.assertEqual(
            rcsb_pdb_cli.year_of("1984-03-07T00:00:00.000+00:00"),
            1984,
        )
        self.assertIsNone(rcsb_pdb_cli.year_of("not-a-date"))
        self.assertIsNone(rcsb_pdb_cli.year_of(None))
        self.assertEqual(
            rcsb_pdb_cli.released_days_ago(
                "2026-12-10T00:00:00Z",
                "2026-12-17T00:00:00Z",
            ),
            7,
        )
        self.assertEqual(
            rcsb_pdb_cli.released_days_ago(
                "2026-12-17T05:00:00Z",
                "2026-12-17T00:00:00Z",
            ),
            0,
        )
        self.assertIsNone(rcsb_pdb_cli.released_days_ago("", "2026-12-17T00:00:00Z"))
        self.assertIsNone(
            rcsb_pdb_cli.released_days_ago("not-a-date", "2026-12-17T00:00:00Z")
        )

    def test_normalize_rows_adds_derived_fields_and_run_stats(self) -> None:
        rows = rcsb_pdb_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first["pdb_id"], "4HHB")
        self.assertEqual(first["title"], RAW_ROWS[0]["title"])
        self.assertIsNone(first["classification"])
        self.assertEqual(first["experimental_method"], [])
        self.assertTrue(first["pdb_id_valid"])
        self.assertEqual(
            first["rcsb_data_api_url"],
            "https://data.rcsb.org/rest/v1/core/entry/4HHB",
        )
        self.assertEqual(first["cif_download_url"], "https://files.rcsb.org/download/4HHB.cif")
        self.assertEqual(first["pdb_download_url"], "https://files.rcsb.org/download/4HHB.pdb")
        self.assertEqual(first["resolution_angstrom"], 1.74)
        self.assertTrue(first["high_resolution"])
        self.assertEqual(first["deposition_year"], 1984)
        self.assertEqual(first["release_year"], 1984)
        self.assertEqual(first["released_days_ago"], 15493)
        self.assertEqual(first["author_count"], 2)
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["unique_pdb_ids"], 3)
        self.assertEqual(first["high_resolution_count"], 2)
        self.assertEqual(first["missing_resolution_count"], 0)
        self.assertEqual(first["best_resolution_angstrom"], 1.5)
        self.assertEqual(first["average_resolution_angstrom"], 1.8)
        self.assertEqual(first["total_polymer_entities"], 5)
        self.assertEqual(first["total_authors"], 9)
        self.assertEqual(first["earliest_release_year"], 1981)
        self.assertEqual(first["latest_release_year"], 2020)
        self.assertEqual(rows[1]["released_days_ago"], 16578)
        self.assertEqual(rows[2]["released_days_ago"], 2507)
        self.assertFalse(rows[2]["high_resolution"])
        self.assertEqual(rows[2]["author_count"], 5)
        self.assertEqual(rows[2]["source"], "RCSB PDB")

    def test_derived_fields_handle_missing_and_invalid_values(self) -> None:
        row = rcsb_pdb_cli.normalize_row(INCOMPLETE_ROW)
        self.assertFalse(row["pdb_id_valid"])
        self.assertIsNone(row["rcsb_data_api_url"])
        self.assertIsNone(row["cif_download_url"])
        self.assertIsNone(row["pdb_download_url"])
        self.assertIsNone(row["resolution_angstrom"])
        self.assertIsNone(row["high_resolution"])
        self.assertIsNone(row["deposition_year"])
        self.assertIsNone(row["release_year"])
        self.assertIsNone(row["released_days_ago"])
        self.assertIsNone(row["author_count"])
        self.assertEqual(row["records_returned"], 1)
        self.assertEqual(row["unique_pdb_ids"], 0)
        self.assertEqual(row["high_resolution_count"], 0)
        self.assertEqual(row["missing_resolution_count"], 1)
        self.assertIsNone(row["best_resolution_angstrom"])
        self.assertIsNone(row["average_resolution_angstrom"])
        self.assertEqual(row["total_polymer_entities"], 0)
        self.assertEqual(row["total_authors"], 0)
        self.assertIsNone(row["earliest_release_year"])
        self.assertIsNone(row["latest_release_year"])

        missing = rcsb_pdb_cli.normalize_row(
            {"pdb_id": "1abc", "source": "RCSB PDB", "scraped_at": "2026-12-17T00:00:00Z"}
        )
        self.assertTrue(missing["pdb_id_valid"])
        self.assertEqual(
            missing["rcsb_data_api_url"],
            "https://data.rcsb.org/rest/v1/core/entry/1ABC",
        )
        self.assertIsNone(missing["resolution_angstrom"])
        self.assertIsNone(missing["high_resolution"])
        self.assertIsNone(missing["author_count"])
        self.assertIsNone(missing["released_days_ago"])
        self.assertEqual(missing["records_returned"], 1)

    def test_summarize_counts_high_resolution_and_best(self) -> None:
        rows = rcsb_pdb_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(
            rcsb_pdb_cli.summarize(rows),
            "3 structure record(s), 2 high resolution (<= 2.0 A), best 1.5 A",
        )
        mixed = rcsb_pdb_cli.normalize_rows([RAW_ROWS[0], INCOMPLETE_ROW])
        self.assertEqual(
            rcsb_pdb_cli.summarize(mixed),
            "2 structure record(s), 1 high resolution (<= 2.0 A), best 1.74 A",
        )
        no_resolution = rcsb_pdb_cli.normalize_rows([INCOMPLETE_ROW])
        self.assertEqual(rcsb_pdb_cli.summarize(no_resolution), "1 structure record(s)")
        self.assertEqual(rcsb_pdb_cli.summarize([]), "0 structure records returned")

    def test_csv_output_keeps_all_columns(self) -> None:
        rows = rcsb_pdb_cli.normalize_rows([RAW_ROWS[0], INCOMPLETE_ROW])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "structures.csv"
            rcsb_pdb_cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8") as handle:
                out = list(csv.DictReader(handle))
        self.assertEqual(len(out), 2)
        self.assertEqual(list(out[0].keys()), rcsb_pdb_cli.CSV_COLUMNS)
        self.assertEqual(len(rcsb_pdb_cli.CSV_COLUMNS), 32)
        self.assertEqual(out[0]["pdb_id"], "4HHB")
        self.assertEqual(out[0]["authors"], "Fermi, G.; Perutz, M.F.")
        self.assertEqual(out[0]["resolution_combined"], "1.74")
        self.assertEqual(out[0]["pdb_id_valid"], "true")
        self.assertEqual(out[0]["high_resolution"], "true")
        self.assertEqual(out[0]["resolution_angstrom"], "1.74")
        self.assertEqual(out[0]["records_returned"], "2")
        self.assertEqual(out[1]["pdb_id"], "")
        self.assertEqual(out[1]["pdb_id_valid"], "false")
        self.assertEqual(out[1]["rcsb_data_api_url"], "")
        self.assertEqual(out[1]["resolution_angstrom"], "")
        self.assertEqual(out[1]["high_resolution"], "")
        self.assertEqual(out[1]["authors"], "")
        self.assertEqual(out[1]["records_returned"], "2")

    def test_python_cli_dry_run(self) -> None:
        result = subprocess.run(
            [sys.executable, "python/rcsb_pdb_cli.py", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"pdbIds": ["4HHB", "1CRN", "6LU7"], "maxResults": 3})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00605, places=6)
        self.assertAlmostEqual(payload["estimated_max_charge_usd"], 0.00605, places=6)
        self.assertIn("memory=512", payload["url"])
        self.assertIn("maxTotalChargeUsd=0.00605", payload["url"])

        custom = subprocess.run(
            [
                sys.executable,
                "python/rcsb_pdb_cli.py",
                "--pdb-ids",
                "4hhb, 1crn, 6lu7",
                "--max-results",
                "20",
                "--max-charge",
                "0.05",
                "--timeout",
                "120",
                "--dry-run",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        out = json.loads(custom.stdout)
        self.assertEqual(out["input"], {"pdbIds": ["4HHB", "1CRN", "6LU7"], "maxResults": 20})
        self.assertAlmostEqual(out["max_total_charge_usd"], 0.05, places=6)
        self.assertAlmostEqual(out["estimated_max_charge_usd"], 0.00605, places=6)
        self.assertIn("maxTotalChargeUsd=0.05000", out["url"])
        self.assertIn("timeout=120", out["url"])

    def test_cli_invalid_input_exits_nonzero(self) -> None:
        for args in (
            [sys.executable, "python/rcsb_pdb_cli.py", "--memory", "64", "--dry-run"],
            [sys.executable, "python/rcsb_pdb_cli.py", "--pdb-ids", "", "--dry-run"],
            [sys.executable, "python/rcsb_pdb_cli.py", "--max-charge", "0", "--dry-run"],
        ):
            result = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("Input error", result.stderr)
        for args in (
            ["node", "node/rcsb_pdb_cli.mjs", "--memory", "64", "--dry-run"],
            ["node", "node/rcsb_pdb_cli.mjs", "--pdb-ids", "", "--dry-run"],
            ["node", "node/rcsb_pdb_cli.mjs", "--max-charge", "0", "--dry-run"],
            ["node", "node/rcsb_pdb_cli.mjs", "--max-results", "abc", "--dry-run"],
            ["node", "node/rcsb_pdb_cli.mjs", "--unknown", "--dry-run"],
        ):
            result = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("Input error", result.stderr)

    def test_node_cli_dry_run(self) -> None:
        result = subprocess.run(
            ["node", "node/rcsb_pdb_cli.mjs", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"pdbIds": ["4HHB", "1CRN", "6LU7"], "maxResults": 3})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00605, places=6)
        self.assertIn("memory=512", payload["url"])

    def test_python_and_node_dry_run_agree(self) -> None:
        args = [
            "--pdb-ids",
            "4hhb, 1crn,6LU7",
            "--max-results",
            "20",
            "--max-charge",
            "0.05",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/rcsb_pdb_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/rcsb_pdb_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(py.stdout), json.loads(node.stdout))

    def test_sample_output_and_snapshot_contract(self) -> None:
        sample = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(sample, rcsb_pdb_cli.normalize_rows(RAW_ROWS))
        sample_input = json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sample_input,
            {"pdbIds": ["4HHB", "1CRN", "6LU7"], "maxResults": 3},
        )
        snapshot = json.loads((ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "J9gfElQY5omOS6pVW")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/rcsb-pdb-structures-scraper")
        self.assertEqual(snapshot["actor"]["title"], "RCSB PDB Structures Scraper - Protein Data")
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.002, places=6)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.0016, places=6)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.0014, places=6)
        self.assertAlmostEqual(snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=6)
        self.assertEqual(snapshot["sampleRun"]["runId"], "FmN2trF2f0BhAFfsJ")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "asdVJYnMigbhYtUbf")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.2")
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 512)
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads((ROOT / "schema/input-schema.json").read_text(encoding="utf-8"))
        self.assertEqual(
            input_schema["properties"]["pdbIds"]["default"],
            ["4HHB", "1CRN", "6LU7"],
        )
        self.assertEqual(
            input_schema["properties"]["pdbIds"]["prefill"],
            ["4HHB", "1CRN", "6LU7"],
        )
        self.assertEqual(input_schema["properties"]["pdbIds"]["minItems"], 1)
        self.assertEqual(input_schema["properties"]["pdbIds"]["maxItems"], 100)
        self.assertEqual(input_schema["properties"]["maxResults"]["default"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["prefill"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["minimum"], 1)
        self.assertEqual(input_schema["properties"]["maxResults"]["maximum"], 1000)
        self.assertEqual(input_schema["required"], [])
        dataset_schema = json.loads((ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8"))
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        self.assertEqual(
            fields,
            [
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
            ],
        )
        output_schema = json.loads((ROOT / "schema/output-schema.json").read_text(encoding="utf-8"))
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/rcsb-pdb-structures-scraper",
            "python/rcsb_pdb_cli.py",
            "node/rcsb_pdb_cli.mjs",
            "maxTotalChargeUsd",
            "maxResults",
            "pdbIds",
            "data.rcsb.org",
            "rcsb.org",
            "rcsb_data_api_url",
            "resolution_angstrom",
            "released_days_ago",
            "0.00605",
            "CC0",
            "4HHB",
        ):
            self.assertIn(needle, readme)
        skill = (ROOT / "skills/rcsb-pdb-structures-scraper-starter/SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(skill.startswith("---\nname: rcsb-pdb-structures-scraper-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("RCSB PDB Structures Scraper", llms)
        self.assertIn("pdbIds", llms)
        self.assertIn("data.rcsb.org", llms)
        self.assertIn("resolution_angstrom", llms)


if __name__ == "__main__":
    unittest.main()
