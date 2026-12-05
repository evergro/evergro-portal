import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'

// The member offer popup for docs/guides (spec 049), with the demo customer's seeded half-price clean-up offer.
// Runs only when E2E_SCREENSHOT_DIR is set. Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')
test.skip(!directory, 'E2E_SCREENSHOT_DIR is needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })
test.setTimeout(120_000)

test('the member offer popup and its day step on a phone', async ({ page, context }) => {
  mkdirSync(directory, { recursive: true })
  bench('clear_member_offer_plan')
  bench('seed_member_offer_clean_up')
  try {
    await page.setViewportSize({ width: 390, height: 844 })
    await page.goto('/login')
    await context.addCookies([{ name: 'sid', value: bench('make_referrer_session'), domain: new URL(page.url()).hostname, path: '/' }])
    await page.goto('/portal')
    await page.getByTestId('member-offer').waitFor({ timeout: 30_000 })
    await page.waitForTimeout(800)
    await page.screenshot({ path: join(directory, 'home-member-offer-phone-light.png') })
    await page.getByTestId('member-offer-accept').click()
    await page.getByTestId('member-offer-property').last().click()
    await page.getByTestId('member-offer-once-off').waitFor()
    await page.locator('[data-testid^=member-offer-day-]').first().check({ force: true })
    await page.waitForTimeout(500)
    await page.screenshot({ path: join(directory, 'home-member-offer-day-phone-light.png') })
  } finally {
    bench('clear_member_offer_clean_up')
  }
})
