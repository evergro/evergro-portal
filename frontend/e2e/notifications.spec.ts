import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

function clearSettings() {
  execFileSync(
    'bench',
    ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.clear_notification_settings', '--kwargs', JSON.stringify({ customer: customer.customerName })],
    { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' },
  )
}

test.beforeEach(async ({ page }) => {
  clearSettings()
  await login(page, customer)
})

test('Both channels open with the default switches', async ({ page }) => {
  await page.goto('/portal/account/notifications')
  await page.getByText('Emails').click()
  await expect(page.getByRole('checkbox', { name: 'Visit reminders' })).toBeChecked()
  await expect(page.getByRole('checkbox', { name: 'Promotions' })).not.toBeChecked()
  await page.goto('/portal/account/notifications/whatsapp')
  await expect(page.getByRole('checkbox', { name: 'Payment receipts and reminders' })).toBeChecked()
  await expect(page.getByTestId('notifications-save')).toBeDisabled()
})

test('A changed switch is saved and survives a refresh', async ({ page }) => {
  await page.goto('/portal/account/notifications/email')
  await page.getByText('Promotions').click()
  await page.getByTestId('notifications-save').click()
  await expect(page.getByText('Preference saved')).toBeVisible()
  await page.reload()
  await expect(page.getByRole('checkbox', { name: 'Promotions' })).toBeChecked()
  await page.goto('/portal/account/notifications/whatsapp')
  await expect(page.getByRole('checkbox', { name: 'Promotions' })).not.toBeChecked()
})

test('Leaving with an unsaved change asks first', async ({ page }) => {
  await page.goto('/portal/account/notifications/email')
  await page.getByText('Visit reminders').click()
  await page.getByRole('link', { name: 'Support' }).first().click()
  const dialog = page.getByRole('dialog', { name: 'Leave without saving?' })
  await expect(dialog).toBeVisible()
  await dialog.getByRole('button', { name: 'Keep editing' }).click()
  await expect(page).toHaveURL(/notifications\/email$/)
  await page.getByRole('link', { name: 'Support' }).first().click()
  await page.getByRole('dialog').getByRole('button', { name: 'Leave' }).click()
  await expect(page).toHaveURL(/\/portal\/support$/)
})
