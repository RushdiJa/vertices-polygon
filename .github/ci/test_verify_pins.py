#!/usr/bin/env python3
"""Regression tests for Dockerfile discovery in verify_pins.py.

A linked worktree can itself live under a ``.worktrees`` directory (Vertices
keeps per-task worktrees in ``<repo>/.worktrees/<task>``). The Dockerfile pin
check must inspect the real Dockerfiles of the scanned root in that case, while
still skipping foreign worktrees nested *inside* the scanned root. These tests
exercise both layouts with real repository files and assert that mutating a
disposable copy to a floating base image fails verification.

Run with: python3 .github/ci/test_verify_pins.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VERIFY_SCRIPT = Path(".github/ci/verify_pins.py")
IGNORED_NAMES = (".git", ".worktrees", "node_modules", "bin", "obj", "dist", ".agent-memory")

FLOATING_FRONTEND = ("FROM oven/bun:1.4.4 AS build", "FROM oven/bun:latest AS build")
FLOATING_BACKEND = (
    "FROM mcr.microsoft.com/dotnet/aspnet:10.0.15 AS runtime",
    "FROM mcr.microsoft.com/dotnet/aspnet:latest AS runtime",
)


def copy_clean_export(destination: Path) -> None:
    """Copy the tracked repository content into a clean, git-free export."""
    shutil.copytree(REPO_ROOT, destination, ignore=shutil.ignore_patterns(*IGNORED_NAMES))


def run_verify(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(root / VERIFY_SCRIPT)],
        capture_output=True,
        text=True,
        check=False,
    )


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    command = ["git", "-C", str(repo), "-c", "user.name=Vertices CI", "-c", "user.email=ci@example.invalid", "-c", "commit.gpgsign=false", *args]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise AssertionError(f"{path} does not contain expected fixture text: {old!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


class VerifyPinsDockerfileDiscoveryTests(unittest.TestCase):
    def assert_dockerfiles_inspected(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 0, f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")
        self.assertNotIn("no Dockerfiles present", result.stdout)
        self.assertIn("ok - Dockerfile base images use explicit version tags", result.stdout)

    def assert_floating_image_rejected(self, result: subprocess.CompletedProcess[str], reference: str) -> None:
        self.assertNotEqual(result.returncode, 0, f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")
        self.assertIn("unpinned Dockerfile base images", result.stderr)
        self.assertIn(reference, result.stderr)

    def test_clean_export_inspects_real_dockerfiles_and_rejects_floating_base_image(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / "export"
            copy_clean_export(export)

            result = run_verify(export)
            self.assert_dockerfiles_inspected(result)
            self.assertIn("ok - frontend Dockerfile build Bun matches .bun-version", result.stdout)
            self.assertIn("ok - API Dockerfile build SDK matches global.json", result.stdout)

            replace_once(export / "src/frontend/Dockerfile", *FLOATING_FRONTEND)
            result = run_verify(export)
            self.assert_floating_image_rejected(result, "oven/bun:latest")

    def test_linked_worktree_inspects_real_dockerfiles_and_rejects_floating_base_image(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            copy_clean_export(repo)
            git(repo, "init", "-q")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "base")

            linked = Path(tmp) / ".worktrees" / "linked"
            git(repo, "worktree", "add", "--detach", str(linked), "HEAD")
            self.assertIn(".worktrees", linked.resolve().parts)

            # A foreign worktree nested inside the linked worktree must be skipped.
            foreign = linked / ".worktrees" / "foreign"
            (foreign / "src/frontend").mkdir(parents=True)
            (foreign / "src/frontend/Dockerfile").write_text("FROM oven/bun:latest AS build\n", encoding="utf-8")

            result = run_verify(linked)
            self.assert_dockerfiles_inspected(result)
            self.assertIn("ok - frontend Dockerfile build Bun matches .bun-version", result.stdout)
            self.assertIn("ok - API Dockerfile build SDK matches global.json", result.stdout)
            self.assertNotIn("foreign", result.stdout + result.stderr)

            replace_once(linked / "src/backend/Vertices.Api/Dockerfile", *FLOATING_BACKEND)
            result = run_verify(linked)
            self.assert_floating_image_rejected(result, "mcr.microsoft.com/dotnet/aspnet:latest")

    def test_untagged_postgres_image_in_compose_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / "export"
            copy_clean_export(export)

            replace_once(export / "docker-compose.yml", "image: postgres:17.12", "image: postgres")
            result = run_verify(export)

            self.assertNotEqual(result.returncode, 0, f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")
            self.assertIn("PostgreSQL image references must use an explicit release tag", result.stderr)
            self.assertIn("docker-compose.yml:10 'postgres'", result.stderr)

    def test_untagged_postgres_test_image_constant_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / "export"
            copy_clean_export(export)

            replace_once(
                export / "tests/Vertices.IntegrationTests/Infrastructure/PostgresTestDatabase.cs",
                'public const string Image = "postgres:17.12";',
                'public const string Image = "postgres";',
            )
            result = run_verify(export)

            self.assertNotEqual(result.returncode, 0, f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")
            self.assertIn("PostgreSQL image references must use an explicit release tag", result.stderr)
            self.assertIn("PostgresTestDatabase.cs:30 'postgres'", result.stderr)

    def test_untagged_postgres_builder_literal_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            export = Path(tmp) / "export"
            copy_clean_export(export)

            replace_once(
                export / "tests/Vertices.IntegrationTests/MigrationTests.cs",
                'new PostgreSqlBuilder("postgres:17.12")',
                'new PostgreSqlBuilder("postgres")',
            )
            result = run_verify(export)

            self.assertNotEqual(result.returncode, 0, f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")
            self.assertIn("PostgreSQL image references must use an explicit release tag", result.stderr)
            self.assertIn("MigrationTests.cs:15 'postgres'", result.stderr)

    def test_nested_foreign_worktrees_are_excluded_from_main_checkout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            copy_clean_export(repo)

            foreign = repo / ".worktrees" / "foreign"
            (foreign / "src/frontend").mkdir(parents=True)
            (foreign / "src/frontend/Dockerfile").write_text("FROM oven/bun:latest AS build\n", encoding="utf-8")

            result = run_verify(repo)
            self.assert_dockerfiles_inspected(result)
            self.assertIn("ok - frontend Dockerfile build Bun matches .bun-version", result.stdout)
            self.assertNotIn("foreign", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
