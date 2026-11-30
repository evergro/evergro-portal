import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'
import { customer, login } from './helpers'

// Refer a friend screenshots for docs/guides. Runs only when E2E_SCREENSHOT_DIR is set, with the demo customer after seed_referrals.
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !customer.email, 'E2E_SCREENSHOT_DIR and E2E_CUSTOMER_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

for (const [name, size] of [['phone', { width: 390, height: 844 }], ['laptop', { width: 1280, height: 900 }]] as const) {
  test(`refer a friend on a ${name}`, async ({ page }) => {
    await page.setViewportSize(size)
    await login(page, customer)
    await page.goto('/portal/account/refer')
    await page.getByTestId('refer-terms').waitFor()
    mkdirSync(directory, { recursive: true })
    await page.waitForTimeout(800)
    await page.screenshot({ path: join(directory, `refer-${name}-light.png`), fullPage: name === 'phone' })
  })
}
