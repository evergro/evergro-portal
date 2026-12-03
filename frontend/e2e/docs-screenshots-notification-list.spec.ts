import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'
import { customer, login } from './helpers'

// The bell's list for docs/guides (spec 044). Runs only when E2E_SCREENSHOT_DIR is set, with the seeded demo
// notifications customer (never a real customer: the images are published).
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const site = process.env.E2E_SITE ?? 'evergro.local'
const account = { email: 'e2e-notifications@example.com', password: customer.password }
test.skip(!directory || !customer.password, 'E2E_SCREENSHOT_DIR and E2E_CUSTOMER_PASSWORD are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })
test.describe.configure({ mode: 'serial' })
test.beforeEach(() => {
  execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_notifications_seed.seed_notifications'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
  mkdirSync(directory, { recursive: true })
})

test('the list on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await login(page, account)
  await page.goto('/portal/notifications')
  await page.getByText("We're coming tomorrow").waitFor()
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, 'notification-list-phone-light.png') })
})

test('the side panel on a laptop', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 })
  await login(page, account)
  await page.goto('/portal/schedule')
  await page.locator('[data-testid=notification-bell]:visible').click()
  await page.getByTestId('notification-panel').getByText("We're coming tomorrow").waitFor()
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, 'notification-panel-laptop-light.png') })
})
