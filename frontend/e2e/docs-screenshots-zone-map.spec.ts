import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { login, staff } from './helpers'

// Screenshots of the Map view of Route Zones (spec 051). Runs only when E2E_SCREENSHOT_DIR is set.
// The data is made up here and answers get_zone_map, so no real zone, customer or home is ever published.
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !staff.email, 'E2E_SCREENSHOT_DIR and E2E_STAFF_* are needed')
test.use({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2 })

// Round Zoo Lake, a public park in Johannesburg
const CENTRE = { lat: -26.159, lng: 28.03 }
const at = (north: number, east: number) => ({ lat: CENTRE.lat + north / 1000, lng: CENTRE.lng + east / 1000 })
const square = (north: number, east: number) => [at(north + 6, east - 8), at(north + 6, east + 8), at(north - 6, east + 8), at(north - 6, east - 8)]
const zone = (name: string, weekday: string, north: number, east: number) => ({ name, weekday, crew: null, is_active: 1, boundary: square(north, east), property_count: 3, waiting_count: 1 })
const property = (letter: string, north: number, east: number, name: string | null) => ({
  address: `Demo Customer ${letter}-Billing`, address_line: `${letter} Example Road, Parkview`, ...at(north, east),
  customer: `Demo Customer ${letter}`, customer_name: `Demo Customer ${letter}`, zone: name, subscription: name ? `ACC-SUB-DEMO-${letter}` : null,
})

const DATA = {
  zones: [zone('Demo Tuesday zone', 'Tuesday', 0, -9), zone('Demo Thursday zone', 'Thursday', 2, 10)],
  properties: [
    property('A', 2, -12, 'Demo Tuesday zone'), property('B', -3, -6, 'Demo Tuesday zone'), property('C', 1, -4, 'Demo Tuesday zone'),
    property('D', 4, 8, 'Demo Thursday zone'), property('E', -1, 14, 'Demo Thursday zone'), property('F', -9, 6, null),
  ],
  waiting: [{ address: 'Demo Lead-Other', address_line: 'G Example Road, Parkview', ...at(5, 13), lead: 'CRM-LEAD-DEMO', lead_name: 'Demo Lead' }],
}

for (const theme of ['light', 'dark']) {
  test(`the zone map in Desk, ${theme}`, async ({ page }) => {
    test.setTimeout(120_000)
    mkdirSync(directory, { recursive: true })
    await page.route('**/api/method/portal.api.portal.get_zone_map**', (route) => route.fulfill({ json: { message: DATA } }))
    await login(page, staff)
    await page.goto('/app/route-zone/view/map')
    const map = page.getByTestId('zone-map')
    await expect(map.getByText('Report a map error')).toBeVisible({ timeout: 30_000 })
    await page.evaluate((name) => document.documentElement.setAttribute('data-theme', name), theme)
    const shot = async (name: string) => {
      await page.mouse.move(0, 0)
      // Satellite tiles sharpen a while after the map settles
      await page.waitForTimeout(8000)
      await page.screenshot({ path: join(directory, `${name}-${theme}.png`) })
    }
    await shot('zone-map-desk')
    const search = page.getByRole('searchbox', { name: 'Search a zone, customer or address' })
    await search.fill('Customer B')
    await page.locator('.pm-suggestions').getByRole('button', { name: /Demo Customer B ·/ }).click()
    await search.blur()
    await expect(page.getByTestId('zone-map-card')).toBeVisible()
    await shot('zone-map-card-desk')
  })
}
