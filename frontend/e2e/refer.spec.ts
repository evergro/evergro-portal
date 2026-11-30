import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

// Three friends: active, paused (overdue) and not started (seeded on the site directly)
test.beforeAll(() => {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_referrals'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
})

test('Refer a friend shows the code, the link and one friend of each status', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account/refer')
  await expect(page.getByTestId('refer-percent')).toHaveText('10%')
  await expect(page.getByTestId('refer-friend')).toHaveCount(3)
  await expect(page.getByTestId('refer-friend').filter({ hasText: 'E2E Friend Active' })).toContainText('+10%')
  await expect(page.getByTestId('refer-friend').filter({ hasText: 'E2E Friend Paused' })).toContainText('overdue')
  await expect(page.getByTestId('refer-friend').filter({ hasText: 'E2E Friend Pending' })).toContainText('Not started')
  await expect(page.getByRole('main')).toContainText(/[A-Z]+\d{3}/)
})

test('The terms say what is discounted and when it pauses', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account/refer')
  await expect(page.getByTestId('refer-terms')).toContainText('standard visit')
  await expect(page.getByTestId('refer-terms')).toContainText('overdue')
})

test('The copy button says the code was copied', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account/refer')
  await page.getByRole('button', { name: 'Copy code' }).click()
  await expect(page.getByText('Referral code copied')).toBeVisible()
})
