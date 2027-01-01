#!/usr/bin/env python3
"""Verify that the repository pins every toolchain and dependency it relies on.

This is a CI-only helper. It checks the committed pins and lock files and, when
the corresponding actions have already installed them, compares the installed
.NET SDK and Bun versions with those pins. It never downloads anything.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

EXACT_SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
EXACT_RELEASE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$")
POSTGRES_RELEASE = re.compile(r"^\d+\.\d+(?:\.\d+)?$")
IMAGE_REF = re.compile(r"^([^@\s]+?)(?:@sha256:[0-9a-fA-F]+)?$")
RUNS_ON = re.compile(r"^\s*runs-on:\s*(.+?)\s*$")
PINNED_UBUNTU_RUNNER = re.compile(r"^ubuntu-\d{2}\.\d{2}$")

errors: list[str] = []


def ok(message: str) -> None:
    print(f"ok - {message}")


def check(condition: bool, success: str, failure: str) -> bool:
    if condition:
        ok(success)
        return True
    errors.append(failure)
    print(f"ERROR: {failure}", file=sys.stderr)
    return False


def load_json(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"missing required file: {path.as_posix()}")
        print(f"ERROR: missing required file: {path.as_posix()}", file=sys.stderr)
        return None
    except json.JSONDecodeError as exc:
        errors.append(f"invalid JSON in {path.as_posix()}: {exc}")
        print(f"ERROR: invalid JSON in {path.as_posix()}: {exc}", file=sys.stderr)
        return None
    if not isinstance(data, dict):
        errors.append(f"expected a JSON object in {path.as_posix()}")
        print(f"ERROR: expected a JSON object in {path.as_posix()}", file=sys.stderr)
        return None
    return data


def is_excluded(path: Path, root: Path) -> bool:
    return any(part in {"bin", "obj", "node_modules", ".git"} for part in path.relative_to(root).parts)


def image_tag(reference: str) -> tuple[str, str | None]:
    """Return (repository, tag) for an image reference such as repo/name:tag."""
    match = IMAGE_REF.match(reference.strip())
    if match is None:
        return reference.strip(), None
    without_digest = match.group(1)
    last = without_digest.rsplit("/", 1)[-1]
    if ":" not in last:
        return without_digest, None
    repository, tag = without_digest.rsplit(":", 1)
    return repository, tag


def verify_sdk(root: Path) -> str | None:
    global_json = load_json(root / "global.json")
    if global_json is None:
        return None
    sdk = global_json.get("sdk")
    if not isinstance(sdk, dict):
        errors.append("global.json: missing sdk object")
        print("ERROR: global.json: missing sdk object", file=sys.stderr)
        return None
    version = sdk.get("version")
    if not isinstance(version, str) or EXACT_SEMVER.match(version) is None:
        errors.append(f"global.json: sdk.version must be an exact version, got {version!r}")
        print(f"ERROR: {errors[-1]}", file=sys.stderr)
        return None
    ok(f".NET SDK pinned exactly to {version}")
    check(
        sdk.get("rollForward") == "disable",
        "global.json disables SDK roll-forward",
        "global.json: sdk.rollForward must be 'disable'",
    )
    check(
        sdk.get("allowPrerelease") is False,
        "global.json rejects prerelease SDKs",
        "global.json: sdk.allowPrerelease must be false",
    )
    return version


def verify_bun(root: Path) -> str | None:
    version_file = root / "src/frontend/.bun-version"
    try:
        version = version_file.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        errors.append("missing required file: src/frontend/.bun-version")
        print(f"ERROR: {errors[-1]}", file=sys.stderr)
        return None
    if EXACT_SEMVER.match(version) is None:
        errors.append(f"src/frontend/.bun-version must be an exact version, got {version!r}")
        print(f"ERROR: {errors[-1]}", file=sys.stderr)
        return None
    ok(f"Bun pinned exactly to {version} in src/frontend/.bun-version")
    return version


def verify_frontend(root: Path, bun_version: str | None) -> None:
    package_json = load_json(root / "src/frontend/package.json")
    if package_json is None:
        return
    if bun_version is not None:
        check(
            package_json.get("packageManager") == f"bun@{bun_version}",
            f"package.json packageManager matches Bun {bun_version}",
            f"src/frontend/package.json: packageManager must be 'bun@{bun_version}', got {package_json.get('packageManager')!r}",
        )
    scripts = package_json.get("scripts")
    if not isinstance(scripts, dict):
        errors.append("src/frontend/package.json: missing scripts object")
        print(f"ERROR: {errors[-1]}", file=sys.stderr)
    else:
        required_scripts = ["build", "lint", "format:check", "typecheck", "test:unit", "test:browser"]
        missing = [script for script in required_scripts if not isinstance(scripts.get(script), str) or not scripts[script].strip()]
        check(
            not missing,
            f"package.json defines every script CI runs ({', '.join(required_scripts)})",
            f"src/frontend/package.json: missing required scripts: {', '.join(missing)}",
        )
    unpinned: list[str] = []
    found_any = False
    for section in ("dependencies", "devDependencies"):
        entries = package_json.get(section)
        if entries is None:
            continue
        if not isinstance(entries, dict):
            errors.append(f"src/frontend/package.json: {section} must be an object")
            print(f"ERROR: {errors[-1]}", file=sys.stderr)
            continue
        for name, spec in entries.items():
            found_any = True
            if not isinstance(spec, str) or EXACT_SEMVER.match(spec) is None:
                unpinned.append(f"{section}.{name}={spec!r}")
    if not found_any:
        errors.append("src/frontend/package.json: no dependencies found")
        print(f"ERROR: {errors[-1]}", file=sys.stderr)
    check(
        found_any and not unpinned,
        "every frontend dependency uses an exact version",
        f"src/frontend/package.json: non-exact dependency versions: {', '.join(unpinned)}",
    )
    lockfile = root / "src/frontend/bun.lock"
    check(
        lockfile.exists() and lockfile.stat().st_size > 0,
        "src/frontend/bun.lock is committed and non-empty",
        "src/frontend/bun.lock: missing or empty lockfile",
    )


def verify_dotnet_tools(root: Path) -> None:
    manifest = load_json(root / ".config/dotnet-tools.json")
    if manifest is None:
        return
    tools = manifest.get("tools")
    if not isinstance(tools, dict) or not isinstance(tools.get("dotnet-ef"), dict):
        errors.append(".config/dotnet-tools.json: missing dotnet-ef tool pin")
        print(f"ERROR: {errors[-1]}", file=sys.stderr)
        return
    tool = tools["dotnet-ef"]
    version = tool.get("version")
    check(
        isinstance(version, str) and EXACT_SEMVER.match(version) is not None,
        f"dotnet-ef tool pinned exactly to {version}",
        f".config/dotnet-tools.json: dotnet-ef version must be exact, got {version!r}",
    )
    check(
        tool.get("rollForward") is False,
        "dotnet-ef tool disables roll-forward",
        ".config/dotnet-tools.json: dotnet-ef rollForward must be false",
    )
    check(
        "dotnet-ef" in tool.get("commands", []),
        "dotnet-ef tool exposes the dotnet-ef command",
        ".config/dotnet-tools.json: dotnet-ef commands must include 'dotnet-ef'",
    )


def verify_backend_projects(root: Path, sdk_version: str | None) -> None:
    props = root / "Directory.Build.props"
    props_text = props.read_text(encoding="utf-8") if props.exists() else ""
    check(
        "<RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>" in props_text,
        "Directory.Build.props enables RestorePackagesWithLockFile",
        "Directory.Build.props: RestorePackagesWithLockFile must be enabled",
    )
    check(
        (root / "src/backend/Vertices.sln").exists(),
        "src/backend/Vertices.sln exists",
        "src/backend/Vertices.sln: missing backend solution",
    )
    expected_tfm = f"net{sdk_version.split('.')[0]}.0" if sdk_version else None
    projects: list[Path] = []
    for base in (root / "src/backend", root / "tests"):
        if base.exists():
            projects.extend(sorted(p for p in base.rglob("*.csproj") if not is_excluded(p, root)))
    if not projects:
        errors.append("no backend or test .csproj files found")
        print(f"ERROR: {errors[-1]}", file=sys.stderr)
        return
    missing_locks: list[str] = []
    wrong_tfm: list[str] = []
    for project in projects:
        lock = project.parent / "packages.lock.json"
        if not lock.exists() or lock.stat().st_size == 0:
            missing_locks.append(project.relative_to(root).as_posix())
        text = project.read_text(encoding="utf-8")
        tfm = re.search(r"<TargetFramework>([^<]+)</TargetFramework>", text)
        if tfm is None or (expected_tfm is not None and tfm.group(1).strip() != expected_tfm):
            wrong_tfm.append(project.relative_to(root).as_posix())
    check(
        not missing_locks,
        f"every backend/test project ({len(projects)}) has a committed non-empty packages.lock.json",
        f"missing or empty packages.lock.json next to: {', '.join(missing_locks)}",
    )
    check(
        not wrong_tfm,
        f"every backend/test project targets the pinned framework {expected_tfm}",
        f"unexpected TargetFramework in: {', '.join(wrong_tfm)} (expected {expected_tfm})",
    )


def split_image_reference(reference: str) -> tuple[str, str | None]:
    """Return (repository, tag) for an image reference such as postgres:17.12."""
    without_digest = reference.split("@", 1)[0]
    last = without_digest.rsplit("/", 1)[-1]
    if ":" not in last:
        return without_digest, None
    repository, tag = without_digest.rsplit(":", 1)
    return repository, tag


def is_postgres_repository(repository: str) -> bool:
    normalized = repository.lower()
    return normalized in {"postgres", "library/postgres", "docker.io/library/postgres"}


def compose_image_references(text: str) -> list[tuple[int, str]]:
    references: list[tuple[int, str]] = []
    for number, raw_line in enumerate(text.splitlines(), start=1):
        match = re.match(r"^\s*image:\s*(['\"]?)([^\s'\"#]+)\1\s*(?:#.*)?$", raw_line)
        if match is not None:
            references.append((number, match.group(2)))
    return references


def csharp_postgres_image_references(text: str) -> list[tuple[int, str | None, str]]:
    """Collect PostgreSQL image references passed to Testcontainers builders.

    Returns (line, resolved_reference, problem) tuples. A builder call whose
    image argument is missing or cannot be resolved to a repository literal is
    reported as a problem instead of being silently skipped.
    """
    assignments: dict[str, str] = {}
    for match in re.finditer(
        r"\b(?:const\s+string|static\s+readonly\s+string|string|var)\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*\"([^\"]*)\"",
        text,
    ):
        assignments[match.group(1)] = match.group(2)

    references: list[tuple[int, str | None, str]] = []
    for match in re.finditer(r"\b(?:PostgreSqlBuilder|WithImage)\s*\(\s*([^)]*)\)", text):
        line = text.count("\n", 0, match.start()) + 1
        argument = match.group(1).strip()
        if not argument:
            references.append((line, None, f"line {line}: {match.group(0)} has no explicit image argument"))
            continue
        token = argument.split(",", 1)[0].strip()
        literal = re.fullmatch(r"\"([^\"]*)\"", token)
        if literal is not None:
            value = literal.group(1)
        elif re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", token):
            name = token.rsplit(".", 1)[-1]
            if name not in assignments:
                references.append(
                    (line, None, f"line {line}: cannot resolve PostgreSQL image argument '{token}' to a string literal")
                )
                continue
            value = assignments[name]
        else:
            references.append(
                (line, None, f"line {line}: cannot verify non-literal PostgreSQL image argument '{token}'")
            )
            continue
        if "${" in value:
            references.append((line, None, f"line {line}: PostgreSQL image argument '{value}' uses variable interpolation"))
            continue
        references.append((line, value, ""))
    return references


def verify_postgres_image(root: Path) -> str | None:
    references: list[tuple[str, str, str | None]] = []
    problems: list[str] = []

    for compose in sorted(p for p in root.glob("docker-compose*.y*ml") if p.is_file()):
        relative = compose.relative_to(root).as_posix()
        for number, reference in compose_image_references(compose.read_text(encoding="utf-8", errors="replace")):
            repository, tag = split_image_reference(reference)
            if is_postgres_repository(repository):
                references.append((f"{relative}:{number}", reference, tag))

    tests_dir = root / "tests"
    if tests_dir.exists():
        for source in sorted(p for p in tests_dir.rglob("*.cs") if not is_excluded(p, root)):
            relative = source.relative_to(root).as_posix()
            for line, reference, problem in csharp_postgres_image_references(source.read_text(encoding="utf-8", errors="replace")):
                location = f"{relative}:{line}"
                if problem:
                    problems.append(f"{relative}:{problem}")
                elif reference is not None:
                    repository, tag = split_image_reference(reference)
                    if not is_postgres_repository(repository):
                        problems.append(f"{location} uses '{reference}', which is not a postgres image reference")
                    else:
                        references.append((location, reference, tag))

    untagged = [f"{location} '{reference}'" for location, reference, tag in references if tag is None]
    untagged.extend(problems)
    if untagged:
        errors.append(f"PostgreSQL image references must use an explicit release tag: {'; '.join(untagged)}")
        print(f"ERROR: {errors[-1]}", file=sys.stderr)
        return None
    if not references:
        errors.append("no PostgreSQL container image pin found under tests/ or docker-compose*.yml")
        print(f"ERROR: {errors[-1]}", file=sys.stderr)
        return None

    by_tag: dict[str, list[str]] = {}
    for location, reference, tag in references:
        assert tag is not None
        by_tag.setdefault(tag, []).append(location)
    if len(by_tag) != 1:
        detail = "; ".join(
            f"postgres:{tag} at {', '.join(sorted(locations))}" for tag, locations in sorted(by_tag.items())
        )
        errors.append(f"PostgreSQL image pins diverge: {detail}")
        print(f"ERROR: {errors[-1]}", file=sys.stderr)
        return None
    tag, locations = next(iter(by_tag.items()))
    if POSTGRES_RELEASE.match(tag) is None:
        errors.append(
            f"PostgreSQL image 'postgres:{tag}' ({', '.join(sorted(set(locations)))}) must be an exact release tag such as 17.12"
        )
        print(f"ERROR: {errors[-1]}", file=sys.stderr)
        return None
    ok(f"PostgreSQL image pinned to postgres:{tag} everywhere it is referenced ({len(references)} references)")
    return tag


def verify_dockerfiles(root: Path, sdk_version: str | None, bun_version: str | None) -> None:
    # Only skip worktrees nested inside the scanned root (for example a main
    # checkout that contains sibling worktrees under .worktrees/). When the
    # scanned root is itself a linked worktree living under .worktrees/, its own
    # Dockerfiles are the real ones and must be inspected.
    dockerfiles = [
        p
        for p in root.rglob("Dockerfile*")
        if p.is_file() and not is_excluded(p, root) and ".worktrees" not in p.relative_to(root).parts
    ]
    if not dockerfiles:
        print("ok - no Dockerfiles present; base-image pin checks skipped")
        return
    unpinned: list[str] = []
    frontend_bun_tags: list[str] = []
    frontend_nginx_tags: list[str] = []
    api_sdk_tags: list[str] = []
    api_runtime_tags: list[str] = []
    for dockerfile in sorted(dockerfiles):
        relative = dockerfile.relative_to(root).as_posix()
        for number, raw_line in enumerate(dockerfile.read_text(encoding="utf-8").splitlines(), start=1):
            line = raw_line.strip()
            if not line.upper().startswith("FROM "):
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            reference = parts[1]
            if reference.startswith("--"):
                continue
            repository, tag = image_tag(reference)
            if tag is None or tag == "latest":
                unpinned.append(f"{relative}:{number} {reference}")
                continue
            if repository == "oven/bun" and relative == "src/frontend/Dockerfile":
                frontend_bun_tags.append(tag)
            elif repository == "nginx" and relative == "src/frontend/Dockerfile":
                frontend_nginx_tags.append(tag)
            elif repository == "mcr.microsoft.com/dotnet/sdk" and relative == "src/backend/Vertices.Api/Dockerfile":
                api_sdk_tags.append(tag)
            elif repository == "mcr.microsoft.com/dotnet/aspnet" and relative == "src/backend/Vertices.Api/Dockerfile":
                api_runtime_tags.append(tag)
            elif EXACT_RELEASE.match(tag) is None:
                unpinned.append(f"{relative}:{number} {reference} (not an exact version tag)")
    check(
        not unpinned,
        "Dockerfile base images use explicit version tags (no latest or floating tags)",
        f"unpinned Dockerfile base images: {', '.join(unpinned)}",
    )
    if sdk_version is not None and (root / "src/backend/Vertices.Api/Dockerfile").exists():
        check(
            api_sdk_tags and all(tag == sdk_version for tag in api_sdk_tags),
            f"API Dockerfile build SDK matches global.json ({sdk_version})",
            f"src/backend/Vertices.Api/Dockerfile: dotnet/sdk tag {api_sdk_tags} must match global.json {sdk_version}",
        )
        check(
            api_runtime_tags and all(EXACT_RELEASE.match(tag) is not None for tag in api_runtime_tags),
            f"API Dockerfile runtime image uses an exact tag ({', '.join(api_runtime_tags)})",
            f"src/backend/Vertices.Api/Dockerfile: dotnet/aspnet tag must be an exact version, got {api_runtime_tags}",
        )
    if bun_version is not None and (root / "src/frontend/Dockerfile").exists():
        check(
            frontend_bun_tags and all(tag == bun_version for tag in frontend_bun_tags),
            f"frontend Dockerfile build Bun matches .bun-version ({bun_version})",
            f"src/frontend/Dockerfile: oven/bun tag {frontend_bun_tags} must match .bun-version {bun_version}",
        )
        check(
            frontend_nginx_tags and all(EXACT_RELEASE.match(tag) is not None for tag in frontend_nginx_tags),
            f"frontend Dockerfile runtime nginx image uses an exact tag ({', '.join(frontend_nginx_tags)})",
            f"src/frontend/Dockerfile: nginx tag must be an exact version, got {frontend_nginx_tags}",
        )


def verify_workflow_runners(root: Path) -> None:
    """Require every workflow job to run on an explicitly versioned runner image.

    A floating ``ubuntu-latest`` label silently moves to a new Ubuntu release,
    which breaks tools pinned to the previous one (Playwright's browser install
    in particular). Pinning the image keeps CI on a release the pins support.
    """
    workflows_dir = root / ".github" / "workflows"
    if not workflows_dir.is_dir():
        print("ok - no GitHub workflows present; runner pin checks skipped")
        return
    entries: list[tuple[str, str]] = []
    for workflow in sorted(workflows_dir.glob("*.y*ml")):
        relative = workflow.relative_to(root).as_posix()
        for number, raw_line in enumerate(workflow.read_text(encoding="utf-8").splitlines(), start=1):
            line = raw_line.split("#", 1)[0].rstrip()
            match = RUNS_ON.match(line)
            if match is not None:
                entries.append((f"{relative}:{number}", match.group(1)))
    if not entries:
        print("ok - no workflow runs-on entries found; runner pin checks skipped")
        return
    unpinned = [f"{where} runs-on: {value}" for where, value in entries if PINNED_UBUNTU_RUNNER.match(value) is None]
    check(
        not unpinned,
        f"every workflow runner is a pinned Ubuntu image ({len(entries)} runs-on entries)",
        f"workflow runners must use an explicit image such as ubuntu-24.04, not a floating label: {'; '.join(unpinned)}",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed-dotnet", help="installed .NET SDK version reported by dotnet --version")
    parser.add_argument("--installed-bun", help="installed Bun version reported by bun --version")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[2]
    print(f"Checking dependency and version pins in {root}")

    sdk_version = verify_sdk(root)
    bun_version = verify_bun(root)
    verify_frontend(root, bun_version)
    verify_dotnet_tools(root)
    verify_backend_projects(root, sdk_version)
    verify_postgres_image(root)
    verify_dockerfiles(root, sdk_version, bun_version)
    verify_workflow_runners(root)

    if args.installed_dotnet is not None and sdk_version is not None:
        installed = args.installed_dotnet.strip()
        check(
            installed == sdk_version,
            f"installed .NET SDK {installed} matches global.json pin",
            f"installed .NET SDK {installed} does not match global.json pin {sdk_version}",
        )
    if args.installed_bun is not None and bun_version is not None:
        installed = args.installed_bun.strip()
        check(
            installed == bun_version,
            f"installed Bun {installed} matches .bun-version pin",
            f"installed Bun {installed} does not match .bun-version pin {bun_version}",
        )

    if errors:
        print(f"\nFAILED: {len(errors)} pin violation(s)", file=sys.stderr)
        return 1
    print("\nAll dependency and version pins are consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
