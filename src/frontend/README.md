# Vertices frontend

React, TypeScript, Vite and Bun single-page application for Vertices. See the root
[DOCS.md](../../DOCS.md) for the approved stack and architecture.

## Pins

- Bun `1.4.4` is pinned in [`.bun-version`](.bun-version) and `packageManager`.
- Node dependencies use exact versions in [`package.json`](package.json) and are locked in
  [`bun.lock`](bun.lock). Install with `bun install --frozen-lockfile`.
- TypeScript runs with `strict`, `noUncheckedIndexedAccess`, `verbatimModuleSyntax` and
  `erasableSyntaxOnly` (see [`tsconfig.json`](tsconfig.json)).

## Commands

Run from `src/frontend/`:

| Command                         | Purpose                                                     |
| ------------------------------- | ----------------------------------------------------------- |
| `bun install --frozen-lockfile` | Reproducible dependency install from the committed lockfile |
| `bun run dev`                   | Start Vite on `http://localhost:5173`                       |
| `bun run build`                 | Type-check and build static assets into `dist/`             |
| `bun run lint`                  | Run ESLint with zero warnings allowed                       |
| `bun run format:check`          | Verify Prettier formatting                                  |
| `bun run format`                | Apply Prettier formatting                                   |
| `bun run typecheck`             | Run `tsc --noEmit`                                          |
| `bun run test:unit`             | Run Vitest unit tests                                       |

## API access

The browser always calls relative `/api` URLs; client code holds no API hostnames, credentials
or environment variables. In development Vite proxies `/api` unchanged to
`http://127.0.0.1:5080` (the local API port). Server data fetching and caching use a single RTK
Query API slice (`src/app/api.ts`) registered in the Redux store (`src/app/store.ts`).

## Tests

Unit tests use Vitest in a Node environment (`src/**/*.test.{ts,tsx}`). Component tests in
Vitest Browser Mode and Playwright end-to-end tests are added by their own tickets; this
scaffold ships no browser harness.
