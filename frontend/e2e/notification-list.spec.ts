import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { customer, login } from './helpers'

// The bell's list (spec 044): the page on a phone, the side panel on a desktop, tap to read, Mark all read.
// The seed makes four notifications for e2e-notifications@example.com through the real events (three unread).
const site = process.env.E2E_SITE ?? 'evergro.local'
const account = { email: 'e2e-notifications@example.com', password: customer.password }
const phone = { width: 414, height: 896 }
const laptop = { width: 1280, height: 900 }

test.skip(!customer.password, 'E2E_CUSTOMER_PASSWORD is needed')
test.describe.configure({ mode: 'serial' })
test.setTimeout(90_000)
test.beforeEach(() => {
  execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_notifications_seed.seed_notifications'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
})

async function open(page: Page, size: { width: number; height: number }, path = '/portal') {
  await page.setViewportSize(size)
  await login(page, account)
  await page.goto(path)
}

test('on a phone the bell shows the count and opens the list in groups', async ({ page }) => {
  await open(page, phone)
  const bell = page.locator('[data-testid=notification-bell]:visible')
  await expect(bell).toContainText('3')
  await bell.click()
  await expect(page).toHaveURL(/\/portal\/notifications$/)
  const list = page.getByTestId('notifications-page')
  await expect(list.getByTestId('notifications-new')).toHaveText('3 new')
  await expect(list.getByRole('heading', { name: 'Today' })).toBeVisible()
  await expect(list.getByRole('heading', { name: 'This week' })).toBeVisible()
  await expect(list.getByRole('heading', { name: 'Earlier' })).toBeVisible()
  await expect(list).toContainText("We're coming tomorrow")
})

test('tapping a row marks it read and opens its screen', async ({ page }) => {
  await open(page, phone, '/portal/notifications')
  const row = page.getByRole('button', { name: /We're coming tomorrow/ })
  await expect(row).toHaveAttribute('data-read', 'false')
  await row.click()
  await expect(page).toHaveURL(/\/portal\/schedule\/SV-/)
  await page.goto('/portal/notifications')
  await expect(page.getByTestId('notifications-new')).toHaveText('2 new')
  await expect(page.getByRole('button', { name: /We're coming tomorrow/ })).toHaveAttribute('data-read', 'true')
})

test('Mark all read clears the count', async ({ page }) => {
  await open(page, phone, '/portal/notifications')
  await page.getByTestId('notifications-mark-all').click()
  await expect(page.getByTestId('notifications-new')).toHaveText('All read')
  await page.reload()
  await expect(page.getByTestId('notifications-new')).toHaveText('All read')
})

test('on a desktop the bell opens a side panel that Escape and an outside click close', async ({ page }) => {
  await open(page, laptop)
  const bell = page.locator('[data-testid=notification-bell]:visible')
  await bell.click()
  const panel = page.getByTestId('notification-panel')
  await expect(panel).toBeVisible()
  await expect(page).toHaveURL(/\/portal$/)
  await expect(panel.getByTestId('notifications-new')).toHaveText('3 new')
  await page.keyboard.press('Escape')
  await expect(panel).toBeHidden()
  await bell.click()
  await expect(panel).toBeVisible()
  await page.getByTestId('notification-panel-backdrop').click({ position: { x: 600, y: 400 } })
  await expect(panel).toBeHidden()
  await bell.click()
  await panel.getByRole('button', { name: /Visit completed/ }).click()
  await expect(panel).toBeHidden()
  await expect(page).toHaveURL(/\/portal\/schedule\/SV-/)
})
