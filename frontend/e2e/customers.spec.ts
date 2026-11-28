import { expect, test, type Page } from '@playwright/test'
import { customer, login, multiple } from './helpers'

const accountMenu = (page: Page) => page.getByRole('button', { name: 'Account menu' }).first()
const customerName = (page: Page) => page.getByTestId('customer-name').first()
const hasMultiple = Boolean(multiple.email && multiple.name && multiple.firstCustomer && multiple.secondCustomer)

test('a login with one customer sees the customer under their name and no switch', async ({ page }) => {
  test.skip(!customer.email || !customer.customerName, 'E2E_CUSTOMER_* is not set')
  await login(page, customer)
  await page.goto('/portal/account')
  await expect(page.getByRole('heading', { name: customer.name! })).toBeVisible()
  await expect(customerName(page)).toHaveText(customer.customerName!)
  await expect(page.getByText('Your customers')).toHaveCount(0)
  await accountMenu(page).click()
  await expect(page.getByRole('menuitem', { name: new RegExp(customer.customerName!) })).toContainText('Current customer')
  await expect(page.getByRole('menuitem', { name: 'Account' })).toBeVisible()
  await expect(page.getByRole('menuitem', { name: 'Log out' })).toBeVisible()
  await expect(page.getByRole('menuitem', { name: 'Switch customer' })).toHaveCount(0)
})

const switchTo = async (page: Page, name: string) => {
  await accountMenu(page).click()
  await page.getByRole('menuitem', { name: 'Switch customer' }).click()
  await page.getByRole('dialog', { name: 'Switch customer' }).getByRole('button', { name }).click()
}

test('a person with two customers switches from the account menu and keeps their name', async ({ page }) => {
  test.skip(!hasMultiple, 'E2E_MULTI_* is not set')
  await login(page, multiple)
  await page.goto('/portal/account')
  await expect(page.getByRole('heading', { name: multiple.name })).toBeVisible()
  await expect(customerName(page)).toHaveText(multiple.firstCustomer)

  await accountMenu(page).click()
  await expect(page.getByRole('menuitem', { name: new RegExp(multiple.firstCustomer) })).toContainText('Current customer')
  await page.keyboard.press('Escape')
  await switchTo(page, multiple.secondCustomer)
  await expect(customerName(page)).toHaveText(multiple.secondCustomer)
  await expect(page.getByRole('status')).toHaveCount(0)
  await expect(page.getByRole('heading', { name: multiple.name })).toBeVisible()

  // The choice is remembered on the server, so it survives a refresh
  await page.reload()
  await expect(customerName(page)).toHaveText(multiple.secondCustomer)

  await switchTo(page, multiple.firstCustomer)
  await expect(customerName(page)).toHaveText(multiple.firstCustomer)
})

test('the switch popup can be closed without switching', async ({ page }) => {
  test.skip(!hasMultiple, 'E2E_MULTI_* is not set')
  await login(page, multiple)
  await page.goto('/portal/account')
  await accountMenu(page).click()
  await page.getByRole('menuitem', { name: 'Switch customer' }).click()
  await page.getByRole('dialog', { name: 'Switch customer' }).getByRole('button', { name: 'Cancel' }).click()
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(customerName(page)).toHaveText(multiple.firstCustomer)
})

test.describe('phone width', () => {
  test.use({ viewport: { width: 390, height: 800 } })

  test('the Account screen lists the customers and one tap switches', async ({ page }) => {
    test.skip(!hasMultiple, 'E2E_MULTI_* is not set')
    await login(page, multiple)
    await page.goto('/portal/account')
    await expect(page.getByRole('button', { name: multiple.firstCustomer, pressed: true })).toBeVisible()
    await page.getByRole('button', { name: multiple.secondCustomer, pressed: false }).click()
    await expect(page.getByRole('button', { name: multiple.secondCustomer, pressed: true })).toBeVisible()
    await page.getByRole('button', { name: multiple.firstCustomer, pressed: false }).click()
    await expect(page.getByRole('button', { name: multiple.firstCustomer, pressed: true })).toBeVisible()
  })
})

test('on a laptop the Account screen does not repeat the customers the side nav offers', async ({ page }) => {
  test.skip(!hasMultiple, 'E2E_MULTI_* is not set')
  await login(page, multiple)
  await page.goto('/portal/account')
  await expect(page.getByRole('heading', { name: multiple.name })).toBeVisible()
  await expect(page.getByText('Your customers')).toBeHidden()
})

test('the greeting uses the person, not the customer', async ({ page }) => {
  test.skip(!hasMultiple, 'E2E_MULTI_* is not set')
  await login(page, multiple)
  await page.goto('/portal')
  await expect(page.getByRole('heading', { level: 1 }).first()).toHaveText(`Hi ${multiple.name.split(' ')[0]}`)
})
