import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { login } from './helpers'

// Pause and cancel from a property's plan (old /account/plan addresses redirect to it) (spec 061 Phase 6). Needs E2E_PLAN_PASSWORD, and makes its own plan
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
  test(`pause, then cancel, at ${width} px`, async ({ page }) => {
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

    await page.getByRole('link', { name: 'Cancel plan' }).click()
    await expect(page).toHaveURL(/\/portal\/account\/properties\/.+\/cancel/)
    await expect(page.getByTestId('cancel-pause-first')).toHaveCount(0)
    // The cancel button stays off until a reason is picked, and Keep my plan is the clear primary action
    await expect(page.getByRole('button', { name: 'Cancel my plan' })).toBeDisabled()
    await expect(page.getByRole('link', { name: 'Keep my plan' })).toBeVisible()
    await page.getByLabel('Moving house').check()
    await page.getByRole('button', { name: 'Cancel my plan' }).click()
    await page.getByRole('button', { name: 'Yes, cancel' }).click()
    await expect(page.getByTestId('cancel-done')).toContainText('We keep visiting until')
    await page.goto('/portal/account/plan')
    await expect(page.getByTestId('plan-actions')).toContainText('Your plan ends after')
  })
}

for (const width of [414, 1280]) {
  test(`change plan, with a before and after, at ${width} px`, async ({ page }) => {
    seed()
    await page.setViewportSize({ width, height: 896 })
    await login(page, account)
    await page.goto('/portal/account/plan')
    await page.getByRole('link', { name: 'Change plan' }).click()
    await expect(page).toHaveURL(/\/change/)
    // Grouped by how often, the current plan is marked and cannot be picked again
    await expect(page.getByRole('region', { name: /Every week/ })).toBeVisible()
    await expect(page.getByRole('region', { name: /Every 2 weeks/ })).toBeVisible()
    await expect(page.getByText('Your plan now')).toBeVisible()
    await expect(page.getByTestId('change-choice').filter({ hasText: 'Your plan now' })).toBeDisabled()
    await page.getByTestId('change-choice').filter({ hasNotText: 'Your plan now' }).first().click()
    const confirm = page.getByTestId('change-confirm')
    await expect(confirm).toContainText('Now')
    await expect(confirm).toContainText('New')
    await page.getByRole('button', { name: 'Choose again' }).click()
    await page.getByTestId('change-choice').filter({ hasNotText: 'Your plan now' }).first().click()
    await page.getByRole('button', { name: 'Confirm the change' }).click()
    await expect(page.getByTestId('change-done')).toContainText('Your plan will change')
    await page.getByRole('link', { name: 'Back to my property' }).click()
    await expect(page.getByTestId('plan-actions')).toContainText('Your plan changes on')
    await expect(page.getByRole('button', { name: 'Change plan' })).toBeDisabled()
  })
}
