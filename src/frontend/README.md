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

export function HealthCheckButton() {
  const [isFetching, setIsFetching] = useState(false);
  const [status, setStatus] = useState<string | null>(null);

  // The health feature owns the request and result mapping; Button only triggers it.
  function checkHealth() {
    setIsFetching(true);
    setStatus(null);
    void fetch('/api/health')
      .then((response) => {
        setStatus(response.ok ? 'System health: healthy' : 'System health: degraded');
      })
      .catch(() => {
        setStatus('Could not reach the API. Try again.');
      })
      .finally(() => {
        setIsFetching(false);
      });
  }

  return (
    <div>
      <Button onClick={checkHealth} disabled={isFetching}>
        Check System Health
      </Button>
      {isFetching ? <p>Checking system health…</p> : null}
      {status ? <p>{status}</p> : null}
    </div>
  );
}
```

The example inlines the fetch to keep it self-contained; in the app the request and caching go
through the RTK Query API slice (`src/app/api.ts`) described above. `Button` is independent of how
`checkHealth` is implemented.

Opt into another native type explicitly when needed:

```tsx
<Button type="submit">Save</Button>
```

## Tests

Unit tests use Vitest in a Node environment (`src/**/*.test.{ts,tsx}`). Component tests in
Vitest Browser Mode and Playwright end-to-end tests are added by their own tickets; this
scaffold ships no browser harness.
