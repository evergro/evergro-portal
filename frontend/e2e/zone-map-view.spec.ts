import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { login, staff } from './helpers'

// The Map view of Route Zones in Desk: zones, dots and a legend (spec 051)
test.skip(!staff.email, 'E2E_STAFF_* is not set')

test.use({ viewport: { width: 1280, height: 900 } })
test.setTimeout(90_000)

test.beforeAll(() => {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_zone_map'], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' })
})

async function expectMap(page: Page) {
  const map = page.getByTestId('zone-map')
  await expect(map.getByText('Report a map error')).toBeVisible({ timeout: 30_000 })
  await expect(map.locator('[data-measure-label]').filter({ hasText: 'E2E map zone B · Thursday' })).toHaveCount(1)
  await expect(page.getByTestId('zone-map-legend')).toContainText(/In a zone \(\d+\).*No zone \(\d+\).*Waiting \(\d+\)/)
}

test('Map in the view switcher opens every zone, and a refresh keeps it', async ({ page }) => {
  const pageErrors: string[] = []
  page.on('pageerror', (error) => pageErrors.push(error.message))
  await login(page, staff)
  await page.goto('/app/route-zone/view/list')
  await page.locator('.custom-btn-group').filter({ hasText: 'List View' }).locator('button').first().click()
  await page.locator('[data-view="Map"] a').click()
  await expect(page).toHaveURL(/route-zone\/view\/map/)
  await expectMap(page)
  await page.reload()
  await expectMap(page)
  expect(pageErrors).toEqual([])
})

test('A search result of our own and a click on it show its card', async ({ page }) => {
  await login(page, staff)
  await page.goto('/app/route-zone/view/map')
  await expectMap(page)
  const search = page.getByRole('searchbox', { name: 'Search a zone, customer or address' })
  await search.fill('E2E map zone A')
  await page.locator('.pm-suggestions').getByRole('button', { name: 'E2E map zone A · Tuesday' }).click()
  const card = page.getByTestId('zone-map-card')
  await expect(card.getByRole('heading')).toHaveText('E2E map zone A')
  await expect(card).toContainText('Weekday')
  await card.getByRole('button', { name: 'Close' }).click()
  await expect(card).toBeHidden()
  // The search moved the map to the zone, so its middle is now the middle of the map
  const box = (await page.getByTestId('zone-map').boundingBox())!
  await page.waitForTimeout(2000)
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2)
  await expect(card.getByRole('heading')).toHaveText('E2E map zone A')
  await card.getByRole('link', { name: 'Open zone' }).click()
  await expect(page).toHaveURL(/route-zone\/E2E%20map%20zone%20A/)
})
