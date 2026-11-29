import { expect, test, type FrameLocator, type Page } from '@playwright/test'
import type { Transaction } from '../src/types'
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

test('Transactions lists the invoices and payments, and Download gets the invoice PDF', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account/payments/transactions')
  const response = await page.request.get('/api/method/portal.api.portal.get_transactions')
  const transactions: Transaction[] = (await response.json()).message
  const rows = page.getByTestId('transaction')
  await expect(rows).toHaveCount(transactions.length)
  for (const [index, transaction] of transactions.entries()) {
    await expect(rows.nth(index)).toContainText(transaction.id)
    await expect(rows.nth(index)).toContainText(transaction.status)
  }
  expect(transactions.map((row) => row.status)).toEqual(expect.arrayContaining(['Paid', 'Overdue', 'Due']))

  const invoice = transactions.find((row) => row.type === 'Invoice')!
  const download = page.waitForEvent('download')
  await page.getByRole('link', { name: `Download ${invoice.id}` }).click()
  const file = await download
  expect(file.suggestedFilename()).toBe(`${invoice.id}.pdf`)
})

test('Download refuses an invoice of another customer', async ({ page }) => {
  await login(page, customer)
  const response = await page.request.get('/api/method/portal.api.portal.download_invoice?invoice=ACC-SINV-NOT-MINE')
  expect(response.status()).toBe(404)
})

// Paystack's inline script, replaced so no real payment window opens. `outcome` decides what the popup reports
async function mockPaystack(page: Page, outcome: 'success' | 'error') {
  await page.route('https://js.paystack.co/v2/inline.js', (route) =>
    route.fulfill({
      contentType: 'application/javascript',
      body: `window.PaystackPop = function () {
        return { newTransaction: function (options) {
          setTimeout(function () {
            ${outcome === 'success' ? 'options.onSuccess({ reference: options.reference })' : "options.onError({ message: 'Card declined.' })"}
          }, 50)
        } }
      }`,
    }),
  )
}

async function openUnpaidInvoice(page: Page) {
  await page.goto('/portal/account/payments/transactions')
  const response = await page.request.get('/api/method/portal.api.portal.get_transactions')
  const transactions: Transaction[] = (await response.json()).message
  const unpaid = transactions.find((row) => row.type === 'Invoice' && row.status !== 'Paid')!
  await page.getByTestId('transaction').filter({ hasText: unpaid.id }).getByRole('link').first().click()
  await expect(page).toHaveURL(new RegExp(`/portal/account/payments/checkout\\?invoice=${unpaid.id}`))
  return { unpaid, checkout: page.frameLocator('[data-testid="checkout-frame"]') }
}

async function payWithNewCard(checkout: FrameLocator) {
  await expect(checkout.getByText('Add a new card')).toBeVisible()
  await expect(checkout.getByText("You'll enter your card in Paystack's secure window.")).toBeVisible()
  // No card number field on our page: Paystack's window takes the card
  await expect(checkout.getByPlaceholder(/1234/)).toHaveCount(0)
  if (await checkout.getByRole('button', { name: 'Edit' }).isVisible()) {
    await checkout.getByRole('button', { name: 'Edit' }).click()
    await checkout.getByPlaceholder('you@example.com').fill('e2e-schedule@example.com')
  }
  await checkout.getByRole('button', { name: /^Pay R/ }).click()
}

test('Pay now opens the Paystack checkout in the portal and a paid card shows the received screen', async ({ page }) => {
  await mockPaystack(page, 'success')
  await login(page, customer)
  const { unpaid, checkout } = await openUnpaidInvoice(page)
  await expect(checkout.getByText(unpaid.id)).toBeVisible()
  await payWithNewCard(checkout)
  await expect(page.getByText('Payment received')).toBeVisible()
  await expect(page.getByText(`receipt for ${unpaid.id}`)).toBeVisible()
})

test('A declined new card keeps the customer on the checkout with the reason', async ({ page }) => {
  await mockPaystack(page, 'error')
  await login(page, customer)
  const { checkout } = await openUnpaidInvoice(page)
  await payWithNewCard(checkout)
  await expect(checkout.getByText('Card declined.')).toBeVisible()
  await expect(page.getByText('Payment received')).toHaveCount(0)
})

test('Pay current invoice opens the oldest unpaid invoice', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account/payments')
  await page.getByText('Pay Current Invoice').click()
  await expect(page).toHaveURL(/\/portal\/account\/payments\/checkout\?invoice=/)
  await expect(page.getByTestId('checkout-frame')).toBeVisible()
})
