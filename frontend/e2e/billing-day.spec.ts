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

const monthNames = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
const words = (date: Date) => `${date.getDate()} ${monthNames[date.getMonth()]} ${date.getFullYear()}`

// The next 25th, today included, as the picker words it
function nextTwentyFifth() {
  const now = new Date()
  const thisMonth = new Date(now.getFullYear(), now.getMonth(), 25)
  return words(thisMonth.getDate() >= now.getDate() ? thisMonth : new Date(now.getFullYear(), now.getMonth() + 1, 25))
}

const billingDate = (page: Page) => page.getByRole('button', { name: 'Billing date' })

test('Payments shows the next billing date an agent set in Desk, in words', async ({ page }) => {
  setBillingDayInDesk('25')
  await login(page, customer)
  await page.goto('/portal/account/payments')
  await expect(billingDate(page)).toHaveText(nextTwentyFifth())
})

test('Payments asks the customer to choose a billing date when none is set', async ({ page }) => {
  setBillingDayInDesk('')
  await login(page, customer)
  await page.goto('/portal/account/payments')
  await expect(billingDate(page)).toHaveText('Choose your billing date')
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
  giveCardAndClearDay('E2E Other Customer')
  await login(page, otherCustomer)
  await page.goto('/portal/account/payments')
  await billingDate(page).click()
  const cell = page.locator(`[data-value="${isoDate}"]`)
  for (let month = 0; month < 24 && !(await cell.count()); month++) {
    await page.getByRole('button', { name: 'next' }).first().click()
  }
  await cell.click()
}

test('A customer with a card picks a date, its day is saved, and a second change is refused', async ({ page }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  await pickDate(page, `${nextYear}-03-12`)
  await expect(billingDate(page)).toHaveText(/^\d{1,2} \w+ \d{4}$/)
  await expect(page.getByRole('alert').filter({ hasText: 'You can change it again on' })).toBeVisible()
  await expect(billingDate(page)).toBeDisabled()
  await page.reload()
  await expect(billingDate(page)).toContainText('12 ')
})

test('Picking the 31st means the last day of every month', async ({ page }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  await pickDate(page, `${nextYear}-01-31`)
  await page.reload()
  const text = (await billingDate(page).textContent()) ?? ''
  const [day, month, year] = text.split(' ')
  const lastDay = new Date(Number(year), monthNames.indexOf(month) + 1, 0).getDate()
  expect(Number(day)).toBe(lastDay)
})
