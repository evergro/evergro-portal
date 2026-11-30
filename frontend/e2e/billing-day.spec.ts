import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { customer, login, otherCustomer } from './helpers'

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
  await expect(page.getByTestId('payment-date-current')).toContainText('on the 25th of every month')
})

test('Payments says when each invoice is made without a payment date', async ({ page }) => {
  setBillingDayInDesk('')
  await login(page, customer)
  await page.goto('/portal/account/payments')
  await expect(page.getByTestId('payment-date-current')).toContainText('when each invoice is made')
})

function giveCardAndClearDay(customerName: string) {
  execFileSync(
    'bench',
    ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.give_card_and_clear_billing_day', '--kwargs', JSON.stringify({ customer: customerName })],
    { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' },
  )
}

// A date far enough ahead to be after tomorrow whenever the test runs
const nextYear = new Date().getFullYear() + 1

async function pickDate(page: Page, isoDate: string) {
  giveCardAndClearDay('E2E Other Customer')
  await login(page, otherCustomer)
  await page.goto('/portal/account/payments')
  await page.getByTestId('payment-date-input').fill(isoDate)
}

test('A customer with a card picks a date, its day is saved, and a second change is refused', async ({ page }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  await pickDate(page, `${nextYear}-03-12`)
  await expect(page.getByTestId('payment-date-current')).toContainText('on the 12th of every month')
  await expect(page.getByTestId('payment-date-reason')).toContainText('You can change it again on')
  await expect(page.getByTestId('payment-date-input')).toBeDisabled()
  await page.reload()
  await expect(page.getByTestId('payment-date-current')).toContainText('on the 12th of every month')
})

test('Picking the 31st means the last day of every month', async ({ page }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  await pickDate(page, `${nextYear}-01-31`)
  await expect(page.getByTestId('payment-date-current')).toContainText('on the last day of every month')
})
