// Relative endpoint: the SPA origin (Vite dev proxy or the Compose frontend
// proxy) forwards /api to the API, so no browser-facing URL configuration or
// credentials exist in frontend code.
export const HEALTH_ENDPOINT = '/api/health';

/**
 * Application deadline for one health check, covering both the request and
 * reading the response body. A stalled API or proxy must not keep the UI
 * disabled indefinitely: the check fails with the static error state instead.
 */
export const HEALTH_REQUEST_TIMEOUT_MS = 10_000;

/**
 * Hand-written mirror of the backend `HealthResponse` DTO. No generated SDK is
 * used; responses are validated at runtime before anything is displayed.
 */
export interface HealthResponseDto {
  backend: string;
  database: string;
}

export type HealthCheckResult = { kind: 'healthy' } | { kind: 'degraded' } | { kind: 'error' };

export const HEALTH_ERROR: HealthCheckResult = { kind: 'error' };

export const HEALTH_CHECK_LOADING_MESSAGE = 'Checking system health…';

const HEALTHY_MESSAGE = 'System health: healthy. The backend and database are healthy.';
const DEGRADED_MESSAGE =
  'System health: degraded. The backend is healthy, but the database is unhealthy.';
const ERROR_MESSAGE =
  'System health: unavailable. The health check could not be completed. Please try again.';

function isPlainRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function parseHealthResponse(bodyText: string): HealthResponseDto | null {
  let parsed: unknown;
  try {
    parsed = JSON.parse(bodyText);
  } catch {
    return null;
  }

  if (!isPlainRecord(parsed)) {
    return null;
  }

  const { backend, database } = parsed;
  if (typeof backend !== 'string' || typeof database !== 'string') {
    return null;
  }

  return { backend, database };
}

/**
 * Maps an HTTP status and raw response body to a UI outcome.
 *
 * - 200 with `{"backend":"healthy","database":"healthy"}` is healthy.
 * - 503 with `{"backend":"healthy","database":"unhealthy"}` is the documented
 *   database-degraded result.
 * - Everything else (network handled by the caller, other statuses, non-JSON
 *   bodies such as proxy HTML or plain text, malformed or mismatched JSON) is
 *   a retryable request error. Unknown extra JSON fields are ignored.
 */
export function mapHealthResponse(status: number, bodyText: string): HealthCheckResult {
  const body = parseHealthResponse(bodyText);
  if (!body) {
    return HEALTH_ERROR;
  }

  if (status === 200 && body.backend === 'healthy' && body.database === 'healthy') {
    return { kind: 'healthy' };
  }

  if (status === 503 && body.backend === 'healthy' && body.database === 'unhealthy') {
    return { kind: 'degraded' };
  }

  return HEALTH_ERROR;
}

export function healthCheckMessage(result: HealthCheckResult): string {
  switch (result.kind) {
    case 'healthy':
      return HEALTHY_MESSAGE;
    case 'degraded':
      return DEGRADED_MESSAGE;
    case 'error':
      return ERROR_MESSAGE;
  }
}

export interface HealthCheckView {
  isChecking: boolean;
  message: string;
}

/**
 * Derives what the UI shows for the current query state. While a fresh check
 * is in flight the previous outcome is replaced by the loading message so a
 * stale result is never presented as current.
 */
export function healthCheckView(
  isChecking: boolean,
  outcome: HealthCheckResult | null,
): HealthCheckView {
  return {
    isChecking,
    message: isChecking ? HEALTH_CHECK_LOADING_MESSAGE : outcome ? healthCheckMessage(outcome) : '',
  };
}
