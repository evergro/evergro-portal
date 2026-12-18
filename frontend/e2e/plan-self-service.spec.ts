import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { login } from './helpers'

// Pause and cancel from Account > My plan (spec 061 Phase 6). Needs E2E_PLAN_PASSWORD, and makes its own plan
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
    await expect(page.getByTestId('plan-card')).toHaveCount(1)

    // Also tell one more person about visits: needs their name, a mobile number and the tick
    await page.getByTestId('also-notify-open').click()
    await page.getByTestId('also-notify-name').fill('Thandi Dlamini')
    await page.getByTestId('also-notify-phone').fill('082 555 0111')
    await page.getByTestId('also-notify-save').click()
    await expect(page.getByRole('alert')).toContainText('confirm that they agreed')
    await page.getByTestId('also-notify-agreed').check()
    await page.getByTestId('also-notify-save').click()
    await expect(page.getByTestId('also-notify')).toContainText('Visit messages also go to Thandi Dlamini')
    await page.reload()
    await expect(page.getByTestId('also-notify')).toContainText('Thandi Dlamini')

    await page.getByRole('button', { name: 'Pause', exact: true }).click()
    await expect(page).toHaveURL(/\/portal\/account\/plan\/pause\?plan=/)
    await page.getByTestId('pause-choice').nth(1).click()
    await expect(page.getByTestId('pause-confirm')).toContainText('R100 a month while paused (R200 in all)')
    await page.getByRole('button', { name: 'Confirm the pause' }).click()
    await expect(page.getByTestId('pause-done')).toBeVisible()
    await page.getByRole('link', { name: 'Back to my plan' }).click()
    await expect(page.getByTestId('plan-card')).toContainText('Paused from')

    // A pause that has not started can be taken back, and then it does not count as the year's pause
    await page.getByTestId('cancel-pause').click()
    await expect(page.getByTestId('plan-card')).not.toContainText('Paused from')
    await expect(page.getByRole('button', { name: 'Pause', exact: true })).toBeEnabled()
    await page.getByRole('button', { name: 'Pause', exact: true }).click()
    await page.getByTestId('pause-choice').nth(1).click()
    await page.getByRole('button', { name: 'Confirm the pause' }).click()
    await page.getByRole('link', { name: 'Back to my plan' }).click()
    await expect(page.getByTestId('plan-card')).toContainText('Paused from')
    // Once a year: the Pause button is no longer offered
    await expect(page.getByRole('button', { name: 'Pause', exact: true })).toBeDisabled()

    await page.getByRole('button', { name: 'Cancel', exact: true }).click()
    await expect(page).toHaveURL(/\/portal\/account\/plan\/cancel\?plan=/)
    await expect(page.getByTestId('cancel-pause-first')).toHaveCount(0)
    await page.getByLabel('Moving house').check()
    await page.getByRole('button', { name: 'Cancel my plan' }).click()
    await page.getByRole('button', { name: 'Yes, cancel' }).click()
    await expect(page.getByTestId('cancel-done')).toContainText('We keep visiting until')
    await page.goto('/portal/account/plan')
    await expect(page.getByTestId('plan-card')).toContainText('Your plan ends after')
  })
}
