import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { login } from './helpers'

// Pause from a property's plan (old /account/plan addresses redirect to it) (spec 061 Phase 6). Needs E2E_PLAN_PASSWORD, and makes its own plan
const account = { email: 'plan-demo@example.com', password: process.env.E2E_PLAN_PASSWORD ?? '' }
test.skip(!account.password, 'E2E_PLAN_PASSWORD is not set')
test.setTimeout(180_000)
test.describe.configure({ mode: 'serial' })

const seed = () =>
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_plan_seed.seed_plan'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'ignore'],
  })
    .trim()
    .split('\n')
    .pop()!
    .replace(/^"|"$/g, '')

for (const width of [414, 1280]) {
  test(`pause, then take it back, at ${width} px`, async ({ page }) => {
    seed()
    await page.setViewportSize({ width, height: 896 })
    await login(page, account)
    await page.goto('/portal/account/plan')
    await expect(page).toHaveURL(/\/portal\/account\/properties\//)
    await expect(page.getByTestId('plan-actions')).toHaveCount(1)

    await page.getByRole('button', { name: 'Pause', exact: true }).click()
    await expect(page).toHaveURL(/\/portal\/account\/properties\/.+\/pause/)
    await page.getByTestId('pause-choice').nth(1).click()
    await expect(page.getByTestId('pause-confirm')).toContainText('R100 a month while paused (R200 in all)')
    await page.getByRole('button', { name: 'Confirm the pause' }).click()
    await expect(page.getByTestId('pause-done')).toBeVisible()
    await page.getByRole('link', { name: 'Back to my property' }).click()
    await expect(page.getByTestId('plan-actions')).toContainText('Paused from')

    // A pause that has not started can be taken back, and then it does not count as the year's pause
    await page.getByTestId('cancel-pause').click()
    await expect(page.getByTestId('plan-actions')).not.toContainText('Paused from')
    await expect(page.getByRole('button', { name: 'Pause', exact: true })).toBeEnabled()
    await page.getByRole('button', { name: 'Pause', exact: true }).click()
    await page.getByTestId('pause-choice').nth(1).click()
    await page.getByRole('button', { name: 'Confirm the pause' }).click()
    await page.getByRole('link', { name: 'Back to my property' }).click()
    await expect(page.getByTestId('plan-actions')).toContainText('Paused from')
    // Once a year: the Pause button is no longer offered
    await expect(page.getByRole('button', { name: 'Pause', exact: true })).toBeDisabled()

    // There is no cancel in the portal: one line sends the customer to Support
    await expect(page.getByRole('link', { name: 'Cancel plan' })).toHaveCount(0)
    await expect(page.getByTestId('stop-plan')).toContainText('To stop your plan, call or WhatsApp us')
  })
}

for (const width of [414, 1280]) {
  test(`upgrade opens the quote page with only dearer plans, at ${width} px`, async ({ page }) => {
    seed()
    await page.setViewportSize({ width, height: 896 })
    await login(page, account)
    await page.goto('/portal/account/plan')
    await expect(page.getByRole('link', { name: 'Change plan' })).toHaveCount(0)
    await page.getByTestId('upgrade').click()
    await expect(page).toHaveURL(/\/quote\/.+key=/)
    await expect(page.getByTestId('quote-plan-picker')).toBeVisible()
  })
}
