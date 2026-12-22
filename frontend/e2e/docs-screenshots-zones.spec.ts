import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test, type Page } from '@playwright/test'
import { login, staff } from './helpers'

// Screenshots for route zones and visits from subscriptions (spec 021). Runs only when E2E_SCREENSHOT_DIR is set.
// The zone is drawn round a public park by portal.tests.e2e_seed.seed_route_zone, never round a home.
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !staff.email, 'E2E_SCREENSHOT_DIR and E2E_STAFF_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

const bench = join(import.meta.dirname, '..', '..', '..', '..')

// The same front and back lawns and gravel path as the measuring screenshots
const shapes = JSON.stringify([
  ['grass', 6, -14, 12, 18],
  ['grass', -10, -14, 8, 10],
  ['paving', -10, 24, 24, 5],
])

function seed(method: string, kwargs: Record<string, unknown> = {}) {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', `portal.tests.e2e_seed.${method}`, '--kwargs', JSON.stringify(kwargs)], { cwd: bench, stdio: 'ignore' })
}

test.afterAll(() => {
  seed('clear_route_zone')
  seed('seed_lawn')
})

async function shot(page: Page, name: string) {
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(2500)
  await page.screenshot({ path: join(directory, `${name}-light.png`) })
}

test('route zone, address and subscription in Desk', async ({ page }) => {
  test.setTimeout(120_000)
  seed('seed_measure_demo', { shapes })
  seed('seed_route_zone')
  await page.setViewportSize({ width: 1280, height: 1000 })
  await login(page, staff)
  await page.goto('/app/route-zone/Demo%20Tuesday%20zone')
  await page.locator('.pm-map-box').scrollIntoViewIfNeeded({ timeout: 30_000 })
  await page.locator('.pm-map').getByText('Report a map error').waitFor({ timeout: 30_000 })
  await shot(page, 'route-zone-desk')
  await page.goto('/app/address/24%20Jacaranda%20Lane%20-%20E2E%20Schedule%20Customer')
  await page.locator('[data-fieldname="custom_route_zone"]').first().waitFor({ timeout: 30_000 })
  await page.locator('[data-fieldname="custom_property_section"]').first().evaluate((section) => section.scrollIntoView({ block: 'start' }))
  await page.evaluate(() => window.scrollBy(0, -80))
  await shot(page, 'address-property-desk')
  await page.goto('/app/subscription?party=E2E%20Schedule%20Customer')
  await page.locator('.list-row-container a.ellipsis').first().click()
  await page.getByRole('button', { name: 'Create visits now' }).waitFor({ timeout: 30_000 })
  await page.locator('[data-fieldname="custom_create_service_visits"]').first().scrollIntoViewIfNeeded()
  await page.evaluate(() => window.scrollTo(0, 0))
  await shot(page, 'subscription-create-visits-desk')
})
