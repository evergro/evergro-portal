import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'

// The before and after block on the quotation page for docs/guides (spec 055). Runs only when E2E_SCREENSHOT_DIR is set.
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', method], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')
test.skip(!directory, 'E2E_SCREENSHOT_DIR is needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })
test.setTimeout(120_000)

test('the quotation with a before and after pair on a phone and a laptop', async ({ page }) => {
  mkdirSync(directory, { recursive: true })
  const link = bench('portal.tests.seed_before_after.seed_before_after_quote').split('|')[1]
  for (const [name, width, height] of [['quote-before-after-phone', 390, 844], ['quote-before-after-laptop', 1280, 900]] as const) {
    await page.setViewportSize({ width, height })
    await page.goto(link)
    await page.getByTestId('quote-before-after').first().scrollIntoViewIfNeeded()
    await page.waitForTimeout(900)
    await page.screenshot({ path: join(directory, `${name}-light.png`) })
  }
  await page.setViewportSize({ width: 1280, height: 900 })
  await page.goto('/login')
  await page.context().addCookies([{ name: 'sid', value: bench('portal.tests.e2e_seed.make_staff_session'), domain: new URL(page.url()).hostname, path: '/' }])
  await page.goto('/app/item/SVC-CLEANUP')
  await page.locator('.section-head', { hasText: 'Before and after photos' }).click()
  await page.getByText('Before photo', { exact: true }).scrollIntoViewIfNeeded()
  await page.waitForTimeout(1200)
  await page.screenshot({ path: join(directory, 'item-before-after-desk-light.png') })
  bench('portal.tests.e2e_seed.end_staff_sessions')
})
