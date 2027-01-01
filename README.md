# vertices-polygon

An open-source AI-powered tool for creating, testing, and publishing competitive programming problems on Polygon.

See [DOCS.md](DOCS.md) for the product scope, architecture, and approved technology stack.

## Repository layout

| Path | Contents |
| --- | --- |
| `src/backend/Vertices.sln` | ASP.NET Core solution: `Vertices.Api`, `Vertices.Application`, `Vertices.Domain`, and `Vertices.Infrastructure` |
| `src/backend/Vertices.Infrastructure/Persistence/Migrations/` | Version-controlled Entity Framework Core migrations |
| `src/frontend/` | React, TypeScript, Vite, and Bun single-page application |
| `tests/Vertices.IntegrationTests/` | WebApplicationFactory and Testcontainers PostgreSQL integration tests |
| `docker-compose.yml` | Local Compose services: `frontend`, `api`, and persistent `db` |
| `docker-compose.host.yml` | Opt-in override publishing PostgreSQL on `127.0.0.1:5433` for host development |
| `docs/local-containers.md` | Container details, the logged migration step, and failure checks |

## Prerequisites

Install the pinned toolchain:

| Tool | Required version | Pin |
| --- | --- | --- |
| .NET SDK | `10.0.404` | `global.json` (`rollForward: disable`) |
| EF Core tools (`dotnet-ef`) | `10.0.16` | `.config/dotnet-tools.json` |
| Bun | `1.4.4` | `src/frontend/.bun-version` and `packageManager` |
| Docker Engine with Compose plugin | Docker 29.10.2 and Compose v5.8.1 verified | required for Compose, the host database, and integration tests |

The pinned database release is `postgres:17.12`; Compose and the integration tests use the same image, so no host PostgreSQL installation is required. Backend packages are pinned in project files and committed `packages.lock.json` files (EF Core `10.0.16`, `Npgsql.EntityFrameworkCore.PostgreSQL` `10.0.4`); frontend packages are pinned in `src/frontend/package.json` and `src/frontend/bun.lock`.

No real credentials are needed for local development. Every password used below is a development-only placeholder, and `.env` and `appsettings.Development.json` are ignored by Git. Never commit real secrets.

## Quick start with Docker Compose

From the repository root, copy the example configuration and start the stack:

```sh
cp .env.example .env
docker compose up --build --abort-on-container-failure
```

The API container entrypoint applies the bundled EF Core migrations as an explicit, logged startup step and only then starts the API. Wait for the log lines `entrypoint: migrations applied.` and `entrypoint: starting Vertices API.`, then open <http://localhost:3000> and click **Check System Health**. Only the frontend proxy is published, on loopback port `3000`; the API and PostgreSQL have no host ports in this mode.

Check the same-origin health endpoint from the host:

```sh
curl -i http://localhost:3000/api/health
```

Expected healthy response: HTTP `200`, `Content-Type: application/json`, `Cache-Control: no-store`, body:

```json
{"backend":"healthy","database":"healthy"}
```

Stop the stack with `Ctrl+C` (or `docker compose down` from another terminal; `docker compose down -v` also deletes the `postgres-data` volume). See [docs/local-containers.md](docs/local-containers.md) for the container pins, migration step, and failure checks.

## Host development

Use this mode to run the API and Vite dev server on the host while PostgreSQL runs in Compose.

### 1. Start PostgreSQL

From the repository root:

```sh
cp .env.example .env
docker compose -f docker-compose.yml -f docker-compose.host.yml up -d db
```

This publishes PostgreSQL only on loopback `127.0.0.1:5433` and keeps data in the `postgres-data` volume. The database user and database name are `vertices`, and the password is the development-only `POSTGRES_PASSWORD` from `.env`.

### 2. Configure the backend connection string

```sh
cp src/backend/Vertices.Api/appsettings.Development.json.example \
  src/backend/Vertices.Api/appsettings.Development.json
```

The copied file is ignored by Git. It configures `ConnectionStrings:Vertices` for `127.0.0.1:5433` as user `vertices`. Set its `Password=` to match `POSTGRES_PASSWORD` in `.env` — `vertices_dev_only_password` for the checked-in `.env.example` — or export `ConnectionStrings__Vertices` instead. Host development and the `db` service must share the same development-only password.

### 3. Apply migrations and start the API

From the repository root:

```sh
dotnet tool restore
dotnet restore src/backend/Vertices.sln --locked-mode
dotnet ef database update \
  --project src/backend/Vertices.Infrastructure \
  --startup-project src/backend/Vertices.Api
dotnet run --project src/backend/Vertices.Api --no-build
```

The API listens on <http://localhost:5080> with `ASPNETCORE_ENVIRONMENT=Development` from `src/backend/Vertices.Api/Properties/launchSettings.json`. On a brand-new database, the first migration application logs a failed query against the not-yet-created `__EFMigrationsHistory` table before applying `20270101025345_InitialCreate`; that first-run log is normal.

Check the API from another terminal:

```sh
curl -i http://localhost:5080/api/health
```

Expected: HTTP `200`, `Content-Type: application/json`, `Cache-Control: no-store`, body `{"backend":"healthy","database":"healthy"}`.

In Development, the OpenAPI document is available:

```sh
curl -s http://localhost:5080/openapi/v1.json
```

