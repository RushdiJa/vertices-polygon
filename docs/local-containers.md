# Local containers

Local, development-only Docker Compose stack for Vertices. It is not a production
deployment: there is no TLS, no RabbitMQ, and the only published host port is the
loopback frontend proxy.

## Services and pins

| Service | Image or build | Notes |
| --- | --- | --- |
| `db` | `postgres:17.12` | Persistent named volume `postgres-data`; `pg_isready` healthcheck; no host port by default. |
| `api` | `src/backend/Vertices.Api/Dockerfile` | Builds with `mcr.microsoft.com/dotnet/sdk:10.0.404`, runs as non-root on `mcr.microsoft.com/dotnet/aspnet:10.0.15`, listens on internal HTTP `:8080`; no host port. |
| `frontend` | `src/frontend/Dockerfile` | Builds the SPA with `oven/bun:1.4.4` and serves it from `nginx:1.29.8-alpine`; publishes `127.0.0.1:3000` and proxies `/api` unchanged to `api:8080`. |

The SPA calls relative `/api` URLs, so the browser only talks to the frontend proxy.
`/api` requests are always proxied to the API and never fall back to the SPA HTML,
even when the API is down.

## Setup and start

Copy the example configuration once. It contains a development-only placeholder
password; `.env` is ignored by Git and must never hold real credentials.

```sh
cp .env.example .env
```

Start the stack with one command:

```sh
docker compose up --build --abort-on-container-failure
```

Open <http://localhost:3000> and use **Check System Health**.

## Migration step

The API container entrypoint runs the bundled EF Core migration executable
(`/app/efbundle`) as an explicit, logged startup step before starting the API:

```text
entrypoint: applying EF Core migrations...
entrypoint: migrations applied.
entrypoint: starting Vertices API.
```

If the migration step fails, the entrypoint logs that migrations failed and exits
nonzero before the API starts; `--abort-on-container-failure` stops the stack.
The migration bundle is built from the committed migration files during the image
build, so no .NET SDK is present at run time.

## Host-side health check

Wait for startup with bounded retries. Only connection failures and proxy `502`
responses are retried; a successful HTTP response with an unexpected status or body
fails the check.

```sh
for attempt in $(seq 1 60); do
  if body=$(curl -fsS http://localhost:3000/api/health 2>/dev/null); then
    break
  fi
  sleep 2
done
printf '%s\n' "$body"
```

Healthy response: HTTP `200`, `application/json`, `Cache-Control: no-store`, body
`{"backend":"healthy","database":"healthy"}`.

## Failure checks

Stop PostgreSQL, check degraded health, then restore it:

```sh
docker compose stop db
curl -isS http://localhost:3000/api/health   # HTTP 503, {"backend":"healthy","database":"unhealthy"}
docker compose start db
```

Data and the EF migration history persist in the `postgres-data` volume across
`docker compose stop db`, `docker compose start db`, and `docker compose down`.

Stop the API and check the proxy error (never SPA HTML):

```sh
docker compose stop api
curl -isS http://localhost:3000/api/health   # HTTP 502 proxy error, not HTML
curl -isS http://localhost:3000/             # SPA still served
docker compose start api
```

Migration failure is visible and stops startup before the API process runs, for
example with an unreachable database:

```sh
docker compose run --rm --no-deps \
  -e ConnectionStrings__Vertices="Host=db;Port=1;Database=vertices;Username=vertices;Pwd=unreachable" api
```

## Host development database

The optional override publishes only the database on loopback `127.0.0.1:5433` for
host-side development. Host migration, API and Vite steps are in the root README.

```sh
docker compose -f docker-compose.yml -f docker-compose.host.yml up -d db
```

## Lifecycle

- Stop and keep data: `docker compose down`
- Delete local data as well (destructive): `docker compose down -v`
- Rebuild after code or dependency changes: `docker compose up --build --abort-on-container-failure`
