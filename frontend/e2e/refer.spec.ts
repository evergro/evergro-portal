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

// Dev runs on plain http, where the browser offers no share sheet and no Clipboard API. Pasting proves the copy really happened.
test('Share copies the link on plain http, and pasting gives the link', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read'])
  await login(page, customer)
  await page.goto('/portal/account/refer')
  expect(await page.evaluate(() => window.isSecureContext && 'share' in navigator)).toBe(false)
  await page.getByRole('button', { name: 'Share your referral link' }).click()
  await expect(page.getByText('Referral link copied')).toBeVisible()
  await page.evaluate(() => {
    const field = document.createElement('textarea')
    field.id = 'paste-here'
    document.body.appendChild(field)
  })
  await page.locator('#paste-here').focus()
  await page.keyboard.press('ControlOrMeta+V')
  await expect(page.locator('#paste-here')).toHaveValue(/\/refer\/[A-Z]+\d{3}$/)
})

test('When the copy fails the link is shown selected, with no Copied message', async ({ page }) => {
  await page.addInitScript(() => {
    document.execCommand = () => false
  })
  await login(page, customer)
  await page.goto('/portal/account/refer')
  await page.getByRole('button', { name: 'Share your referral link' }).click()
  await expect(page.getByTestId('refer-manual-copy')).toContainText('Press and hold to copy')
  await expect(page.getByLabel('Press and hold to copy')).toHaveValue(/\/refer\/[A-Z]+\d{3}$/)
  await expect(page.getByText('Referral link copied')).toHaveCount(0)
})

test('WhatsApp and SMS buttons carry the message and the link', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account/refer')
  await expect(page.getByTestId('refer-whatsapp')).toHaveAttribute('href', /^https:\/\/wa\.me\/\?text=.*refer%2F[A-Z]+\d{3}$/)
  await expect(page.getByTestId('refer-sms')).toHaveAttribute('href', /^sms:\?&body=.*refer%2F[A-Z]+\d{3}$/)
})
