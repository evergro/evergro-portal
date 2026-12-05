import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { customer, login, staff } from './helpers'

// A page makes one Google map, loads it only when its box is on screen, and does not look a place up twice (spec 051)
test.skip(!staff.email, 'E2E_STAFF_* is not set')

test.use({ viewport: { width: 1280, height: 900 } })
test.setTimeout(120_000)

test.beforeAll(() => {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_zone_map'], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' })
})

// In the Desk, without a reload, as a person clicks around
const go = (page: Page, ...route: string[]) => page.evaluate((parts) => (window as any).frappe.set_route(...parts), route)

async function expectMapIn(page: Page, selector: string) {
  const map = page.locator(selector).filter({ visible: true })
  // A form redraws its map box as it opens, so scrolling is tried again until the map is in the new one
  await expect(async () => {
    await map.scrollIntoViewIfNeeded({ timeout: 2000 })
    await expect(map.getByText('Report a map error')).toBeVisible({ timeout: 2000 })
  }).toPass({ timeout: 30_000 })
  // Marked on the first screen: the same DOM node, so the same map
  return map.locator('.gm-style').first().evaluate((node) => ((node as any).evergroSeen ??= String(Math.random())))
}

async function searchFor(page: Page, text: string) {
  const search = page.getByRole('searchbox', { name: 'Search for a suburb or place' }).filter({ visible: true })
  await search.fill(text)
  await search.press('Enter')
}

test('one map moves between the zone map and two zone forms, and a repeated search asks Google once', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (error) => errors.push(error.message))
  const lookups: string[] = []
  page.on('request', (request) => /SearchText|GeocodeService/.test(request.url()) && lookups.push(request.url()))
  await login(page, staff)

  await page.goto('/app/route-zone/view/map')
  const first = await expectMapIn(page, '[data-testid="zone-map"]')
  await go(page, 'Form', 'Route Zone', 'E2E map zone A')
  expect(await expectMapIn(page, '.pm-map')).toBe(first)
  await searchFor(page, 'Heidelberg, Gauteng')
  // The answer is remembered once Google has given it
  await expect.poll(() => page.evaluate(() => localStorage.getItem('evergro-place:find:heidelberg, gauteng'))).not.toBeNull()
  const asked = lookups.length

  await go(page, 'Form', 'Route Zone', 'E2E map zone B')
  await expect(page.locator('.page-title').filter({ visible: true })).toContainText('E2E map zone B')
  expect(await expectMapIn(page, '.pm-map')).toBe(first)
  await searchFor(page, 'heidelberg, gauteng')
  await page.waitForTimeout(3000)
  expect(lookups.length).toBe(asked)

  await go(page, 'List', 'Route Zone', 'Map')
  expect(await expectMapIn(page, '[data-testid="zone-map"]')).toBe(first)
  await expect(page.getByTestId('zone-map').locator('[data-measure-label]').filter({ hasText: 'E2E map zone B · Thursday' })).toHaveCount(1)
  expect(errors).toEqual([])
})

test('Google Maps is not loaded until the map on an Address is scrolled to', async ({ page }) => {
  const scripts: string[] = []
  page.on('request', (request) => request.url().includes('maps.googleapis.com/maps/api/js?') && scripts.push(request.url()))
  const addresses = JSON.parse(execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_map_addresses'], { cwd: join(import.meta.dirname, '..', '..', '..', '..') }).toString().trim().split('\n').pop()!)
  await page.setViewportSize({ width: 1280, height: 400 })
  await login(page, staff)
  await page.goto(`/app/address/${encodeURIComponent(addresses.unverified)}`)
  const box = page.locator('[data-fieldname="custom_lawn_map"] .pm-map')
  await expect(box).toBeAttached({ timeout: 30_000 })
  await page.waitForTimeout(3000)
  expect(scripts).toEqual([])
  await box.scrollIntoViewIfNeeded()
  await expect(box.getByText('Report a map error')).toBeVisible({ timeout: 30_000 })
  expect(scripts).toHaveLength(1)
})

test('the portal measuring screen reuses its map when it is opened again', async ({ page }) => {
  test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')
  await login(page, customer)
  await page.goto('/portal/account/properties')
  await page.getByTestId('property-card').first().click()
  await page.getByTestId('lawn-edit').click()
  const screen = '[data-testid="measure-map"]'
  const first = await expectMapIn(page, screen)
  await page.getByRole('link', { name: 'Close' }).click()
  await page.getByTestId('lawn-edit').click()
  expect(await expectMapIn(page, screen)).toBe(first)
  await expect(page.locator(screen).locator('.gm-style')).toHaveCount(1)
})
