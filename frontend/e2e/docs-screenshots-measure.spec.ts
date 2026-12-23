import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test, type Page } from '@playwright/test'
import { customer, login, staff } from './helpers'

// Screenshots for measuring grass and paving (spec 019, phase 4) and the re-laid-out Desk forms. Runs only when
// E2E_SCREENSHOT_DIR is set. The shapes are drawn on a public park by portal.tests.e2e_seed.seed_measure_demo,
// never on a home: the images are published.
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !customer.email || !staff.email, 'E2E_SCREENSHOT_DIR, E2E_CUSTOMER_* and E2E_STAFF_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

const phone = { width: 390, height: 844 }
const laptop = { width: 1280, height: 900 }
const bench = join(import.meta.dirname, '..', '..', '..', '..')
const measurePath = '/portal/account/properties/24%20Jacaranda%20Lane%20-%20E2E%20Schedule%20Customer/measure'
// [type, metres north of the pin, metres east, height, width]: a front and a back lawn, and the gravel path as paving
const shapes = JSON.stringify([
  ['grass', 6, -14, 12, 18],
  ['grass', -10, -14, 8, 10],
  ['paving', -10, 24, 24, 5],
])

function seed(method: string, kwargs: Record<string, unknown> = {}) {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', `portal.tests.e2e_seed.${method}`, '--kwargs', JSON.stringify(kwargs)], { cwd: bench, stdio: 'ignore' })
}

test.afterAll(() => seed('seed_lawn'))

async function shot(page: Page, name: string, fullPage = false) {
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(2500)
  await page.screenshot({ path: join(directory, `${name}-light.png`), fullPage })
}

async function openMeasuring(page: Page, size: { width: number; height: number }) {
  await page.setViewportSize(size)
  await login(page, customer)
  await page.goto(measurePath)
  await page.getByText('Report a map error').waitFor({ timeout: 30_000 })
}

test('measuring on a phone and a laptop', async ({ page }) => {
  seed('seed_measure_demo', { shapes })
  await openMeasuring(page, phone)
  await shot(page, 'measure-phone')
  await page.setViewportSize(laptop)
  await page.reload()
  await page.getByText('Report a map error').waitFor({ timeout: 30_000 })
  await shot(page, 'measure-laptop')
})

test('a verified measurement on a phone', async ({ page }) => {
  seed('seed_measure_demo', { shapes, verified: 1 })
  await openMeasuring(page, phone)
  await page.getByTestId('measure-verified').waitFor()
  await shot(page, 'measure-verified-phone')
})

test('Desk forms', async ({ page }) => {
  test.setTimeout(120_000)
  seed('seed_measure_demo', { shapes })
  await page.setViewportSize({ width: 1280, height: 1000 })
  await login(page, staff)
  await page.goto('/app/address/24%20Jacaranda%20Lane%20-%20E2E%20Schedule%20Customer')
  await page.locator('.pm-map-box').scrollIntoViewIfNeeded({ timeout: 30_000 })
  await page.locator('.pm-map').getByText('Report a map error').waitFor({ timeout: 30_000 })
  await page.locator('[data-fieldname="custom_property_section"]').first().scrollIntoViewIfNeeded()
  await page.evaluate(() => window.scrollBy(0, -60))
  await shot(page, 'address-property-desk')
  await page.locator('[data-fieldname="custom_lawn_map_section"]').first().scrollIntoViewIfNeeded()
  await page.evaluate(() => window.scrollBy(0, -60))
  await shot(page, 'address-measure-desk')
  await page.goto('/app/service-visit?customer=E2E%20Schedule%20Customer')
  await page.locator('.list-row-container').first().waitFor({ timeout: 30_000 })
  await page.locator('.list-row-container a.ellipsis').first().click()
  await page.getByRole('tab', { name: 'Details' }).waitFor()
  await shot(page, 'service-visit-desk')
  await page.goto('/app/evergro-portal-settings')
  await page.getByRole('tab', { name: 'Quotes and deposit' }).click({ timeout: 30_000 })
  await page.locator('[data-fieldname="quote_follow_up_agent"]').first().waitFor({ timeout: 30_000 })
  await shot(page, 'portal-settings-desk')
  await page.getByRole('tab', { name: 'Pricing' }).click()
  await page.locator('[data-fieldname="area_pricing_section"]').first().scrollIntoViewIfNeeded()
  await page.evaluate(() => window.scrollBy(0, -60))
  await shot(page, 'area-pricing-settings-desk')
})
