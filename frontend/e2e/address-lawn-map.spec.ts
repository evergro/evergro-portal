import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { login, staff } from './helpers'

test.skip(!staff.email, 'E2E_STAFF_* is not set')

// Staff check the pin and the outline the customer drew on the Address form in Desk (spec 019, phase 3)
test('The Address form shows the pin and outline on a map, with the staff check', async ({ page }) => {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_lawn'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
  const pageErrors: string[] = []
  page.on('pageerror', (error) => pageErrors.push(error.message))
  await login(page, staff)
  await page.goto('/app/address/E2E%20Schedule%20Customer-Billing')
  await expect(page.locator('.portal-lawn-map')).toBeVisible({ timeout: 30_000 })
  await expect(page.locator('.portal-lawn-map').getByText('Report a map error')).toBeVisible({ timeout: 30_000 })
  await expect(page.locator('[data-fieldname="custom_lawn_verified"]').first()).toBeVisible()
  expect(pageErrors).toEqual([])
})
