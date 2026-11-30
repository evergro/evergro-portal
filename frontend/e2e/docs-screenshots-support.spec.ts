import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'
import { customer, login } from './helpers'

// Support screenshot for docs/guides. Runs only when E2E_SCREENSHOT_DIR is set, with the demo customer and the demo numbers
// from portal.tests.e2e_seed.set_support_numbers (never a real customer: the images are published).
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !customer.email, 'E2E_SCREENSHOT_DIR and E2E_CUSTOMER_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

test('support on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await login(page, customer)
  await page.goto('/portal/support')
  await page.getByTestId('support-whatsapp').waitFor()
  mkdirSync(directory, { recursive: true })
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, 'support-phone-light.png') })
})
