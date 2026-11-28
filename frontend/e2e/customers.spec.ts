import { expect, test } from '@playwright/test'
import { customer, login, multiple } from './helpers'

const switcher = (page: import('@playwright/test').Page) => page.getByRole('button', { name: 'Switch account' }).first()

test('a login with one customer sees no switcher', async ({ page }) => {
  test.skip(!customer.email, 'E2E_CUSTOMER_EMAIL is not set')
  await login(page, customer)
  await page.goto('/portal/account')
  await expect(page.getByRole('heading', { name: customer.name })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Switch account' })).toHaveCount(0)
})

test('a login with two customers switches between them', async ({ page }) => {
  test.skip(!multiple.email || !multiple.name || !multiple.otherName, 'E2E_MULTI_* is not set')
  await login(page, multiple)
  await page.goto('/portal/account')
  await expect(page.getByRole('heading', { name: multiple.name! })).toBeVisible()

  await switcher(page).click()
  await page.getByRole('menuitem', { name: multiple.otherName }).click()
  await expect(page.getByRole('heading', { name: multiple.otherName })).toBeVisible()

  // The choice is remembered on the server, so it survives a refresh
  await page.reload()
  await expect(page.getByRole('heading', { name: multiple.otherName })).toBeVisible()

  await switcher(page).click()
  await page.getByRole('menuitem', { name: multiple.name! }).click()
  await expect(page.getByRole('heading', { name: multiple.name! })).toBeVisible()
})
