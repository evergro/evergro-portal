import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

test.skip(!customer.email, 'E2E_CUSTOMER_EMAIL is not set')

test('an expired session on /portal/schedule ends on /login', async ({ page, context }) => {
  await login(page, customer)
  await page.goto('/portal/schedule')
  // A reply still on its way would set the session cookie again
  await page.waitForLoadState('networkidle')
  await context.clearCookies()
  // The next profile request answers 403 and the app sends the user to login. It can happen before or after this click.
  await page.getByRole('link', { name: 'Home' }).first().click({ timeout: 3000 }).catch(() => {})
  await expect(page).toHaveURL(/\/login\?redirect-to=%2Fportal(%2Fschedule)?$/)
})

test('logout from the account page ends on / and /portal then needs login', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account')
  await page.getByRole('button', { name: 'Account menu' }).click()
  await page.getByRole('menuitem', { name: 'Log out' }).click()
  await page.getByRole('button', { name: 'Log out' }).last().click()
  await expect(page).toHaveURL(/\/$/)
  await page.goto('/portal')
  await expect(page).toHaveURL(/\/login\?redirect-to=(%2F|\/)portal/)
})

test('a login with no customer sees a clear message, not a login loop', async ({ page }) => {
  const noCustomer = { email: process.env.E2E_NOCUSTOMER_EMAIL ?? '', password: process.env.E2E_NOCUSTOMER_PASSWORD ?? '' }
  test.skip(!noCustomer.email, 'E2E_NOCUSTOMER_EMAIL is not set')
  let navigations = 0
  page.on('framenavigated', (frame) => {
    if (frame === page.mainFrame()) navigations += 1
  })
  await login(page, noCustomer)
  await expect(page.getByRole('alert').filter({ hasText: 'not linked to a customer account' })).toBeVisible()
  await page.waitForTimeout(2000)
  expect(navigations).toBeLessThan(5)
  await page.getByRole('button', { name: 'Log out' }).click()
  await expect(page).toHaveURL(/\/$/)
})
