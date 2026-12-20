import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'

// The quote page with plan options for docs/guides (spec 061). Runs only when E2E_SCREENSHOT_DIR is set.
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')
test.skip(!directory, 'E2E_SCREENSHOT_DIR is needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })
test.setTimeout(120_000)
test.afterAll(() => {
  bench('clear_property_price')
})

test('the quote page with plan options on a phone and a laptop', async ({ page }) => {
  mkdirSync(directory, { recursive: true })
  const link = bench('seed_plan_choice_quote').split('|')[1]
  for (const [name, width, height] of [['quote-plan-choice-phone', 414, 896], ['quote-plan-choice-laptop', 1280, 900]] as const) {
    await page.setViewportSize({ width, height })
    await page.goto(link)
    await page.getByTestId('quote-plan-picker').waitFor()
    await page.getByTestId('offer-package-PKG-PREMIUM').click()
    await page.waitForTimeout(900)
    await page.screenshot({ path: join(directory, `${name}-light.png`) })
  }
})
