import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'
import { customer, login } from './helpers'

// Spec 053 screenshots for docs/guides/pay-an-invoice.md: the checkout of an invoice that was amended with a late fee,
// opened with the old invoice number. Runs only when E2E_SCREENSHOT_DIR is set, with the demo customer. No charge is made.
// Then: uv run --no-project --with pillow python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !customer.email, 'E2E_SCREENSHOT_DIR and E2E_CUSTOMER_* are needed')
test.use({ deviceScaleFactor: 2 })

const sizes = { phone: { width: 414, height: 900 }, laptop: { width: 1280, height: 900 } }

for (const scheme of ['light', 'dark'] as const) {
  test.describe(scheme, () => {
    test.use({ colorScheme: scheme })

    for (const [size, viewport] of Object.entries(sizes)) {
      test(`checkout with a late fee on ${size}`, async ({ page }) => {
        const output = execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_amended_invoice'], {
          cwd: join(import.meta.dirname, '..', '..', '..', '..'),
          encoding: 'utf8',
        })
        const names = JSON.parse(output.trim().split('\n').at(-1)!)
        await page.setViewportSize(viewport)
        await login(page, customer)
        await page.goto(`/portal/account/payments/checkout?invoice=${names.old}`)
        const checkout = page.frameLocator('[data-testid="checkout-frame"]')
        await checkout.getByText('Late Fee').waitFor()
        mkdirSync(directory, { recursive: true })
        await page.mouse.move(0, 0)
        await page.waitForTimeout(800)
        await page.screenshot({ path: join(directory, `checkout-late-fee-${size}-${scheme}.png`), fullPage: true })
      })
    }
  })
}
