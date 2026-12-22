import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'

// The Route Zone map shows the zone's served properties and waitlisted leads as dots, with their counts (spec 034).
// The walk-through staff user has no password on this machine, so the test logs in with a seeded session.
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')

test.use({ viewport: { width: 1280, height: 1000 } })
test.setTimeout(90_000)
test.afterAll(() => {
  bench('end_staff_sessions')
})

test('the demo zone shows its pins and their counts under the map', async ({ page, context }) => {
  const counts = JSON.parse(`"${bench('get_zone_pin_counts')}"`)
  await page.goto('/login')
  await context.addCookies([{ name: 'sid', value: bench('make_staff_session'), domain: new URL(page.url()).hostname, path: '/' }])
  await page.goto('/app/route-zone/Demo Tuesday zone')
  const map = page.locator('[data-fieldname="boundary_map"]')
  await expect(map.getByTestId('zone-pin-counts')).toHaveText(new RegExp(`^${counts} · \\d+ waiting inside$`), { timeout: 30_000 })
  await expect(page.locator('.indicator-pill').filter({ hasText: 'Not Saved' })).toHaveCount(0)
})
