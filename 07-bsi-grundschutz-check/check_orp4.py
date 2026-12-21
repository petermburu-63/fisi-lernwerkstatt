#!/usr/bin/env python3
"""Fail-Closed-Richtlinienprüfer mit eigenen Regeln zum BSI-Grundschutz++."""

import argparse
import json
import math
import sys
from pathlib import Path

DEFAULT_RULES = Path(__file__).resolve().parent / "rules_orp4.json"


def _matches_numeric_type(actual: object, expected: object) -> bool:
    if isinstance(actual, bool) or not isinstance(actual, (int, float)):
        return False
    if isinstance(actual, float) and not math.isfinite(actual):
        return False
    if type(expected) is int:
        return type(actual) is int
    return True


def evaluate_rule(rule: dict, policy: dict) -> tuple[str, object]:
    key = rule["key"]
    if key not in policy or policy[key] is None:
        return "REVIEW", ""

    actual = policy[key]
    operation = rule["op"]
    expected = rule["expected"]

    if operation == "==":
        passed = type(actual) is type(expected) and actual == expected
        return ("PASS" if passed else "FAIL"), actual
    if operation == ">=":
        if not _matches_numeric_type(actual, expected):
            return "FAIL", actual
        return ("PASS" if actual >= expected else "FAIL"), actual
    if operation == "between":
        low, high = expected
        if not (
            _matches_numeric_type(actual, low)
            and _matches_numeric_type(actual, high)
        ):
            return "FAIL", actual
        return ("PASS" if low <= actual <= high else "FAIL"), actual
    return "REVIEW", actual


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "JSON-Richtlinie gegen eigene Lernregeln zum "
            "BSI-Grundschutz++ prüfen."
        )
    )
    parser.add_argument("policy", type=Path)
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES)
    parser.add_argument("--lang", choices=("en", "de"), default="de")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if not args.policy.is_file():
        print(
            f"FEHLER: Richtliniendatei nicht gefunden: {args.policy}",
            file=sys.stderr,
        )
        return 2
    if not args.rules.is_file():
        print(f"FEHLER: Regeldatei nicht gefunden: {args.rules}", file=sys.stderr)
        return 2

    try:
        policy = json.loads(args.policy.read_text(encoding="utf-8"))
        rules_document = json.loads(args.rules.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"FEHLER: Ungültiges JSON: {exc}", file=sys.stderr)
        return 2
    if not isinstance(policy, dict):
        print(
            "FEHLER: Die Richtliniendatei muss ein JSON-Objekt enthalten.",
            file=sys.stderr,
        )
        return 2
    if not isinstance(rules_document, dict) or not isinstance(
        rules_document.get("rules"), list
    ):
        print(
            "FEHLER: Die Regeldatei enthält keine gültige 'rules'-Liste.",
            file=sys.stderr,
        )
        return 2
    label_field = "label_de" if args.lang == "de" else "label_en"

    counts = {"PASS": 0, "FAIL": 0, "REVIEW": 0}
    results = []
    for rule in rules_document["rules"]:
        status, actual = evaluate_rule(rule, policy)
        counts[status] += 1
        results.append(
            {
                "key": rule["key"],
                "status": status,
                "actual": actual,
                "expected": rule["expected"],
                "label": rule[label_field],
            }
        )

    passed_all = counts["FAIL"] == 0 and counts["REVIEW"] == 0
    if args.json:
        print(
            json.dumps(
                {
                    "environment": policy.get("environment", "unknown"),
                    "standard": rules_document.get("standard"),
                    "counts": counts,
                    "overall": "PASS" if passed_all else "FAIL",
                    "results": results,
                },
                indent=2,
            )
        )
    else:
        env = policy.get("environment", "unknown")
        heading = (
            f"=== BSI-Grundschutz++-Lernprüfung ({env}) ==="
            if args.lang == "de"
            else f"=== BSI Grundschutz++ learning check ({env}) ==="
        )
        print(heading)
        for result in results:
            print(
                f"[{result['status']:<6}] {result['label']} "
                f"(actual={result['actual']!r}, expected={result['expected']!r})"
            )
        total_label = "Gesamt" if args.lang == "de" else "Total"
        print(
            f"\n{total_label}: PASS={counts['PASS']}  "
            f"FAIL={counts['FAIL']} REVIEW={counts['REVIEW']}"
        )
        if passed_all:
            print("ERGEBNIS: BESTANDEN" if args.lang == "de" else "RESULT: PASS")
        else:
            print(
                "ERGEBNIS: NICHT BESTANDEN"
                if args.lang == "de"
                else "RESULT: FAIL"
            )

    return 0 if passed_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
