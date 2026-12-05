import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Locator, type Page } from '@playwright/test'
import { customer, login, staff, type Account } from './helpers'

// Every map in the app has a place search, and when Google refuses search the box says so and the map still draws
// (spec 030 Phase 3). A new map must be added to MAPS.
test.skip(!staff.email || !customer.email, 'E2E_STAFF_* and E2E_CUSTOMER_* are needed')

const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) => execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..') }).toString().trim().split('\n').pop()!
let addresses: { verified: string; unverified: string }

// One worker: the seeds below would race each other
test.describe.configure({ mode: 'serial' })

test.beforeAll(() => {
  addresses = JSON.parse(bench('seed_map_addresses'))
  bench('seed_zone_map')
  bench('seed_offer_flow')
})

type MapCase = { name: string; account: Account | null; open: (page: Page) => Promise<void>; map: string; search: string; message: string }

const DESK_SEARCH = { search: '.pm-search', message: '.pm-search-message' }
const PORTAL_SEARCH = { search: '[data-testid="measure-search"]', message: '[data-testid="measure-search-message"]' }

const MAPS: MapCase[] = [
  { name: 'Desk Address', account: staff, open: (page) => page.goto(`/app/address/${encodeURIComponent(addresses.unverified)}`).then(), map: '[data-fieldname="custom_lawn_map"]', ...DESK_SEARCH },
  { name: 'Desk Address, verified', account: staff, open: (page) => page.goto(`/app/address/${encodeURIComponent(addresses.verified)}`).then(), map: '[data-fieldname="custom_lawn_map"]', ...DESK_SEARCH },
  { name: 'Desk Route Zone', account: staff, open: (page) => page.goto('/app/route-zone/E2E map zone A').then(), map: '[data-fieldname="boundary_map"]', ...DESK_SEARCH },
  { name: 'Desk Route Zone list map', account: staff, open: (page) => page.goto('/app/route-zone/view/map').then(), map: '.zm-root', ...DESK_SEARCH },
  { name: 'Portal measuring screen', account: customer, open: openPortalMeasuring, map: '[data-testid="measure-screen"]', ...PORTAL_SEARCH },
  { name: 'Offer measure step', account: null, open: openOfferMeasure, map: '[data-testid="offer-measure"]', ...PORTAL_SEARCH },
]

async function openPortalMeasuring(page: Page) {
  await page.goto('/portal/account/properties')
  await page.getByTestId('property-card').first().click()
  await page.getByTestId('lawn-edit').click()
}

async function openOfferMeasure(page: Page) {
  await page.goto('/offer/e2e-offer/address')
  await page.getByTestId('offer-street').fill('12 Acacia Road')
  await page.getByTestId('offer-suburb').fill('Rosebank')
  await page.getByTestId('offer-city').fill('Johannesburg')
  await page.getByTestId('offer-postal-code').fill('2196')
  await page.getByTestId('offer-address-next').click()
  // The questions change with the Campaign: the first answer to each one is enough to reach the map
  // Each answer shows a reply, then the next question comes by itself
  for (let question = 0; question < 12 && !page.url().includes('/measure'); question++) {
    const heading = await page.getByRole('heading', { level: 1 }).textContent()
    await page.locator('[data-testid^="offer-answer-"]').first().click()
    await expect(page.getByRole('heading', { level: 1 })).not.toHaveText(heading!, { timeout: 10_000 })
  }
}

// A map loads only once its box is on screen (spec 051): on a Desk form it is below the fold
async function scrollToMap(map: Locator, item: MapCase) {
  if (item.message !== DESK_SEARCH.message) return
  await map.locator('.pm-map-box').scrollIntoViewIfNeeded({ timeout: 30_000 })
}

// Places (New) and the Geocoding service answer as if the key did not allow them
async function refuseSearch(page: Page) {
  await page.route('https://places.googleapis.com/**', (route) => route.fulfill({ status: 403, contentType: 'application/json', body: '{"error":{"code":403,"status":"PERMISSION_DENIED"}}' }))
  await page.route('**/maps/api/js/GeocodeService.Search**', (route) => route.abort())
}

for (const item of MAPS) {
  test(`${item.name} has a search box`, async ({ page }) => {
    if (item.account) await login(page, item.account)
    await item.open(page)
    const map = page.locator(item.map)
    await scrollToMap(map, item)
    await expect(map.getByText('Report a map error')).toBeVisible({ timeout: 30_000 })
    await expect(map.locator(item.search)).toBeVisible()
  })

  test(`${item.name}: when Google refuses search, the box says so and the map still draws`, async ({ page }) => {
    const errors: string[] = []
    page.on('console', (line) => line.type() === 'error' && errors.push(line.text()))
    await refuseSearch(page)
    if (item.account) await login(page, item.account)
    await item.open(page)
    const map = page.locator(item.map)
    await scrollToMap(map, item)
    await expect(map.getByText('Report a map error')).toBeVisible({ timeout: 30_000 })
    const search = map.locator(item.search)
    await search.fill('Heidelberg, Gauteng')
    await search.press('Enter')
    await expect(map.locator(item.message)).toHaveText('Search is not available right now')
    await expect(map.getByText('Report a map error')).toBeVisible()
    // One line for each service Google refused, naming the API to enable
    const count = (text: string) => errors.filter((line) => line.includes(text)).length
    await expect.poll(() => count('Google refused geocoding: enable Geocoding API')).toBe(1)
    expect(count('Google refused Places: enable Places API (New)')).toBe(1)
  })
}
