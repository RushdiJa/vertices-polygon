#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
dotnet restore "$root/tests/Vertices.ArchitectureTests/Vertices.ArchitectureTests.csproj" --locked-mode
dotnet restore "$root/tests/Vertices.IntegrationTests/Vertices.IntegrationTests.csproj" --locked-mode
dotnet test "$root/tests/Vertices.ArchitectureTests/Vertices.ArchitectureTests.csproj" --no-restore
dotnet test "$root/tests/Vertices.IntegrationTests/Vertices.IntegrationTests.csproj" --no-restore
