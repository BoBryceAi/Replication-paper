"""Validate a numerical reproduction target ledger and summarize its coverage."""

import argparse
from collections import Counter
import csv
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, localcontext
import json
import operator
from pathlib import Path
import re


FIELDS = (
    "target_id", "source_version", "locator", "metric", "published", "comparison", "route",
    "execution", "recomputed", "reason", "evidence", "review_status", "review_evidence",
)
ROUTES = ("author_package", "equivalent_reimplementation", "local_reconstruction", "static_review")
NUMERICAL_ROUTES = ("author_package", "equivalent_reimplementation")
BLOCKERS = (
    "declared_data_gate", "undeclared_data_gate", "missing_code", "missing_software", "run_failed", "other",
)
REVIEWS = ("pending", "confirmed", "unresolved")
NUMBER = re.compile(r"[+-]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?(%)?")
NUMERIC_CHARACTERS = str.maketrans({"−": "-", " ": ",", "\u00a0": ",", "\u2009": ",", "\u202f": ","})
BOUND = re.compile(r"^(<=|>=|<|>)\s*")
BOUND_OPERATORS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}


def parse_number(value):
    normalized = value.translate(NUMERIC_CHARACTERS)
    match = NUMBER.fullmatch(normalized)
    if not match:
        raise ValueError("expected a finite printed number, with optional thousands separators or percent sign")
    number = Decimal(normalized.rstrip("%").replace(",", ""))
    digits = number.as_tuple()
    if len(digits.digits) > 1000 or abs(digits.exponent) > 1000:
        raise ValueError("numeric value is outside the supported precision range")
    return number, match.group(1) or ""


def parse_published(value):
    normalized = value.replace("≤", "<=").replace("≥", ">=")
    bound = BOUND.match(normalized)
    if bound:
        return parse_number(normalized[bound.end():]), bound.group(1)
    return parse_number(normalized), ""


def compare(published, bound, recomputed, comparison):
    expected, expected_unit = published
    actual, actual_unit = recomputed
    if actual_unit != expected_unit:
        raise ValueError("published and recomputed numbers must use the same scale")
    if bound:
        return "meets_reported_bound" if BOUND_OPERATORS[bound](actual, expected) else "mismatch"
    if comparison == "exact":
        return "exact_match" if actual == expected else "mismatch"
    with localcontext() as context:
        context.prec = 4000
        if actual.quantize(expected, rounding=ROUND_HALF_EVEN) == expected:
            return "match_at_reported_precision"
        last_printed_unit = Decimal(1).scaleb(expected.as_tuple().exponent)
        if abs(actual - expected) <= last_printed_unit:
            return "rounding_compatible"
    return "mismatch"


def classify(row, published, bound):
    route, execution, reason = (row[field] for field in ("route", "execution", "reason"))
    if route not in ROUTES:
        raise ValueError(f"route must be one of {', '.join(ROUTES)}")
    if execution == "blocked":
        if reason not in BLOCKERS or not row["evidence"] or row["recomputed"]:
            raise ValueError("blocked rows require a blocker and evidence, with recomputed blank")
        return f"blocked_{reason}"
    if execution == "not_attempted":
        if not reason or row["recomputed"]:
            raise ValueError("not_attempted rows require a reason, with recomputed blank")
        return execution
    if reason or not row["evidence"]:
        raise ValueError("completed rows require an evidence reference and a blank reason")
    if execution == "static_evidence" and route == "static_review" and not row["recomputed"]:
        return execution
    if execution != "rerun" or route == "static_review":
        raise ValueError("use rerun for numerical routes or static_evidence for completed static reviews")
    recomputed = parse_number(row["recomputed"])
    if route == "local_reconstruction":
        return "local_result"
    return compare(published, bound, recomputed, row["comparison"])


def validate_review(row, outcome):
    status = row["review_status"]
    if status and status not in REVIEWS:
        raise ValueError(f"review_status must be one of {', '.join(REVIEWS)}")
    if bool(status) != bool(row["review_evidence"]):
        raise ValueError("supply both review_status and review_evidence")
    if outcome == "mismatch" and not status:
        raise ValueError("a mismatch requires an independent review status and evidence or a pending review note")


def summarize(path):
    by_route = {route: Counter() for route in ROUTES}
    reviews = Counter()
    targets = {}
    seen_locators = {}
    seen_routes = set()

    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != list(FIELDS):
            raise ValueError(f"expected CSV header: {','.join(FIELDS)}")
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("row does not match the number of columns in the header")
                row = {field: value.strip() for field, value in row.items()}
                target = row["target_id"]
                identity = tuple(row[field] for field in ("source_version", "locator", "metric"))
                if not target or not all(identity):
                    raise ValueError("target_id, source_version, locator, and metric are required")
                if seen_locators.setdefault(identity, target) != target:
                    raise ValueError("reuse the existing target ID for this source location and metric")
                details = (*identity, row["published"], row["comparison"])
                if targets.setdefault(target, details) != details:
                    raise ValueError("source, location, metric, value, and comparison must agree across approaches")
                key = (target, row["route"])
                if key in seen_routes:
                    raise ValueError("repeat a target only when recording a different approach")
                seen_routes.add(key)
                published, bound = parse_published(row["published"])
                if row["comparison"] not in ("printed_precision", "exact"):
                    raise ValueError("comparison must be printed_precision or exact")
                if bound and row["comparison"] == "exact":
                    raise ValueError("reported bounds use printed_precision")
                outcome = classify(row, published, bound)
                validate_review(row, outcome)
                by_route[row["route"]][outcome] += 1
                if outcome == "mismatch":
                    reviews[row["review_status"]] += 1
            except (ValueError, InvalidOperation) as error:
                raise ValueError(f"CSV line {reader.line_num}: {error}") from error

    if not targets:
        raise ValueError("ledger must register at least one target")
    return {
        "targets": len(targets),
        "author_package_verified": sum(by_route["author_package"][status] for status in (
            "match_at_reported_precision", "meets_reported_bound", "exact_match",
        )),
        "by_route": {route: {"recorded": sum(counts.values()), **counts} for route, counts in by_route.items()},
        "mismatch_reviews": dict(reviews),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    try:
        summary = summarize(args.ledger)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Invalid target ledger: {error}\n")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
