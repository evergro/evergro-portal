import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

// Needs the demo data: seed_schedule, then seed_payments (portal.tests.e2e_seed)
test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

test('Active Card shows the saved card without a cardholder name', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account/payments/card')
  await expect(page.getByText('•••• •••• •••• 4242')).toBeVisible()
  await expect(page.getByText('08/30')).toBeVisible()
  await expect(page.getByLabel('Visa')).toBeVisible()
  await expect(page.getByText('CARDHOLDER')).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Update card' })).toBeVisible()
})
