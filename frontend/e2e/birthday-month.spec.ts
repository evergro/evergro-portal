import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { showOnlyAlert } from './helpers'

// A Premium customer whose birthday is next month sees the birthday card on Home (spec 033). The demo customer has no
// password on this machine, so the test logs in with a seeded session. With E2E_SCREENSHOT_DIR set it saves the guide's
// screenshot, then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const site = process.env.E2E_SITE ?? 'evergro.local'
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')

test.describe.configure({ mode: 'serial' })
test.setTimeout(120_000)
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })
test.beforeAll(() => {
  bench('seed_birthday_month')
})
test.afterAll(() => {
  bench('clear_birthday_month')
})

test('the birthday card shows the month and the half price on a phone', async ({ page, context }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/login')
  await context.addCookies([{ name: 'sid', value: bench('make_referrer_session'), domain: new URL(page.url()).hostname, path: '/' }])
  await showOnlyAlert(page, 'birthdayMonth')
  await page.goto('/portal')
  const month = new Date(new Date().getFullYear(), new Date().getMonth() + 1, 1).toLocaleString('en-GB', { month: 'long' })
  await expect(page.getByTestId('birthday-month')).toContainText(`Your ${month} invoice is 50% off.`)
  if (!directory) return
  await page.getByTestId('member-offer-dismiss').click({ timeout: 3000 }).catch(() => {})
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, 'home-birthday-phone-light.png') })
})
