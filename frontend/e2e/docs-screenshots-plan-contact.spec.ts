import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { login } from './helpers'

// My plan with the "Also tell someone about visits" form open (spec 061 Decision 20). Needs E2E_PLAN_PASSWORD and
// E2E_SCREENSHOT_DIR. Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const account = { email: 'plan-demo@example.com', password: process.env.E2E_PLAN_PASSWORD ?? '' }
test.skip(!directory || !account.password, 'E2E_SCREENSHOT_DIR and E2E_PLAN_PASSWORD are needed')
test.setTimeout(120_000)

for (const [name, width, height] of [['phone', 414, 896], ['laptop', 1280, 900]] as const) {
  test(`the also-notify form at ${width} px`, async ({ page }) => {
    execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_plan_seed.seed_plan'], {
      cwd: join(import.meta.dirname, '..', '..', '..', '..'),
      stdio: 'ignore',
    })
    mkdirSync(directory, { recursive: true })
    await page.setViewportSize({ width, height })
    await login(page, account)
    await page.goto('/portal/account/plan')
    await page.getByTestId('also-notify-open').click()
    await page.getByTestId('also-notify-name').fill('Thandi Dlamini')
    await page.getByTestId('also-notify-phone').fill('082 555 0111')
    await page.getByTestId('also-notify-agreed').check()
    await page.screenshot({ path: join(directory, `plan-also-notify-form-${name}-light.png`), fullPage: true })
    await page.getByTestId('also-notify-save').click()
    await expect(page.getByTestId('also-notify')).toContainText('Visit messages also go to Thandi Dlamini')
    await page.screenshot({ path: join(directory, `plan-also-notify-saved-${name}-light.png`), fullPage: true })
  })
}
