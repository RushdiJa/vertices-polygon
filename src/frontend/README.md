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
| `bun run test:browser`          | Run Vitest Browser Mode component tests in Chromium         |

## API access

The browser always calls relative `/api` URLs; client code holds no API hostnames, credentials
or environment variables. In development Vite proxies `/api` unchanged to
`http://127.0.0.1:5080` (the local API port). Server data fetching and caching use a single RTK
Query API slice (`src/app/api.ts`) registered in the Redux store (`src/app/store.ts`).

## Components

### Button

`Button` (`src/components/Button.tsx`) is an unstyled wrapper around a single native `<button>`.
`ButtonProps` is `ComponentPropsWithoutRef<'button'>`: pass any native button prop (`children`,
`onClick`, `disabled`, `className`, `name`, `value`, `aria-label`, `data-*`, ...) and it is
forwarded to that one `<button>`. It adds no styling, variant, loading or networking behavior of
its own.

- `type` defaults to `"button"`, so a Button inside a form never submits it by accident; pass
  `type="submit"` or `type="reset"` explicitly when needed.
- Give the button a meaningful label through its children or `aria-label`; the component adds no
  label of its own.
- Use the native `disabled` prop to suppress clicks while a request is pending. The caller owns
  the request state and shows loading status outside the Button.

Health-style usage with `onClick` and `disabled={isFetching}`:

```tsx
import { useState } from 'react';
import { Button } from './components/Button';
import {
  HEALTH_ERROR,
  healthCheckMessage,
  mapHealthResponse,
  type HealthCheckResult,
} from './features/health/health';

export function HealthCheckButton() {
  const [isFetching, setIsFetching] = useState(false);
  const [outcome, setOutcome] = useState<HealthCheckResult | null>(null);

  // The health feature owns the request and result mapping; Button only triggers it.
  function checkHealth() {
    setIsFetching(true);
    setOutcome(null);
    void (async () => {
      let result: HealthCheckResult;
      try {
        const response = await fetch('/api/health');
        result = mapHealthResponse(response.status, await response.text());
      } catch {
        // Network failure.
        result = HEALTH_ERROR;
      }
      setOutcome(result);
      setIsFetching(false);
    })();
  }

  return (
    <div>
      <Button onClick={checkHealth} disabled={isFetching}>
        Check System Health
      </Button>
      {isFetching ? <p>Checking system health…</p> : null}
      {outcome ? <p>{healthCheckMessage(outcome)}</p> : null}
    </div>
  );
}
```

The example inlines the request to stay self-contained, but it maps the status and raw body with
`mapHealthResponse`, so only `200` with a healthy JSON body is reported as healthy, only `503` with
the degraded JSON body is reported as degraded, and proxy failures (such as a `502` text body or a
`200` SPA HTML page) stay a retryable error instead of being reported as a result. In the app the
same request and caching go through the RTK Query API slice (`src/app/api.ts`), as
`src/features/health/HealthCheck.tsx` shows. The API slice also bounds each check with the
`HEALTH_REQUEST_TIMEOUT_MS` deadline, covering the request and the response body, so a stalled API
or proxy turns into the retryable error instead of keeping the button disabled. `Button` is
independent of how `checkHealth` is implemented.

Opt into another native type explicitly when needed:

```tsx
<Button type="submit">Save</Button>
```

## Tests

Unit tests use Vitest in a Node environment (`src/**/*.test.{ts,tsx}`) and run with
`bun run test:unit`. Component tests that need real browser behavior use Vitest Browser Mode with
Playwright's Chromium (`src/**/*.browser.test.tsx`, configured in
[`vitest.browser.config.ts`](vitest.browser.config.ts)) and run with `bun run test:browser`. Install
the browser once before the first browser run:

```sh
bunx playwright install --with-deps chromium
```

Both suites run in CI (`.github/workflows/ci.yml`), which installs Chromium with the same command.
Playwright Test end-to-end tests start with the first critical user-facing flow; no Playwright Test
suite exists yet.
