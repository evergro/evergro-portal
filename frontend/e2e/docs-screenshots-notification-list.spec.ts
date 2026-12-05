import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'
import { customer, login } from './helpers'

// The notifications page and the desktop toast for docs/guides (specs 044 and 049). Runs only when E2E_SCREENSHOT_DIR is set, with the seeded demo
// notifications customer (never a real customer: the images are published).
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const site = process.env.E2E_SITE ?? 'evergro.local'
const account = { email: 'e2e-notifications@example.com', password: customer.password }
test.skip(!directory || !customer.password, 'E2E_SCREENSHOT_DIR and E2E_CUSTOMER_PASSWORD are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })
test.describe.configure({ mode: 'serial' })
test.beforeEach(() => {
  execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_notifications_seed.seed_showcase'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
  mkdirSync(directory, { recursive: true })
})

test('the list on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await login(page, account)
  await page.goto('/portal/notifications')
  await page.getByText('Payment failed').waitFor()
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, 'notification-list-phone-light.png') })
})

test('the page and a new notification on a laptop', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 })
  await login(page, account)
  await page.goto('/portal/schedule')
  await page.locator('[data-testid=notification-bell]:visible').click()
  await page.getByText('Payment failed').waitFor()
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, 'notification-page-laptop-light.png') })
  await page.waitForTimeout(1500)
  execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_notifications_seed.send_new_notification'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
  await page.getByTestId('notification-toast').waitFor({ timeout: 15_000 })
  await page.waitForTimeout(600)
  await page.screenshot({ path: join(directory, 'notification-toast-laptop-light.png') })
})
