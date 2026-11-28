import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test, type Page } from '@playwright/test'
import { customer, login, staff } from './helpers'

// Schedule screenshots for docs/guides. Runs only when E2E_SCREENSHOT_DIR is set, with the demo customer from
// portal.tests.e2e_seed (never a real customer: the images are published) and a staff login for Desk.
// Then: uv run --no-project --with pillow python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !customer.email || !staff.email, 'E2E_SCREENSHOT_DIR, E2E_CUSTOMER_* and E2E_STAFF_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

const phone = { width: 390, height: 844 }
const laptop = { width: 1280, height: 900 }

async function shot(page: Page, name: string, fullPage = false) {
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, `${name}-light.png`), fullPage })
}

async function openSchedule(page: Page, size: typeof phone, path = '/portal/schedule') {
  await page.setViewportSize(size)
  await login(page, customer)
  await page.goto(path)
  await page.getByTestId('visit-list').locator('article').first().waitFor()
  await page.getByText('Maybe later').click({ timeout: 1000 }).catch(() => {})
}

test('schedule on a laptop', async ({ page }) => {
  await openSchedule(page, laptop)
  await page.getByTestId('visit-detail').waitFor()
  await shot(page, 'schedule-laptop')
  await page.getByRole('tab', { name: 'calendar' }).click()
  await page.getByTestId('schedule-calendar').locator('button[data-day]').first().waitFor()
  const completed = page.getByTestId('schedule-calendar').locator('button[aria-label$="Completed"]').last()
  await completed.click()
  await page.getByTestId('visit-detail').getByRole('img', { name: /before/i }).waitFor()
  await shot(page, 'schedule-visit-laptop')
})

test('schedule on a phone', async ({ page }) => {
  await openSchedule(page, phone)
  const completed = page.getByTestId('visit-list').locator('article').filter({ hasText: 'Completed' }).first()
  await completed.locator('a').first().click()
  await completed.getByTestId('visit-preview').waitFor()
  await completed.evaluate((element) => element.scrollIntoView({ block: 'start' }))
  await shot(page, 'schedule-list-phone')
  await page.getByRole('tab', { name: 'calendar' }).click()
  await page.getByTestId('schedule-calendar').locator('button[data-day]').first().waitFor()
  await shot(page, 'schedule-calendar-phone')
  await page.getByTestId('schedule-calendar').locator('button[data-day]').first().click()
  await page.getByTestId('visit-detail').waitFor()
  await shot(page, 'visit-phone', true)
})

test('a service visit in Desk', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 1000 })
  await login(page, staff)
  await page.goto('/app/service-visit?customer=E2E%20Schedule%20Customer&status=Completed')
  await page.locator('.list-row-container a.ellipsis').first().click()
  await page.locator('.form-layout').waitFor()
  await page.getByText('Crew and budget').scrollIntoViewIfNeeded()
  await shot(page, 'service-visit-desk')
})
