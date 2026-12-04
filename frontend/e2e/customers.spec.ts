import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { customer, login, multiple } from './helpers'

const accountMenu = (page: Page) => page.getByRole('button', { name: 'Account menu' }).first()
const currentRow = (page: Page, name: string) => page.getByRole('menuitem', { name: new RegExp(name) })
const hasMultiple = Boolean(multiple.email && multiple.name && multiple.firstCustomer && multiple.secondCustomer)

// The last chosen customer is remembered per person; a run that stopped half way must not decide where the next starts
test.beforeEach(() => {
  if (!hasMultiple) return
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.clear_active_customer'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
})

// On a laptop the person and the customer are at the bottom of the side nav
const sidebarCustomer = (page: Page) => page.locator('aside').getByRole('button', { name: 'Account menu' })

test.describe('laptop width', () => {
  test('a login with one customer sees the customer in the menu, with no arrow and nothing to switch', async ({ page }) => {
    test.skip(!customer.email || !customer.customerName, 'E2E_CUSTOMER_* is not set')
    await login(page, customer)
    await page.goto('/portal/account')
    await expect(page.getByRole('heading', { name: customer.name! })).toBeVisible()
    await expect(sidebarCustomer(page)).toContainText(customer.customerName!)
    await accountMenu(page).click()
    const row = currentRow(page, customer.customerName!)
    await expect(row).toContainText('Current customer')
    await expect(row).not.toHaveAttribute('aria-haspopup', 'menu')
    await expect(page.getByRole('menuitem', { name: 'Account' })).toHaveCount(0)
    await expect(page.getByRole('menuitem', { name: 'Log out' })).toBeVisible()
  })

  test('with two customers the current one has an arrow and hovering it lists them to switch', async ({ page }) => {
    test.skip(!hasMultiple, 'E2E_MULTI_* is not set')
    await login(page, multiple)
    await page.goto('/portal/account')
    await expect(page.getByRole('heading', { name: multiple.name })).toBeVisible()
    await expect(sidebarCustomer(page)).toContainText(multiple.firstCustomer)

    await accountMenu(page).click()
    const row = currentRow(page, multiple.firstCustomer)
    await expect(row).toContainText('Current customer')
    await expect(row).toHaveAttribute('aria-haspopup', 'menu')
    await row.hover()
    await expect(page.getByRole('menuitem', { name: multiple.secondCustomer })).toBeVisible()
    await page.getByRole('menuitem', { name: multiple.secondCustomer }).click()

    // The screen is covered while it loads, then shows the new customer. The person's name does not change.
    await expect(sidebarCustomer(page)).toContainText(multiple.secondCustomer)
    await expect(page.getByRole('status')).toHaveCount(0)
    await expect(page.getByRole('heading', { name: multiple.name })).toBeVisible()
    await expect(page.getByRole('dialog')).toHaveCount(0)

    // The choice is remembered on the server, so it survives a refresh
    await page.reload()
    await expect(sidebarCustomer(page)).toContainText(multiple.secondCustomer)

    await accountMenu(page).click()
    await currentRow(page, multiple.secondCustomer).hover()
    await page.getByRole('menuitem', { name: multiple.firstCustomer }).click()
    await expect(sidebarCustomer(page)).toContainText(multiple.firstCustomer)
  })

  test('the Account screen does not repeat the customer the side nav shows', async ({ page }) => {
    test.skip(!hasMultiple, 'E2E_MULTI_* is not set')
    await login(page, multiple)
    await page.goto('/portal/account')
    await expect(page.getByRole('heading', { name: multiple.name })).toBeVisible()
    await expect(page.getByTestId('customer-name').filter({ visible: true })).toHaveCount(0)
    await expect(page.getByText('Current customer', { exact: true }).filter({ visible: true })).toHaveCount(0)
  })

  test('the greeting uses the person, not the customer', async ({ page }) => {
    test.skip(!hasMultiple, 'E2E_MULTI_* is not set')
    await login(page, multiple)
    await page.goto('/portal')
    await expect(page.getByRole('heading', { level: 1 }).first()).toHaveText(`Hi ${multiple.name.split(' ')[0]}`)
  })
})

test.describe('phone width', () => {
  test.use({ viewport: { width: 390, height: 800 } })

  test('Account has no customer line under "customer since" and shows the current customer once', async ({ page }) => {
    test.skip(!customer.email || !customer.customerName, 'E2E_CUSTOMER_* is not set')
    await login(page, customer)
    await page.goto('/portal/account')
    await expect(page.getByRole('heading', { name: customer.name! })).toBeVisible()
    await expect(page.getByTestId('customer-name')).toHaveCount(1)
    await expect(page.getByTestId('customer-select')).toContainText('Current customer')
    await expect(page.getByTestId('customer-select')).toContainText(customer.customerName!)
    // One customer: nothing to open
    await expect(page.getByRole('button', { name: 'Change customer' })).toHaveCount(0)
  })

  test('with two customers a dropdown on Account lists them and one tap changes it', async ({ page }) => {
    test.skip(!hasMultiple, 'E2E_MULTI_* is not set')
    await login(page, multiple)
    await page.goto('/portal/account')
    await expect(page.getByTestId('customer-name')).toHaveText(multiple.firstCustomer)
    await page.getByRole('button', { name: 'Change customer' }).click()
    await page.getByRole('menuitem', { name: multiple.secondCustomer }).click()
    await expect(page.getByTestId('customer-name')).toHaveText(multiple.secondCustomer)
    await expect(page.getByRole('status')).toHaveCount(0)
    await page.getByRole('button', { name: 'Change customer' }).click()
    await page.getByRole('menuitem', { name: multiple.firstCustomer }).click()
    await expect(page.getByTestId('customer-name')).toHaveText(multiple.firstCustomer)
  })

  test('the avatar menu on Home also lets the customer be changed', async ({ page }) => {
    test.skip(!hasMultiple, 'E2E_MULTI_* is not set')
    await login(page, multiple)
    await page.goto('/portal')
    await page.getByText('Maybe later').click({ timeout: 3000 }).catch(() => {})
    await accountMenu(page).click()
    await currentRow(page, multiple.firstCustomer).click()
    await expect(page.getByRole('menuitem', { name: multiple.secondCustomer })).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(page.getByTestId('customer-name').first()).toHaveText(multiple.firstCustomer)
  })
})
