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

const billingDate = (page: Page) => page.getByRole('button', { name: 'Billing date' })

test('Payments shows the next billing date an agent set in Desk, in words', async ({ page }) => {
  setBillingDayInDesk('25')
  await login(page, customer)
  await page.goto('/portal/account/payments')
  await expect(billingDate(page)).toHaveText('25th of the month')
})

test('Payments asks the customer to choose a billing date when none is set', async ({ page }) => {
  setBillingDayInDesk('')
  await login(page, customer)
  await page.goto('/portal/account/payments')
  await expect(billingDate(page)).toHaveText('Choose your billing date')
})

test('On the last day of a month the calendar opens on the next month, where the days can be picked', async ({ page }) => {
  setBillingDayInDesk('')
  await page.clock.install({ time: new Date('2026-11-30T10:00:00') })
  await login(page, customer)
  await page.goto('/portal/account/payments')
  await billingDate(page).click()
  await expect(page.getByRole('button', { name: 'cycle-calendar-view' })).toContainText('Dec 2026')
})

function giveCardAndClearDay(customerName: string) {
  execFileSync(
    'bench',
    ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.give_card_and_clear_billing_day', '--kwargs', JSON.stringify({ customer: customerName })],
    { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' },
  )
}

// A date in a month far enough ahead to be after tomorrow whenever the test runs
const nextYear = new Date().getFullYear() + 1

async function pickDate(page: Page, isoDate: string) {
  await billingDate(page).click()
  const cell = page.locator(`[data-value="${isoDate}"]`)
  for (let month = 0; month < 24 && !(await cell.count()); month++) {
    await page.getByRole('button', { name: 'next' }).first().click()
  }
  await cell.click()
}

async function openPaymentsWithCard(page: Page) {
  giveCardAndClearDay('E2E Other Customer')
  await login(page, otherCustomer)
  await page.goto('/portal/account/payments')
}

test('A customer with a card picks a date twice in a row and both are saved, shown as the day', async ({ page }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  await openPaymentsWithCard(page)
  await pickDate(page, `${nextYear}-03-12`)
  await expect(billingDate(page)).toHaveText('12th of the month')
  await pickDate(page, `${nextYear}-03-22`)
  await expect(billingDate(page)).toHaveText('22nd of the month')
  await expect(page.getByRole('alert').filter({ hasText: /\S/ })).toHaveCount(0)
  await page.reload()
  await expect(billingDate(page)).toHaveText('22nd of the month')
})

test('Picking the 31st means the last day of the month', async ({ page }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  await openPaymentsWithCard(page)
  await pickDate(page, `${nextYear}-01-31`)
  await expect(billingDate(page)).toHaveText('Last day of the month')
  await page.reload()
  await expect(billingDate(page)).toHaveText('Last day of the month')
})
