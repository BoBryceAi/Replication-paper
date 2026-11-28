"""Exercise the target ledger CLI with synthetic evidence only."""

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
CHECKER = ROOT / "tools" / "check-targets.py"
FIXTURE = ROOT / "docs" / "target-ledger.example.csv"


def check_ledger(path):
    return subprocess.run([sys.executable, str(CHECKER), str(path)], capture_output=True, text=True)


class TargetLedgerTest(unittest.TestCase):
    def check_changed_row(self, target, **changes):
        with FIXTURE.open(encoding="utf-8", newline="") as original:
            reader = csv.DictReader(original)
            columns, rows = reader.fieldnames, list(reader)
        next(row for row in rows if row["target_id"] == target).update(changes)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.csv"
            with path.open("w", encoding="utf-8", newline="") as output:
                writer = csv.DictWriter(output, fieldnames=columns)
                writer.writeheader()
                writer.writerows(rows)
            return check_ledger(path)

    def test_route_coverage_and_printed_precision(self):
        run = check_ledger(FIXTURE)
        self.assertEqual(run.returncode, 0, run.stderr)
        summary = json.loads(run.stdout)
        self.assertEqual(summary["targets"], 10)
        self.assertEqual(summary["author_package_verified"], 3)
        self.assertEqual(summary["by_route"], {
            "author_package": {
                "recorded": 8, "blocked_declared_data_gate": 1, "blocked_undeclared_data_gate": 1,
                "match_at_reported_precision": 1, "exact_match": 1, "meets_reported_bound": 1,
                "rounding_compatible": 1, "mismatch": 1, "not_attempted": 1,
            },
            "equivalent_reimplementation": {"recorded": 3, "match_at_reported_precision": 3},
            "local_reconstruction": {"recorded": 1, "local_result": 1},
            "static_review": {"recorded": 1, "static_evidence": 1},
        })
        self.assertEqual(summary["mismatch_reviews"], {"confirmed": 1})

    def test_exact_count_off_by_one_is_a_mismatch(self):
        run = self.check_changed_row("T10", recomputed="8303", review_status="pending",
                                     review_evidence="Synthetic pending review")
        self.assertEqual(run.returncode, 0, run.stderr)
        summary = json.loads(run.stdout)
        self.assertEqual(summary["author_package_verified"], 2)
        self.assertEqual(summary["by_route"]["author_package"]["mismatch"], 2)
        self.assertEqual(summary["by_route"]["author_package"]["rounding_compatible"], 1)
        self.assertEqual(summary["mismatch_reviews"]["pending"], 1)

    def test_mismatch_requires_a_review_record(self):
        run = self.check_changed_row("T03", review_status="", review_evidence="")
        self.assertEqual(run.returncode, 1)
        self.assertIn("mismatch requires an independent review", run.stderr)
