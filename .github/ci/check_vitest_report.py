#!/usr/bin/env python3
"""Fail CI unless a Vitest JSON report proves a real, fully passing suite ran.

CI-only helper for the frontend unit and Vitest Browser Mode steps. It rejects
missing reports, empty suites, skipped/pending/todo tests, and failed tests so a
missing or neutered suite can never pass as evidence.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, help="path to the Vitest JSON report")
    parser.add_argument("--label", required=True, help="human-readable suite label")
    parser.add_argument(
        "--require-suffix",
        action="append",
        default=[],
        help="require at least one executed test file whose path ends with this suffix",
    )
    args = parser.parse_args()

    report_path = Path(args.report)
    if not report_path.is_file():
        fail(f"{args.label}: Vitest JSON report was not produced at {report_path}")
        return 1
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"{args.label}: invalid Vitest JSON report: {exc}")
        return 1
    if not isinstance(report, dict):
        fail(f"{args.label}: expected a JSON object in the Vitest report")
        return 1

    errors: list[str] = []
    test_results = report.get("testResults")
    if not isinstance(test_results, list) or not test_results:
        errors.append("no test files were executed")

    total_tests = report.get("numTotalTests", 0)
    passed_tests = report.get("numPassedTests", 0)
    failed_tests = report.get("numFailedTests", 0)
    failed_suites = report.get("numFailedTestSuites", 0)
    pending_suites = report.get("numPendingTestSuites", 0)
    pending_tests = report.get("numPendingTests", 0)
    todo_tests = report.get("numTodoTests", 0)

    if report.get("success") is not True:
        errors.append("Vitest reported success=false")
    if not isinstance(total_tests, int) or total_tests <= 0:
        errors.append(f"no tests were executed (numTotalTests={total_tests!r})")
    if failed_tests != 0:
        errors.append(f"{failed_tests} test(s) failed")
    if failed_suites != 0:
        errors.append(f"{failed_suites} test file(s) failed")
    if pending_suites != 0:
        errors.append(f"{pending_suites} test file(s) were skipped/pending")
    if pending_tests != 0:
        errors.append(f"{pending_tests} test(s) were skipped/pending")
    if todo_tests != 0:
        errors.append(f"{todo_tests} test(s) were marked todo")
    if passed_tests != total_tests:
        errors.append(f"only {passed_tests} of {total_tests} tests passed")

    files: list[str] = []
    executed_passed = 0
    if isinstance(test_results, list):
        for entry in test_results:
            name = str(entry.get("name", "<unknown>"))
            files.append(name)
            status = entry.get("status")
            if status != "passed":
                errors.append(f"test file did not pass (status={status!r}): {name}")
            assertions = entry.get("assertionResults")
            if not isinstance(assertions, list) or not assertions:
                errors.append(f"test file reported no assertions: {name}")
                continue
            for assertion in assertions:
                assertion_status = assertion.get("status")
                if assertion_status != "passed":
                    errors.append(
                        f"test {assertion.get('fullName', assertion.get('title', '<unknown>'))} had status {assertion_status!r}"
                    )
                else:
                    executed_passed += 1
    if executed_passed <= 0:
        errors.append("no passed tests found in the report")

    for suffix in args.require_suffix:
        if not any(name.endswith(suffix) for name in files):
            errors.append(f"no executed test file matched required suffix '{suffix}'")

    if errors:
        for error in errors:
            fail(f"{args.label}: {error}")
        fail(f"{args.label}: suite is missing, empty, skipped, or failing")
        return 1

    print(
        f"ok - {args.label}: {len(files)} test file(s), {passed_tests} passed, 0 failed, 0 skipped/todo"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
