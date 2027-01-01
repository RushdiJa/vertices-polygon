# syntax=docker/dockerfile:1
# Builds the static SPA with the pinned Bun version and serves it from nginx,
# which also proxies /api unchanged to the separate API service.

FROM oven/bun:1.4.4 AS build
WORKDIR /src

COPY src/frontend/package.json src/frontend/bun.lock src/frontend/.bun-version ./
RUN bun install --frozen-lockfile

COPY src/frontend/ ./
RUN bun run build

FROM nginx:1.29.8-alpine AS runtime
COPY src/frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/dist /usr/share/nginx/html