### 4. Start the frontend

In another terminal:

```sh
cd src/frontend
bun install --frozen-lockfile
bun run dev
```

Open <http://localhost:5173> and click **Check System Health**. Vite proxies relative `/api` requests unchanged to `http://127.0.0.1:5080`, so the browser needs no API hostname or environment variable. Verify the proxy path with:

```sh
curl -i http://localhost:5173/api/health
```

Expected: the same `200` JSON response as above.

To stop host development, stop the API and Vite with `Ctrl+C`, then remove the host database container with `docker compose -f docker-compose.yml -f docker-compose.host.yml down` (`docker compose -f docker-compose.yml -f docker-compose.host.yml down -v` also deletes the local data volume).

## Health endpoint contract

`GET /api/health` is anonymous and returns `application/json` with `Cache-Control: no-store`:

| Condition | HTTP status | Body |
| --- | --- | --- |
| API running and PostgreSQL readiness probe succeeds | `200` | `{"backend":"healthy","database":"healthy"}` |
| API running and PostgreSQL is unreachable or fails readiness | `503` | `{"backend":"healthy","database":"unhealthy"}` |
| API not reachable | no response | proxy/network error; `/api` routes never return SPA HTML, and the UI shows a retryable request error |

The readiness check opens the configured EF connection and executes a real `SELECT 1` with a 3-second deadline; responses never contain raw exceptions, connection details, or credentials. The frontend validates the response at runtime and shows healthy (`200`), degraded (`503`), or a static retryable error for any other status, invalid or mismatched JSON, or network/proxy failure. **Check System Health** is disabled while a request is in flight.

The machine-readable OpenAPI document at `/openapi/v1.json` documents both responses and the required `backend` and `database` string properties. It is enabled only in `Development` and the explicitly configured integration-test host; it returns `404` in Production and is not published through the Compose frontend proxy, which answers unknown paths with the SPA `index.html` instead.

## Database migrations

- EF Core context: `src/backend/Vertices.Infrastructure/Persistence/VerticesDbContext.cs`. Migrations and model snapshot: `src/backend/Vertices.Infrastructure/Persistence/Migrations/`.
- Current migration: `20270101025345_InitialCreate`. With no product entities yet, it establishes only the `__EFMigrationsHistory` table.
- Configuration key: `ConnectionStrings:Vertices`; environment override: `ConnectionStrings__Vertices`. Both the API and `dotnet ef` fail fast with an error naming that key when it is missing.
- The API host never applies migrations or calls `EnsureCreated` at startup. Host development applies migrations explicitly with the command below; Compose applies the bundled migrations as a logged entrypoint step before starting the API.

Apply pending migrations from the repository root (the database must be running and configured as in host development):

```sh
dotnet ef database update \
  --project src/backend/Vertices.Infrastructure \
  --startup-project src/backend/Vertices.Api
```

List migrations and their status:

```sh
dotnet ef migrations list \
  --project src/backend/Vertices.Infrastructure \
  --startup-project src/backend/Vertices.Api
```

On a freshly updated database this prints `20270101025345_InitialCreate` with no suffix, meaning applied. Before the first `database update` on an empty database it prints `20270101025345_InitialCreate (Pending)` after logging that `__EFMigrationsHistory` does not exist yet; that first-run log is normal.

Add a migration after changing the EF model:

```sh
dotnet ef migrations add <MigrationName> \
  --project src/backend/Vertices.Infrastructure \
  --startup-project src/backend/Vertices.Api \
  --output-dir Persistence/Migrations
```

Commit the generated migration, designer, and snapshot files. EF Core writes them with a UTF-8 BOM, which `.editorconfig` preserves for `**/Persistence/Migrations/*.cs`.

## Local checks

Run these from a clean checkout. No real credentials or `appsettings.Development.json` are required. The backend integration tests require Docker because they start isolated `postgres:17.12` containers.

Backend, from the repository root:

```sh
dotnet tool restore
dotnet restore src/backend/Vertices.sln --locked-mode
dotnet build src/backend/Vertices.sln --no-restore
dotnet format src/backend/Vertices.sln --verify-no-changes
dotnet test src/backend/Vertices.sln --no-build
```

`dotnet test` runs `tests/Vertices.IntegrationTests/` — live `GET /api/health` `200` and real database-outage `503` responses, live responses checked against `/openapi/v1.json` (status codes, required properties, and JSON types), and Production non-exposure of OpenAPI — and `tests/Vertices.ArchitectureTests/`, which enforces the Clean Architecture project-reference rules and Domain independence from infrastructure frameworks such as EF Core.

Frontend, from `src/frontend`:

```sh
bun install --frozen-lockfile
bun run lint
bun run format:check
bun run typecheck
bun run test:unit
bunx playwright install chromium
bun run test:browser
bun run build
```

`test:unit` runs the Vitest unit and component tests. `test:browser` runs the Vitest Browser Mode tests in headless Chromium through the pinned Playwright; install the browser once with `bunx playwright install chromium` (`bunx playwright install --with-deps chromium` on a fresh Linux host that is missing system libraries). The browser suite exercises the native button behavior and health UI in a real browser.

See [src/frontend/README.md](src/frontend/README.md) for the frontend pins, scripts, and API access details.
