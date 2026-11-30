import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

// Needs the demo data (seed_schedule, seed_payments)
test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

// What an agent does in Desk, done on the site directly (the E2E staff login cannot write a Customer)
function setBillingDayInDesk(day: string) {
  execFileSync(
    'bench',
    ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.set_billing_day', '--kwargs', JSON.stringify({ day, customer: customer.customerName })],
    { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' },
  )
}

test('Payments shows the payment date an agent set in Desk', async ({ page }) => {
  setBillingDayInDesk('25')
  await login(page, customer)
  await page.goto('/portal/account/payments')
  await expect(page.getByTestId('payment-date-row')).toContainText('The 25th of every month')
})

test('Payments says when each invoice is made without a payment date', async ({ page }) => {
  setBillingDayInDesk('')
  await login(page, customer)
  await page.goto('/portal/account/payments')
  await expect(page.getByTestId('payment-date-row')).toContainText('When each invoice is made')
})
