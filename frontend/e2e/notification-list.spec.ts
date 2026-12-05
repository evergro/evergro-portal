import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { customer, login } from './helpers'

// The notifications page (spec 049): one page on both widths, chips, an action under each row, Mark all read, and on a
// desktop a toast when a new row arrives. The seed makes four notifications for e2e-notifications@example.com through
// the real events (three unread).
const site = process.env.E2E_SITE ?? 'evergro.local'
const account = { email: 'e2e-notifications@example.com', password: customer.password }
const phone = { width: 414, height: 896 }
const laptop = { width: 1280, height: 900 }
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', method], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' })

test.skip(!customer.password, 'E2E_CUSTOMER_PASSWORD is needed')
test.describe.configure({ mode: 'serial' })
test.setTimeout(90_000)
test.beforeEach(() => bench('portal.tests.e2e_notifications_seed.seed_notifications'))

async function open(page: Page, size: { width: number; height: number }, path = '/portal') {
  await page.setViewportSize(size)
  await login(page, account)
  await page.goto(path)
}

test('on a phone the bell shows the count and opens the list in Today and Earlier', async ({ page }) => {
  await open(page, phone)
  const bell = page.locator('[data-testid=notification-bell]:visible')
  await expect(bell).toContainText('3')
  await bell.click()
  await expect(page).toHaveURL(/\/portal\/notifications$/)
  const list = page.getByTestId('notifications-page')
  await expect(list.getByTestId('notifications-new')).toHaveText('3 unread')
  await expect(list.getByRole('heading', { name: 'Today' })).toBeVisible()
  await expect(list.getByRole('heading', { name: 'Earlier' })).toBeVisible()
  await expect(list).toContainText("We're coming tomorrow")
  await expect(list).toContainText('Pay now')
})

test('a chip filters the list and stays in the address', async ({ page }) => {
  await open(page, phone, '/portal/notifications')
  await page.getByTestId('notifications-chip-billing').click()
  await expect(page).toHaveURL(/kind=billing/)
  const list = page.getByTestId('notifications-page')
  await expect(list).toContainText('Invoice ready')
  await expect(list).not.toContainText("We're coming tomorrow")
  await page.reload()
  await expect(page.getByTestId('notifications-chip-billing')).toHaveAttribute('aria-selected', 'true')
  await page.getByTestId('notifications-chip-offers').click()
  await expect(page.getByTestId('notifications-empty')).toBeVisible()
})

test('the action marks the row read and opens its screen', async ({ page }) => {
  await open(page, phone, '/portal/notifications')
  const row = page.getByRole('button', { name: /We're coming tomorrow/ })
  await expect(row).toHaveAttribute('data-read', 'false')
  await expect(row).toContainText('View visit')
  await row.click()
  await expect(page).toHaveURL(/\/portal\/schedule\/SV-/)
  await page.goto('/portal/notifications')
  await expect(page.getByTestId('notifications-new')).toHaveText('2 unread')
  await expect(page.getByRole('button', { name: /We're coming tomorrow/ })).toHaveAttribute('data-read', 'true')
  await page.getByRole('button', { name: /Invoice ready/ }).click()
  await expect(page).toHaveURL(/\/portal\/account\/payments\/checkout\?invoice=/)
})

test('Mark all read says you are all caught up and hides itself', async ({ page }) => {
  await open(page, phone, '/portal/notifications')
  await page.getByTestId('notifications-mark-all').click()
  await expect(page.getByTestId('notifications-new')).toHaveText("You're all caught up")
  await expect(page.getByTestId('notifications-mark-all')).toBeHidden()
  await page.reload()
  await expect(page.getByTestId('notifications-new')).toHaveText("You're all caught up")
  await page.getByTestId('notifications-settings').click()
  await expect(page).toHaveURL(/\/portal\/account\/notifications$/)
})

test('on a desktop the side menu opens the page, and a new notification shows a toast', async ({ page }) => {
  await open(page, laptop)
  await page.locator('[data-testid=notification-bell]:visible').click()
  await expect(page).toHaveURL(/\/portal\/notifications$/)
  await expect(page.getByTestId('notifications-new')).toHaveText('3 unread')
  // The socket joins the login's room once connected; give it a moment before the row is written
  await page.waitForTimeout(1500)
  bench('portal.tests.e2e_notifications_seed.send_new_notification')
  const toast = page.getByTestId('notification-toast')
  await expect(toast).toBeVisible({ timeout: 15_000 })
  await expect(toast).toContainText('Visit moved to Thursday')
  await expect(page.getByTestId('notifications-new')).toHaveText('4 unread')
  await toast.getByTestId('notification-toast-action').click()
  await expect(page).toHaveURL(/\/portal\/schedule\/SV-/)
  await expect(toast).toBeHidden()
})

test('a phone gets no toast, only the count', async ({ page }) => {
  await open(page, phone, '/portal/notifications')
  await page.waitForTimeout(1500)
  bench('portal.tests.e2e_notifications_seed.send_new_notification')
  await expect(page.getByTestId('notifications-new')).toHaveText('4 unread', { timeout: 15_000 })
  await expect(page.getByTestId('notification-toast')).toBeHidden()
})
