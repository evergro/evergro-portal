import { expect, test, type Page } from '@playwright/test'
import { customer, login, multiple } from './helpers'

const switcher = (page: Page) => page.getByRole('button', { name: 'Switch customer' }).first()
const customerName = (page: Page) => page.getByTestId('customer-name').first()

test('a login with one customer sees the customer under their name and no menu', async ({ page }) => {
  test.skip(!customer.email || !customer.customerName, 'E2E_CUSTOMER_* is not set')
  await login(page, customer)
  await page.goto('/portal/account')
  await expect(page.getByRole('heading', { name: customer.name! })).toBeVisible()
  await expect(customerName(page)).toHaveText(customer.customerName!)
  await expect(page.getByRole('button', { name: 'Switch customer' })).toHaveCount(0)
})

test('a person with two customers keeps their name and switches the customer under it', async ({ page }) => {
  test.skip(!multiple.email || !multiple.name || !multiple.firstCustomer || !multiple.secondCustomer, 'E2E_MULTI_* is not set')
  await login(page, multiple)
  await page.goto('/portal/account')
  await expect(page.getByRole('heading', { name: multiple.name })).toBeVisible()
  await expect(customerName(page)).toHaveText(multiple.firstCustomer)

  await switcher(page).click()
  await page.getByRole('menuitem', { name: multiple.secondCustomer }).click()
  await expect(customerName(page)).toHaveText(multiple.secondCustomer)
  await expect(page.getByRole('status')).toHaveCount(0)
  await expect(page.getByRole('heading', { name: multiple.name })).toBeVisible()

  // The choice is remembered on the server, so it survives a refresh
  await page.reload()
  await expect(customerName(page)).toHaveText(multiple.secondCustomer)

  await switcher(page).click()
  await page.getByRole('menuitem', { name: multiple.firstCustomer }).click()
  await expect(customerName(page)).toHaveText(multiple.firstCustomer)
})

test('the greeting uses the person, not the customer', async ({ page }) => {
  test.skip(!multiple.email || !multiple.name, 'E2E_MULTI_* is not set')
  await login(page, multiple)
  await page.goto('/portal')
  await expect(page.getByRole('heading', { level: 1 }).first()).toHaveText(`Hi ${multiple.name.split(' ')[0]}`)
})
