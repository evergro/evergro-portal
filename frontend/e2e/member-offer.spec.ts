import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'

// A customer accepts a member offer on Home at phone width; the free add-on lands on their plan by itself (spec 033).
// The demo customer has no password on this machine, so the test logs in with a seeded session.
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')

test.describe.configure({ mode: 'serial' })
test.setTimeout(120_000)
test.beforeAll(() => {
  bench('seed_member_offer_plan')
})
test.afterAll(() => {
  bench('clear_member_offer_plan')
})

test('accepting a free add-on asks which property, shows the new price and adds it to the plan', async ({ page, context }) => {
  await page.setViewportSize({ width: 414, height: 896 })
  await page.goto('/login')
  await context.addCookies([{ name: 'sid', value: bench('make_referrer_session'), domain: new URL(page.url()).hostname, path: '/' }])
  await page.goto('/portal')
  await expect(page.getByTestId('member-offer')).toBeVisible({ timeout: 30_000 })
  await expect(page.getByTestId('member-offer')).toContainText('A free poop scoop month')
  await page.getByTestId('member-offer-accept').click()
  await expect(page.getByTestId('member-offer-confirm')).toBeVisible()
  const properties = page.getByTestId('member-offer-property')
  // The second property is the one on the price-list plan
  await properties.last().click()
  await expect(page.getByTestId('member-offer-price')).toContainText('a month')
  await page.getByTestId('member-offer-confirm-accept').click()
  await expect(page.getByTestId('member-offer-done')).toContainText('Your plan is now')
  expect(bench('get_member_offer_plan_items')).toContain('SRV-POOP-SCOOP-ADDON')
  await page.getByTestId('member-offer-close').click()
  await page.reload()
  await expect(page.getByTestId('greeting')).toBeVisible()
  await expect(page.getByTestId('member-offer')).toHaveCount(0)
})

// Owner report of 2026-12-05: both buttons of the popup did nothing. A real click on each must close or move it on.
test('Not now closes the popup and it does not come back', async ({ page, context }) => {
  bench('clear_member_offer_plan')
  bench('seed_member_offer_plan')
  await page.setViewportSize({ width: 414, height: 896 })
  await page.goto('/login')
  await context.addCookies([{ name: 'sid', value: bench('make_referrer_session'), domain: new URL(page.url()).hostname, path: '/' }])
  await page.goto('/portal')
  await expect(page.getByTestId('member-offer')).toBeVisible({ timeout: 30_000 })
  // iOS Safari skips a pointer-events-none scroll layer when it hit-tests a tap, so the layer round the popup must take
  // pointer events (Chromium delivers the click either way, so this is what the test can see here)
  await expect(page.locator('.dialog-scroll-container')).toHaveCSS('pointer-events', 'auto')
  await page.getByTestId('member-offer-dismiss').click()
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await page.reload()
  await expect(page.getByTestId('greeting')).toBeVisible()
  await expect(page.getByTestId('member-offer')).toHaveCount(0)
})

test('the offer button moves the popup on', async ({ page, context }) => {
  bench('clear_member_offer_plan')
  bench('seed_member_offer_plan')
  await page.setViewportSize({ width: 414, height: 896 })
  await page.goto('/login')
  await context.addCookies([{ name: 'sid', value: bench('make_referrer_session'), domain: new URL(page.url()).hostname, path: '/' }])
  await page.goto('/portal')
  await expect(page.getByTestId('member-offer')).toBeVisible({ timeout: 30_000 })
  await page.getByTestId('member-offer-accept').click()
  await expect(page.getByTestId('member-offer-confirm')).toBeVisible()
  await expect(page.getByTestId('member-offer')).toHaveCount(0)
})

test('a tap beside the popup closes it as Not now', async ({ page, context }) => {
  bench('clear_member_offer_plan')
  bench('seed_member_offer_plan')
  await page.setViewportSize({ width: 414, height: 896 })
  await page.goto('/login')
  await context.addCookies([{ name: 'sid', value: bench('make_referrer_session'), domain: new URL(page.url()).hostname, path: '/' }])
  await page.goto('/portal')
  await expect(page.getByTestId('member-offer')).toBeVisible({ timeout: 30_000 })
  await page.mouse.click(207, 20)
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await page.reload()
  await expect(page.getByTestId('greeting')).toBeVisible()
  await expect(page.getByTestId('member-offer')).toHaveCount(0)
})
