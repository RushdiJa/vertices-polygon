import { createApi, fetchBaseQuery } from '@reduxjs/toolkit/query/react';
import {
  HEALTH_ENDPOINT,
  HEALTH_ERROR,
  HEALTH_REQUEST_TIMEOUT_MS,
  mapHealthResponse,
  type HealthCheckResult,
} from '../features/health/health';

// Relative base URL: requests stay on the current origin and the Vite dev
// server (or the Compose frontend proxy) forwards /api to the backend.
export const api = createApi({
  reducerPath: 'api',
  baseQuery: fetchBaseQuery({ baseUrl: '/' }),
  endpoints: (builder) => ({
    getHealth: builder.query<HealthCheckResult, undefined>({
      // The health contract needs the raw HTTP status and response body: a
      // valid JSON 503 is a degraded result while non-JSON proxy errors (HTML
      // or plain text) must become a request error. A relative fetch keeps the
      // call on the SPA origin, and all failures map to the same static error
      // state without exposing raw diagnostics.
      async queryFn(_arg, { signal }) {
        // The deadline stays armed until the response body has been read, so a
        // stalled request or an incomplete body becomes the retryable error
        // state instead of leaving the button disabled forever. The RTK
        // cancellation signal is combined with it, so caller cancellation
        // (unsubscribe/abort) still aborts the in-flight fetch.
        const deadline = new AbortController();
        const timer = setTimeout(() => {
          deadline.abort();
        }, HEALTH_REQUEST_TIMEOUT_MS);
        try {
          const response = await fetch(HEALTH_ENDPOINT, {
            signal: AbortSignal.any([signal, deadline.signal]),
          });
          const bodyText = await response.text();
          return { data: mapHealthResponse(response.status, bodyText) };
        } catch {
          return { data: HEALTH_ERROR };
        } finally {
          clearTimeout(timer);
        }
      },
    }),
  }),
});

export const { useLazyGetHealthQuery } = api;
