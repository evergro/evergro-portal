import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type FrameLocator, type Page } from '@playwright/test'
import type { Transaction } from '../src/types'
import { customer, login } from './helpers'

// Needs the demo data: seed_schedule, then seed_payments (portal.tests.e2e_seed)
test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

// The home tests remove the saved card (make_new_member), so put the demo card and invoices back before these run
test.beforeAll(() => {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_payments'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
})

test('Active card shows the saved card without a cardholder name', async ({ page }) => {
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
  // Overdue is covered by the backend tests: a hand check may have paid the overdue demo invoice
  expect(transactions.map((row) => row.status)).toEqual(expect.arrayContaining(['Paid', 'Due']))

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
  await checkout.getByText('Add a new card').click()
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
  // The checkout is a whole web page in a frame, which can take longer than the default wait
  await expect(checkout.getByText(unpaid.id)).toBeVisible({ timeout: 30_000 })
  await payWithNewCard(checkout)
  await expect(page.getByText('Payment received')).toBeVisible()
  await expect(page.getByText(`Your payment for invoice ${unpaid.id} is recorded.`)).toBeVisible()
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
  await page.getByText('Pay current invoice').click()
  await expect(page).toHaveURL(/\/portal\/account\/payments\/checkout\?invoice=/)
  await expect(page.getByTestId('checkout-frame')).toBeVisible()
})

// The server call that charges the saved card, answered here so no real charge is made
async function mockSavedCardCharge(page: Page, outcome: 'success' | 'declined') {
  // The website's frappe.call posts to / and names the method in the X-Frappe-CMD header
  await page.route(
    (url) => url.pathname === '/',
    async (route) => {
      if (route.request().headers()['x-frappe-cmd'] !== 'frappe_paystack.api.pay_with_saved_card') return route.fallback()
      if (outcome === 'success') return route.fulfill({ json: { message: 'PSLOG' } })
      return route.fulfill({
        status: 417,
        json: { _server_messages: JSON.stringify([JSON.stringify({ message: 'The saved card was declined: Insufficient funds' })]) },
      })
    },
  )
}

test('The logged-in customer pays with their saved card in one tap, with no Paystack window', async ({ page }) => {
  await mockPaystack(page, 'error')
  await mockSavedCardCharge(page, 'success')
  await login(page, customer)
  const { checkout } = await openUnpaidInvoice(page)
  const savedCard = checkout.getByRole('radio').first()
  await expect(savedCard).toBeChecked()
  await expect(checkout.getByText('•••• 4242')).toBeVisible()
  await expect(checkout.getByText('Expires 08/30')).toBeVisible()
  await expect(checkout.getByText('Save my card details')).toHaveCount(0)
  await checkout.getByRole('button', { name: /^Pay R/ }).click()
  await expect(page.getByText('Payment received')).toBeVisible()
})

test('A declined saved card keeps the customer on the checkout', async ({ page }) => {
  await mockSavedCardCharge(page, 'declined')
  await login(page, customer)
  const { checkout } = await openUnpaidInvoice(page)
  await checkout.getByRole('button', { name: /^Pay R/ }).click()
  await expect(checkout.getByRole('status')).toContainText('The saved card was declined: Insufficient funds')
  await expect(page.getByText('Payment received')).toHaveCount(0)
})

test('A guest with the payment link sees no saved card', async ({ page, browser }) => {
  await login(page, customer)
  const { checkout } = await openUnpaidInvoice(page)
  const src = await page.getByTestId('checkout-frame').getAttribute('src')
  await expect(checkout.getByText('•••• 4242')).toBeVisible()
  const guest = await browser.newPage()
  await guest.goto(src!.replace('?embed=1', ''))
  await expect(guest.getByText('Add a new card')).toBeVisible()
  await expect(guest.getByText('•••• 4242')).toHaveCount(0)
  await guest.close()
})

