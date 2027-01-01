#!/bin/sh
# Applies the bundled EF Core migrations as an explicit, logged startup step.
# If migrations fail the container exits nonzero before the API process starts.
set -eu

echo "entrypoint: applying EF Core migrations..."
if /app/efbundle; then
  echo "entrypoint: migrations applied."
else
  status=$?
  echo "entrypoint: migration step failed with exit code ${status}; API will not start." >&2
  exit "${status}"
fi

echo "entrypoint: starting Vertices API."
exec dotnet /app/Vertices.Api.dll
