import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test, type Page } from '@playwright/test'
import { login, multiple, staff } from './helpers'

const noCustomer = { email: process.env.E2E_NOCUSTOMER_EMAIL ?? '', password: process.env.E2E_NOCUSTOMER_PASSWORD ?? '' }

// Takes the screenshots for docs/guides. It only runs when E2E_SCREENSHOT_DIR is set, and it needs demo logins:
// a person with two customers (E2E_MULTI_*) and a staff login. Never use real customers: the images are published.
// Then: uv run --no-project --with pillow python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !multiple.email || !staff.email, 'E2E_SCREENSHOT_DIR, E2E_MULTI_* and E2E_STAFF_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

const phone = { width: 390, height: 800 }
const laptop = { width: 1280, height: 720 }

async function shot(page: Page, name: string) {
  mkdirSync(directory, { recursive: true })
  await page.waitForTimeout(500)
  await page.screenshot({ path: join(directory, `${name}-light.png`) })
}

async function dismissOffer(page: Page) {
  await page.getByText('Maybe later').click({ timeout: 3000 }).catch(() => {})
}

test('login page', async ({ page }) => {
  await page.setViewportSize(phone)
  await page.goto('/login')
  await shot(page, 'login-phone')
  await page.setViewportSize(laptop)
  await shot(page, 'login-laptop')
})

test('home, account and the menus on a laptop', async ({ page }) => {
  await page.setViewportSize(laptop)
  await login(page, multiple)
  await page.goto('/portal')
  await page.getByRole('button', { name: 'Account menu' }).waitFor()
  await dismissOffer(page)
  await shot(page, 'home-laptop')
  await page.getByRole('button', { name: 'Account menu' }).click()
  await shot(page, 'account-menu-laptop')
  await page.getByRole('menuitem', { name: /Current customer/ }).hover()
  await page.getByRole('menuitem', { name: multiple.secondCustomer }).waitFor()
  await shot(page, 'switch-customer-menu-laptop')
  await page.getByRole('menuitem', { name: 'Log out' }).click()
  await shot(page, 'log-out-confirm-laptop')
  await page.getByRole('button', { name: 'Cancel' }).click()
  await page.goto('/portal/account')
  await page.getByRole('heading', { name: multiple.name }).waitFor()
  await shot(page, 'account-laptop')
})

test('home, account and the menu on a phone', async ({ page }) => {
  await page.setViewportSize(phone)
  await login(page, multiple)
  await page.goto('/portal')
  await page.getByRole('button', { name: 'Account menu' }).waitFor()
  await dismissOffer(page)
  await shot(page, 'home-phone')
  await page.getByRole('button', { name: 'Account menu' }).click()
  await shot(page, 'account-menu-phone')
  await page.keyboard.press('Escape')
  await page.goto('/portal/account')
  await page.getByTestId('customer-select').waitFor()
  await shot(page, 'account-phone')
  await page.getByRole('button', { name: 'Change customer' }).click()
  await shot(page, 'switch-customer-phone')
  await page.keyboard.press('Escape')
  await page.goto('/portal/this-page-does-not-exist')
  await page.getByRole('heading', { name: "We can't find that page" }).waitFor()
  await shot(page, 'not-found-phone')
})

test('staff link a login to a customer in Desk', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 })
  await login(page, staff)
  await page.goto('/app/customer/Demo%20Gardens')
  await page.getByRole('tab', { name: 'Portal Users' }).click()
  await page.getByText('Customer Portal Users').first().waitFor()
  await shot(page, 'customer-portal-users-desk')
})

test('a login with no customer', async ({ page }) => {
  test.skip(!noCustomer.email, 'E2E_NOCUSTOMER_EMAIL is not set')
  await page.setViewportSize(phone)
  await login(page, noCustomer)
  await page.getByRole('alert').filter({ hasText: 'not linked to a customer account' }).waitFor()
  await shot(page, 'not-linked-phone')
})
