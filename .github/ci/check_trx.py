#!/usr/bin/env python3
"""Fail CI unless a dotnet test TRX report proves a real, fully passing suite ran.

CI-only helper for the backend integration and architecture test steps. It
rejects missing reports, empty suites, skipped/inconclusive tests, failed tests,
and suites where a required test class did not execute and pass.
"""

from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

TRX_NS = {"t": "http://microsoft.com/schemas/VisualStudio/TeamTest/2010"}


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trx", required=True, help="path to the TRX test results file")
    parser.add_argument("--label", required=True, help="human-readable suite label")
    parser.add_argument(
        "--require-class",
        action="append",
        default=[],
        help="fully qualified test class that must have at least one passed test",
    )
    args = parser.parse_args()

    trx_path = Path(args.trx)
    if not trx_path.is_file():
        fail(f"{args.label}: TRX report was not produced at {trx_path} (no tests ran or the logger failed)")
        return 1
    try:
        root = ET.parse(trx_path).getroot()
    except ET.ParseError as exc:
        fail(f"{args.label}: invalid TRX report: {exc}")
        return 1

    class_by_test_id: dict[str, str] = {}
    for unit_test in root.findall(".//t:TestDefinitions/t:UnitTest", TRX_NS):
        test_id = unit_test.get("id", "")
        method = unit_test.find("t:TestMethod", TRX_NS)
        class_by_test_id[test_id] = method.get("className", "") if method is not None else ""

    results = root.findall(".//t:Results/t:UnitTestResult", TRX_NS)
    errors: list[str] = []
    if not results:
        errors.append("no test results were recorded")

    passed = 0
    non_passed: list[str] = []
    passed_classes: set[str] = set()
    for result in results:
        name = result.get("testName", "<unknown>")
        outcome = result.get("outcome", "<missing>")
        class_name = class_by_test_id.get(result.get("testId", ""), "")
        if outcome == "Passed":
            passed += 1
            if class_name:
                passed_classes.add(class_name)
        else:
            non_passed.append(f"{name} [{outcome}]")

    total = len(results)
    if total <= 0:
        errors.append("no tests were executed")
    if non_passed:
        errors.append(f"{len(non_passed)} test(s) did not pass: {', '.join(non_passed)}")

    for required in args.require_class:
        if required not in passed_classes:
            errors.append(f"required test class did not execute and pass: {required}")

    if errors:
        for error in errors:
            fail(f"{args.label}: {error}")
        fail(f"{args.label}: suite is missing, empty, skipped, or failing")
        return 1

    classes = ", ".join(sorted(passed_classes)) if passed_classes else "<none>"
    print(f"ok - {args.label}: {passed} test(s) passed, 0 other outcomes; classes: {classes}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