test('The logged-in customer edits their details at checkout and they are kept', async ({ page }) => {
  await login(page, customer)
  const { checkout } = await openUnpaidInvoice(page)
  await checkout.getByRole('button', { name: 'Edit' }).click()
  // The demo details are put back at the end, so other tests and hand checks see what the seed made
  const found = await readPayerDetails(checkout)
  try {
    await fillPayerDetails(checkout, {
      Email: 'e2e-schedule@example.com',
      'Mobile number': '0821234567',
      'Billing address': '1 Checkout Test Street',
      City: 'Checkout City',
      'Postal code': '9999',
    })
    await expect(checkout.getByText('1 Checkout Test Street, Checkout City, 9999')).toBeVisible()
    await expect(checkout.getByText(/821234567/)).toBeVisible()

    await page.reload()
    const reloaded = page.frameLocator('[data-testid="checkout-frame"]')
    await expect(reloaded.getByText(/821234567/)).toBeVisible({ timeout: 15_000 })
    await expect(reloaded.getByText('e2e-schedule@example.com')).toBeVisible()
  } finally {
    const again = page.frameLocator('[data-testid="checkout-frame"]')
    await again.getByRole('button', { name: 'Edit' }).click()
    await fillPayerDetails(again, found)
  }
  const restored = page.frameLocator('[data-testid="checkout-frame"]')
  await expect(restored.getByText(found['Billing address'])).toBeVisible()
})

const PAYER_FIELDS = ['Email', 'Mobile number', 'Billing address', 'City', 'Postal code'] as const

async function readPayerDetails(checkout: FrameLocator) {
  const values: Record<string, string> = {}
  for (const label of PAYER_FIELDS) values[label] = await checkout.getByLabel(label).inputValue()
  return values
}

async function fillPayerDetails(checkout: FrameLocator, values: Record<string, string>) {
  for (const label of PAYER_FIELDS) await checkout.getByLabel(label).fill(values[label])
  await checkout.getByRole('button', { name: 'Save details' }).click()
  await expect(checkout.getByRole('button', { name: 'Save details' })).toHaveCount(0)
}

test('Update card runs a card check in the portal and says the card was updated', async ({ page }) => {
  await mockPaystack(page, 'success')
  await login(page, customer)
  await page.goto('/portal/account/payments/card')
  await page.getByRole('button', { name: 'Update card' }).click()
  // Adding or changing a card is a R1 payment, and the screen says so before Paystack opens (spec 041)
  await expect(page.getByTestId('card-notice')).toContainText('We save a card by charging R1 to it. The R1 comes off your next invoice.')
  await expect(page.getByTestId('card-notice')).toContainText('Pay R 1.00')
  await page.getByRole('button', { name: 'Pay R1 to change your card' }).click()
  const check = page.frameLocator('[data-testid="card-check-frame"]')
  await expect(check.getByText('Check your new card')).toBeVisible()
  await expect(check.getByText('Card check', { exact: true })).toBeVisible()
  // A card check is for a new card, so the saved one is not offered and the card is always kept
  await expect(check.getByText('•••• 4242')).toHaveCount(0)
  await expect(check.getByText('Save my card details')).toHaveCount(0)
  // Saving a card needs the owner's consent wording ticked (frappe_paystack spec 007)
  await expect(check.getByRole('button', { name: /^Pay R/ })).toBeDisabled()
  await check.getByRole('checkbox', { name: /charge this card automatically.*overdue/s }).check()
  await check.getByRole('button', { name: /^Pay R/ }).click()
  await expect(page.getByText('Card updated')).toBeVisible()
})

test('Without a card, Payments starts with Add a card, which says it is a R1 check, and the card page says Pay R1 to add your card', async ({ page }) => {
  // No card for this test only: the read is answered in the browser, so the demo card stays. Frappe sends no
  // `message` at all when a method returns None, so the answer is an empty object, as the server gives it
  await page.route('**/api/method/portal.api.portal.get_payment_method*', (route) => route.fulfill({ json: {} }))
  await page.setViewportSize({ width: 414, height: 896 })
  await login(page, customer)
  await page.goto('/portal/account/payments')
  const prompt = page.getByTestId('payments-add-card')
  await expect(prompt).toContainText('A R1 card check saves it')
  // Nothing sits in an empty band above it on a phone
  expect((await prompt.boundingBox())!.y).toBeLessThan(140)
  await prompt.click()
  await expect(page).toHaveURL(/\/payments\/card$/)
  await page.getByTestId('card-add').click()
  await expect(page.getByRole('button', { name: 'Pay R1 to add your card' })).toBeVisible()
})
