import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'
import { customer, login } from './helpers'

// Notification screenshots for docs/guides. Runs only when E2E_SCREENSHOT_DIR is set, with the demo customer
// (never a real customer: the images are published).
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !customer.email, 'E2E_SCREENSHOT_DIR and E2E_CUSTOMER_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

test('notifications on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await login(page, customer)
  mkdirSync(directory, { recursive: true })
  await page.goto('/portal/account/notifications')
  await page.getByText('WhatsApp').waitFor()
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, 'notifications-phone-light.png') })
  await page.goto('/portal/account/notifications/email')
  await page.getByText('Promotions').waitFor()
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, 'notifications-email-phone-light.png') })
})
