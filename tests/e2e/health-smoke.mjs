// Browser-to-API-to-database smoke check for the local Compose stack.
//
// It opens the built SPA through the frontend proxy, clicks "Check System Health",
// and verifies the documented health contract for both the network response and
// the rendered status. This is the Epic 0 foundation smoke check; full application
// E2E starts with the first critical product flow.
//
// Requires Playwright Chromium (`bunx playwright install chromium` in src/frontend)
// and a running stack (`docker compose up --build`). Set SMOKE_BASE_URL to point
// at another frontend origin; it defaults to http://localhost:3000.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

// Resolve Playwright from the pinned frontend dependency set, independent of the
// directory the smoke script is launched from. Bun would otherwise auto-install
// an unpinned copy when the script lives outside src/frontend.
const require = createRequire(new URL('../../src/frontend/package.json', import.meta.url));
const { chromium } = require('playwright');

const baseUrl = process.env.SMOKE_BASE_URL ?? 'http://localhost:3000';
const healthUrl = new URL('/api/health', baseUrl).toString();
const HEALTHY_BODY = '{"backend":"healthy","database":"healthy"}';
const HEALTHY_MESSAGE = 'System health: healthy. The backend and database are healthy.';

const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  await page.goto(baseUrl, { waitUntil: 'load' });

  await page.getByRole('heading', { name: 'System health' }).waitFor({ state: 'visible' });
  const button = page.getByRole('button', { name: 'Check System Health' });
  await button.waitFor({ state: 'visible' });

  const responsePromise = page.waitForResponse((response) => response.url() === healthUrl);
  await button.click();
  const response = await responsePromise;

  assert.equal(response.status(), 200, `health endpoint returned HTTP ${response.status()}`);
  const headers = await response.allHeaders();
  const mediaType = (headers['content-type'] ?? '').split(';')[0].trim().toLowerCase();
  assert.equal(mediaType, 'application/json', `unexpected Content-Type: ${headers['content-type']}`);
  assert.equal(
    (headers['cache-control'] ?? '').trim().toLowerCase(),
    'no-store',
    `unexpected Cache-Control: ${headers['cache-control']}`,
  );
  assert.equal(await response.text(), HEALTHY_BODY, 'unexpected health response body');

  await page.waitForFunction(
    (expected) => document.querySelector('[role="status"]')?.textContent === expected,
    HEALTHY_MESSAGE,
    { timeout: 5000 },
  );

  console.log(`ok - browser-to-API-to-database health smoke passed at ${baseUrl}`);
} catch (error) {
  console.error(`FAILED: browser-to-API-to-database health smoke at ${baseUrl}`);
  console.error(error);
  process.exitCode = 1;
} finally {
  await browser.close();
}
