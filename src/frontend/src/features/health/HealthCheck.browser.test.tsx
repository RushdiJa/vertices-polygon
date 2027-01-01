import { configureStore } from '@reduxjs/toolkit';
import { createRoot, type Root } from 'react-dom/client';
import { Provider } from 'react-redux';
import { page } from 'vitest/browser';
import { afterEach, expect, test, vi } from 'vitest';
import { api } from '../../app/api';
import { HealthCheck } from './HealthCheck';

const HEALTHY_BODY = '{"backend":"healthy","database":"healthy"}';
const DEGRADED_BODY = '{"backend":"healthy","database":"unhealthy"}';
const HEALTHY_MESSAGE = 'System health: healthy. The backend and database are healthy.';
const DEGRADED_MESSAGE =
  'System health: degraded. The backend is healthy, but the database is unhealthy.';
const UNAVAILABLE_MESSAGE =
  'System health: unavailable. The health check could not be completed. Please try again.';
const LOADING_MESSAGE = 'Checking system health…';

const host = document.createElement('div');
document.body.append(host);
let root: Root | null = null;

afterEach(() => {
  root?.unmount();
  root = null;
  vi.unstubAllGlobals();
});

function renderHealthCheck() {
  const store = configureStore({
    reducer: { [api.reducerPath]: api.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(api.middleware),
  });

  root = createRoot(host);
  root.render(
    <Provider store={store}>
      <HealthCheck />
    </Provider>,
  );
}

interface PendingRequest {
  resolve: (response: Response) => void;
}

/**
 * Stubs fetch with responses the test releases by hand, so the loading state of
 * an in-flight request can be observed before its outcome is known.
 */
function stubGatedFetch() {
  const pending: PendingRequest[] = [];
  const fetchMock = vi.fn((_input: RequestInfo | URL, init?: RequestInit) => {
    return new Promise<Response>((resolve, reject) => {
      pending.push({ resolve });
      init?.signal?.addEventListener(
        'abort',
        () => {
          reject(new DOMException('Aborted', 'AbortError'));
        },
        { once: true },
      );
    });
  });
  vi.stubGlobal('fetch', fetchMock);
  return { fetchMock, pending };
}

function jsonResponse(body: string, status: number) {
  return new Response(body, { status, headers: { 'content-type': 'application/json' } });
}

test('a click disables the button, shows loading, then the resolved healthy result', async () => {
  const { fetchMock, pending } = stubGatedFetch();
  renderHealthCheck();

  const button = page.getByRole('button', { name: 'Check System Health' });
  const status = page.getByRole('status');

  await button.click();

  await expect.element(button).toBeDisabled();
  await expect.element(status).toHaveTextContent(LOADING_MESSAGE);
  expect(fetchMock).toHaveBeenCalledTimes(1);
  expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/health');

  pending[0]?.resolve(jsonResponse(HEALTHY_BODY, 200));

  await expect.element(status).toHaveTextContent(HEALTHY_MESSAGE);
  await expect.element(button).toBeEnabled();
  expect(fetchMock).toHaveBeenCalledTimes(1);
});

test('a second click starts a fresh request and clears the previous result while loading', async () => {
  const { fetchMock, pending } = stubGatedFetch();
  renderHealthCheck();

  const button = page.getByRole('button', { name: 'Check System Health' });
  const status = page.getByRole('status');

  await button.click();
  pending[0]?.resolve(jsonResponse(HEALTHY_BODY, 200));
  await expect.element(status).toHaveTextContent(HEALTHY_MESSAGE);

  await button.click();

  await expect.element(button).toBeDisabled();
  await expect.element(status).toHaveTextContent(LOADING_MESSAGE);
  await expect.element(status).not.toHaveTextContent(HEALTHY_MESSAGE);
  expect(fetchMock).toHaveBeenCalledTimes(2);

  pending[1]?.resolve(jsonResponse(DEGRADED_BODY, 503));

  await expect.element(status).toHaveTextContent(DEGRADED_MESSAGE);
  await expect.element(button).toBeEnabled();
});

test('a failed request shows the error state and re-enables the button', async () => {
  const fetchMock = vi.fn(() => Promise.reject(new TypeError('Failed to fetch')));
  vi.stubGlobal('fetch', fetchMock);
  renderHealthCheck();

  const button = page.getByRole('button', { name: 'Check System Health' });
  const status = page.getByRole('status');

  await button.click();

  await expect.element(status).toHaveTextContent(UNAVAILABLE_MESSAGE);
  await expect.element(button).toBeEnabled();
  expect(fetchMock).toHaveBeenCalledTimes(1);
});
