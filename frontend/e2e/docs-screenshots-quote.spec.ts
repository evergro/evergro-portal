import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'

// The quotation page for docs/guides (spec 050). Runs only when E2E_SCREENSHOT_DIR is set.
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')
test.skip(!directory, 'E2E_SCREENSHOT_DIR is needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })
test.setTimeout(120_000)

test('the quotation page on a phone and a laptop', async ({ page }) => {
  mkdirSync(directory, { recursive: true })
  const shot = async (name: string, fullPage = false) => {
    await page.waitForTimeout(700)
    await page.screenshot({ path: join(directory, `${name}-light.png`), fullPage })
  }
  const link = bench('seed_quote_page').split('|')[1]
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(link)
  await page.getByTestId('quote-lines').waitFor()
  await shot('quote-link-phone')
  await page.getByTestId('quote-accept-open-mobile').click()
  await shot('quote-accept-phone')
  await page.keyboard.press('Escape')
  await page.getByTestId('quote-decline-open-mobile').click()
  await shot('quote-decline-phone')
  const [name] = bench('seed_quote_page').split('|')
  await page.goto('/login')
  await page.context().addCookies([{ name: 'sid', value: bench('make_quote_session'), domain: new URL(page.url()).hostname, path: '/' }])
  await page.goto('/portal')
  await page.getByTestId('open-quote-card').waitFor()
  await shot('quote-home-card-phone')
  await page.setViewportSize({ width: 1280, height: 900 })
  await page.goto(`/portal/quotes/${name}`)
  await page.getByTestId('quote-lines').waitFor()
  await shot('quote-portal-laptop')
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(bench('seed_lapsed_quote').split('|')[1])
  await page.getByTestId('quote-pay-balance').waitFor()
  await shot('quote-lapsed-phone')
})
