import { configureStore } from '@reduxjs/toolkit';
import { QueryStatus } from '@reduxjs/toolkit/query';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { api } from './api';
import {
  HEALTH_ERROR,
  HEALTH_REQUEST_TIMEOUT_MS,
  healthCheckMessage,
  type HealthCheckResult,
} from '../features/health/health';

const HEALTHY_BODY = '{"backend":"healthy","database":"healthy"}';
const DEGRADED_BODY = '{"backend":"healthy","database":"unhealthy"}';

type FetchImpl = (input: RequestInfo | URL, init?: RequestInit) => Promise<Response>;

function createTestStore() {
  return configureStore({
    reducer: { [api.reducerPath]: api.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(api.middleware),
  });
}

function stubFetch(impl: FetchImpl) {
  const fetchMock = vi.fn(impl);
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

/** Never settles on its own; rejects like a real fetch once the signal aborts. */
function stallUntilAborted(signal: AbortSignal | null | undefined): Promise<never> {
  return new Promise<never>((_resolve, reject) => {
    const abort = () => {
      reject(new DOMException('Aborted', 'AbortError'));
    };
    if (signal?.aborted) {
      abort();
      return;
    }
    signal?.addEventListener('abort', abort, { once: true });
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe('health RTK Query endpoint', () => {
  it('requests the relative /api/health URL and maps a 200 healthy response', async () => {
    const fetchMock = stubFetch(() =>
      Promise.resolve(
        new Response(HEALTHY_BODY, {
          status: 200,
          headers: { 'content-type': 'application/json' },
        }),
      ),
    );
    const store = createTestStore();

    const pending = store.dispatch(api.endpoints.getHealth.initiate(undefined));
    const result = await pending;

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const firstCall = fetchMock.mock.calls[0];
    expect(firstCall?.[0]).toBe('/api/health');
    expect(firstCall?.[1]?.signal).toBeInstanceOf(AbortSignal);
    expect(result.isError).toBe(false);
    expect(result.data).toEqual({ kind: 'healthy' });
    pending.unsubscribe();
  });

  it('maps the documented 503 JSON response to degraded instead of an exception', async () => {
    const fetchMock = stubFetch(() =>
      Promise.resolve(
        new Response(DEGRADED_BODY, {
          status: 503,
          headers: { 'content-type': 'application/json' },
        }),
      ),
    );
    const store = createTestStore();

    const pending = store.dispatch(api.endpoints.getHealth.initiate(undefined));
    const result = await pending;

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(result.isError).toBe(false);
    expect(result.data).toEqual({ kind: 'degraded' });
    pending.unsubscribe();
  });

  it('maps a non-JSON proxy error to a retryable error without raw diagnostics', async () => {
    const proxyBody = 'Error occurred while trying to proxy: localhost:5173/api/health';
    const fetchMock = stubFetch(() =>
      Promise.resolve(
        new Response(proxyBody, { status: 502, headers: { 'content-type': 'text/plain' } }),
      ),
    );
    const store = createTestStore();

    const pending = store.dispatch(api.endpoints.getHealth.initiate(undefined));
    const result = await pending;

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(result.data).toEqual(HEALTH_ERROR);
    const data = result.data as HealthCheckResult;
    expect(healthCheckMessage(data)).not.toContain('proxy');
    pending.unsubscribe();
  });

  it('maps a network failure to the same error state without raw diagnostics', async () => {
    const fetchMock = stubFetch(() => Promise.reject(new TypeError('Failed to fetch')));
    const store = createTestStore();

    const pending = store.dispatch(api.endpoints.getHealth.initiate(undefined));
    const result = await pending;

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(result.data).toEqual(HEALTH_ERROR);
    expect(JSON.stringify(result)).not.toContain('Failed to fetch');
    pending.unsubscribe();
  });

  it('reports pending without an outcome, then re-checks freshly after a result', async () => {
    let callCount = 0;
    let resolveFirst: ((response: Response) => void) | undefined;
    const fetchMock = stubFetch(() => {
      callCount += 1;
      if (callCount === 1) {
        return new Promise<Response>((resolve) => {
          resolveFirst = resolve;
        });
      }
      return Promise.resolve(
        new Response(DEGRADED_BODY, {
          status: 503,
          headers: { 'content-type': 'application/json' },
        }),
      );
    });
    const store = createTestStore();
    const selectHealth = () => api.endpoints.getHealth.select(undefined)(store.getState());

    const firstPending = store.dispatch(
      api.endpoints.getHealth.initiate(undefined, { subscribe: true, forceRefetch: true }),
    );

    // While the first request is pending: one request in flight, no outcome yet.
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(selectHealth().status).toBe(QueryStatus.pending);
    expect(selectHealth().data).toBeUndefined();

    expect(resolveFirst).toBeDefined();
    resolveFirst?.(
      new Response(HEALTHY_BODY, { status: 200, headers: { 'content-type': 'application/json' } }),
    );
    await firstPending;
    expect(selectHealth().status).toBe(QueryStatus.fulfilled);
    expect(selectHealth().data).toEqual({ kind: 'healthy' });

    // A second fresh check issues a new request and replaces the outcome.
    const second = store.dispatch(
      api.endpoints.getHealth.initiate(undefined, { subscribe: true, forceRefetch: true }),
    );
    await second;
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(selectHealth().status).toBe(QueryStatus.fulfilled);
    expect(selectHealth().data).toEqual({ kind: 'degraded' });

    firstPending.unsubscribe();
    second.unsubscribe();
  });

  it('turns a stalled request into the retryable error once the deadline elapses', async () => {
    vi.useFakeTimers();
    try {
      const fetchMock = stubFetch((_input, init) => stallUntilAborted(init?.signal));
      const store = createTestStore();

      const pending = store.dispatch(api.endpoints.getHealth.initiate(undefined));
      expect(fetchMock).toHaveBeenCalledTimes(1);

      await vi.advanceTimersByTimeAsync(HEALTH_REQUEST_TIMEOUT_MS - 1);
      const signal = fetchMock.mock.calls[0]?.[1]?.signal;
      expect(signal?.aborted).toBe(false);

      await vi.advanceTimersByTimeAsync(1);
      const result = await pending;

      expect(signal?.aborted).toBe(true);
      expect(result.data).toEqual(HEALTH_ERROR);
      pending.unsubscribe();
    } finally {
      vi.useRealTimers();
    }
  });

  it('keeps the deadline armed while the response body has not been read yet', async () => {
    vi.useFakeTimers();
    try {
      // Headers arrive at once, but the body never completes on its own.
      const fetchMock = stubFetch((_input, init) =>
        Promise.resolve({
          status: 200,
          text: () => stallUntilAborted(init?.signal),
        } as unknown as Response),
      );
      const store = createTestStore();

      const pending = store.dispatch(api.endpoints.getHealth.initiate(undefined));
      expect(fetchMock).toHaveBeenCalledTimes(1);

      await vi.advanceTimersByTimeAsync(HEALTH_REQUEST_TIMEOUT_MS);
      const result = await pending;

      expect(result.data).toEqual(HEALTH_ERROR);
      pending.unsubscribe();
    } finally {
      vi.useRealTimers();
    }
  });

  it('still aborts the in-flight request when the caller cancels the subscription', async () => {
    const fetchMock = stubFetch((_input, init) => stallUntilAborted(init?.signal));
    const store = createTestStore();

    const pending = store.dispatch(api.endpoints.getHealth.initiate(undefined));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const signal = fetchMock.mock.calls[0]?.[1]?.signal;
    expect(signal?.aborted).toBe(false);

    pending.abort();

    expect(signal?.aborted).toBe(true);
    await pending;
    pending.unsubscribe();
  });
});
