import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test, type Page } from '@playwright/test'
import { customer, login, staff } from './helpers'

// Properties screenshots for docs/guides. Runs only when E2E_SCREENSHOT_DIR is set, with the demo customer from
// portal.tests.e2e_seed.seed_properties (never a real customer: the images are published) and a staff login for Desk.
// Then: uv run --no-project --with pillow python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !customer.email || !staff.email, 'E2E_SCREENSHOT_DIR, E2E_CUSTOMER_* and E2E_STAFF_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

const phone = { width: 390, height: 844 }
const laptop = { width: 1280, height: 900 }
const firstProperty = '/portal/account/properties/24%20Jacaranda%20Lane%20-%20E2E%20Schedule%20Customer'

async function shot(page: Page, name: string, fullPage = false) {
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, `${name}-light.png`), fullPage })
}

async function open(page: Page, size: typeof phone, path: string) {
  await page.setViewportSize(size)
  await login(page, customer)
  await page.goto(path)
  await page.getByText('Maybe later').click({ timeout: 1000 }).catch(() => {})
}

test('properties on a phone and a laptop', async ({ page }) => {
  await open(page, phone, '/portal/account/properties')
  await page.getByTestId('property-card').nth(1).waitFor()
  await shot(page, 'properties-phone', true)
  await page.setViewportSize(laptop)
  await shot(page, 'properties-laptop')
})

test('a property on a phone and a laptop', async ({ page }) => {
  await open(page, phone, firstProperty)
  await page.getByRole('img', { name: /Photo of/ }).waitFor()
  await shot(page, 'property-phone', true)
  await page.getByTestId('access-notes').getByRole('button', { name: 'Edit' }).click()
  await page.getByTestId('access-notes').scrollIntoViewIfNeeded()
  await shot(page, 'property-notes-phone')
  await page.getByRole('button', { name: 'Cancel' }).click()
  // Taller than the laptop size, because a full-page shot moves the fixed side menu
  await page.setViewportSize({ width: 1280, height: 1060 })
  await shot(page, 'property-laptop')
})

test('a service address on a subscription in Desk', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 1000 })
  await login(page, staff)
  await page.goto('/app/subscription?party=E2E%20Schedule%20Customer')
  await page.locator('.list-row-container a.ellipsis').first().click()
  await page.locator('.form-layout').waitFor()
  await page.locator('[data-fieldname="custom_service_address"]').first().scrollIntoViewIfNeeded()
  await shot(page, 'subscription-service-address-desk')
})
