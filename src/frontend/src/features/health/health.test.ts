import { describe, expect, it } from 'vitest';
import {
  HEALTH_CHECK_LOADING_MESSAGE,
  HEALTH_ERROR,
  healthCheckMessage,
  healthCheckView,
  mapHealthResponse,
} from './health';

const HEALTHY_BODY = '{"backend":"healthy","database":"healthy"}';
const DEGRADED_BODY = '{"backend":"healthy","database":"unhealthy"}';
// What the Vite dev proxy returns when the API is not listening.
const PROXY_ERROR_BODY =
  'Error occurred while trying to proxy: localhost:5173/api/health (http://127.0.0.1:5080/api/health)';
const SPA_HTML_BODY = '<!doctype html><html><body><div id="root"></div></body></html>';

describe('mapHealthResponse', () => {
  it('maps the documented 200 healthy body to healthy', () => {
    expect(mapHealthResponse(200, HEALTHY_BODY)).toEqual({ kind: 'healthy' });
  });

  it('maps the documented 503 degraded body to degraded', () => {
    expect(mapHealthResponse(503, DEGRADED_BODY)).toEqual({ kind: 'degraded' });
  });

  it('ignores unknown extra JSON fields in an otherwise valid body', () => {
    expect(
      mapHealthResponse(
        200,
        '{"backend":"healthy","database":"healthy","checkedAt":"2027-01-01T00:00:00Z"}',
      ),
    ).toEqual({ kind: 'healthy' });
  });

  it.each([
    ['a 200 response claiming an unhealthy database', 200, DEGRADED_BODY],
    ['a 503 response claiming both healthy', 503, HEALTHY_BODY],
    [
      'a 503 response claiming an unhealthy backend',
      503,
      '{"backend":"unhealthy","database":"unhealthy"}',
    ],
    ['a 204 response with a healthy body', 204, HEALTHY_BODY],
    ['a 201 response with a healthy body', 201, HEALTHY_BODY],
    ['a 500 response with a healthy body', 500, HEALTHY_BODY],
    ['a 502 response with a healthy body', 502, HEALTHY_BODY],
    ['a 404 response with the API JSON body', 404, HEALTHY_BODY],
    ['a 503 response with plain text', 503, 'Service Unavailable'],
    ['a 502 proxy error with a plain-text body', 502, PROXY_ERROR_BODY],
    ['a 502 proxy error with an HTML body', 502, SPA_HTML_BODY],
    ['a 200 response containing SPA HTML instead of JSON', 200, SPA_HTML_BODY],
    ['a 200 response with a truncated JSON body', 200, '{"backend":"healthy"'],
    ['a 200 response with an empty body', 200, ''],
    ['a 200 response missing the database field', 200, '{"backend":"healthy"}'],
    ['a 200 response missing the backend field', 200, '{"database":"healthy"}'],
    [
      'a 200 response with a non-string database field',
      200,
      '{"backend":"healthy","database":true}',
    ],
    ['a 200 response with a null database field', 200, '{"backend":"healthy","database":null}'],
    ['a 200 response whose JSON body is an array', 200, '["healthy","healthy"]'],
    ['a 200 response whose JSON body is null', 200, 'null'],
    ['a 200 response whose JSON body is a bare string', 200, '"healthy"'],
  ])('maps %s to a request error', (_label, status, body) => {
    expect(mapHealthResponse(status, body)).toEqual(HEALTH_ERROR);
  });

  it('never reuses a result object reference that callers could mutate', () => {
    expect(mapHealthResponse(200, HEALTHY_BODY)).not.toBe(mapHealthResponse(200, HEALTHY_BODY));
  });
});

describe('health messages', () => {
  it('gives each outcome a distinct, user-facing message', () => {
    const healthy = healthCheckMessage({ kind: 'healthy' });
    const degraded = healthCheckMessage({ kind: 'degraded' });
    const error = healthCheckMessage(HEALTH_ERROR);

    expect(new Set([healthy, degraded, error]).size).toBe(3);
    expect(healthy).toContain('healthy');
    expect(degraded).toContain('degraded');
    expect(degraded).toContain('database is unhealthy');
    expect(error).toContain('try again');
    expect(healthy).not.toBe(HEALTH_CHECK_LOADING_MESSAGE);
  });

  it('does not leak raw diagnostics into error states', () => {
    const messages = [
      healthCheckMessage({ kind: 'healthy' }),
      healthCheckMessage({ kind: 'degraded' }),
      healthCheckMessage(HEALTH_ERROR),
    ].join(' ');

    for (const rawFragment of ['Failed to fetch', 'TypeError', '502', '503', 'proxy', '<html']) {
      expect(messages).not.toContain(rawFragment);
    }
  });
});

describe('healthCheckView', () => {
  it('shows the loading message and disables the action while a check is pending', () => {
    expect(healthCheckView(true, { kind: 'healthy' })).toEqual({
      isChecking: true,
      message: HEALTH_CHECK_LOADING_MESSAGE,
    });
  });

  it('shows nothing before the first check and the mapped message after it', () => {
    expect(healthCheckView(false, null)).toEqual({ isChecking: false, message: '' });
    expect(healthCheckView(false, { kind: 'healthy' }).message).toBe(
      healthCheckMessage({ kind: 'healthy' }),
    );
    expect(healthCheckView(false, { kind: 'degraded' }).message).toBe(
      healthCheckMessage({ kind: 'degraded' }),
    );
    expect(healthCheckView(false, HEALTH_ERROR).message).toBe(healthCheckMessage(HEALTH_ERROR));
  });

  it('never presents a previous success message while a new check is pending', () => {
    const view = healthCheckView(true, { kind: 'healthy' });

    expect(view.message).not.toBe(healthCheckMessage({ kind: 'healthy' }));
    expect(view.message).not.toContain('healthy');
  });
});
