import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test, type FrameLocator, type Page } from '@playwright/test'
import { customer, login } from './helpers'

// Payments screenshots for docs/guides. Runs only when E2E_SCREENSHOT_DIR is set, with the demo customer from
// portal.tests.e2e_seed.seed_payments (never a real customer: the images are published). No real charge is made.
// Then: uv run --no-project --with pillow python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !customer.email, 'E2E_SCREENSHOT_DIR and E2E_CUSTOMER_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

const phone = { width: 390, height: 844 }
const laptop = { width: 1280, height: 900 }

async function shot(page: Page, name: string, fullPage = false) {
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, `${name}-light.png`), fullPage })
}

async function open(page: Page, size: typeof phone, path: string) {
  await page.setViewportSize(size)
  await login(page, customer)
  await page.goto(path)
}

async function openCheckout(page: Page, size: typeof phone): Promise<FrameLocator> {
  await page.setViewportSize(size)
  await page.goto('/portal/account/payments/checkout')
  const checkout = page.frameLocator('[data-testid="checkout-frame"]')
  await checkout.getByText('Payment method').waitFor()
  return checkout
}

test('active card and transactions', async ({ page }) => {
  await open(page, phone, '/portal/account/payments/card')
  await page.getByText('•••• •••• •••• 4242').waitFor()
  await shot(page, 'card-phone')
  await page.goto('/portal/account/payments/transactions')
  await page.getByTestId('transaction').first().waitFor()
  await shot(page, 'transactions-phone', true)
  await page.setViewportSize(laptop)
  await shot(page, 'transactions-laptop')
})

test('checkout with the saved card, editing details, and the received screen', async ({ page }) => {
  // Two sizes, three states and a reload of the framed page
  test.setTimeout(90_000)
  await login(page, customer)
  await openCheckout(page, laptop)
  await shot(page, 'checkout-laptop')

  const checkout = await openCheckout(page, phone)
  await shot(page, 'checkout-phone', true)
  await checkout.getByText('Add a new card').click()
  await checkout.getByText("You'll enter your card in Paystack's secure window.").scrollIntoViewIfNeeded()
  await shot(page, 'checkout-new-card-phone', true)
  await checkout.getByRole('button', { name: 'Edit' }).click()
  await checkout.getByLabel('Mobile number').scrollIntoViewIfNeeded()
  await shot(page, 'checkout-details-phone', true)

  // The website's frappe.call posts to / and names the method in X-Frappe-CMD. Answered here: no real charge
  await page.route(
    (url) => url.pathname === '/',
    (route) =>
      route.request().headers()['x-frappe-cmd'] === 'frappe_paystack.api.pay_with_saved_card'
        ? route.fulfill({ json: { message: 'PSLOG' } })
        : route.fallback(),
  )
  await page.reload()
  const fresh = page.frameLocator('[data-testid="checkout-frame"]')
  await fresh.getByRole('button', { name: /^Pay R/ }).click()
  await page.getByText('Payment received').waitFor()
  await shot(page, 'checkout-paid-phone')
})

test('update the card with a card check', async ({ page }) => {
  // Paystack's window, answered here so no real card check is charged
  await page.route('https://js.paystack.co/v2/inline.js', (route) =>
    route.fulfill({
      contentType: 'application/javascript',
      body: 'window.PaystackPop = function () { return { newTransaction: function (o) { setTimeout(function () { o.onSuccess({ reference: o.reference }) }, 50) } } }',
    }),
  )
  await open(page, phone, '/portal/account/payments/card')
  await page.getByRole('button', { name: 'Update card' }).click()
  await page.getByTestId('card-notice').waitFor()
  await shot(page, 'card-check-notice-phone')
  await page.getByTestId('card-notice-continue').click()
  const check = page.frameLocator('[data-testid="card-check-frame"]')
  await check.getByText('Check your new card').waitFor()
  await check.getByRole('checkbox', { name: /charge this card automatically/s }).check()
  await shot(page, 'card-check-phone', true)
  await check.getByRole('button', { name: /^Pay R/ }).click()
  await page.getByText('Card updated').waitFor()
  await shot(page, 'card-updated-phone')
})

// The Billing date card for docs/guides/choose-your-payment-date.md. Both customers are demo data
test('billing date screenshots', async ({ page }) => {
  const { execFileSync } = await import('node:child_process')
  const bench = join(import.meta.dirname, '..', '..', '..', '..')
  const site = process.env.E2E_SITE ?? 'evergro.local'
  const run = (method: string, kwargs: object) =>
    execFileSync('bench', ['--site', site, 'execute', method, '--kwargs', JSON.stringify(kwargs)], { cwd: bench, stdio: 'ignore' })
  run('portal.tests.e2e_seed.set_billing_day', { day: '15', customer: customer.customerName })
  await open(page, phone, '/portal/account/payments')
  await page.getByRole('button', { name: 'Billing date' }).waitFor()
  await shot(page, 'billing-date-phone')
  await page.getByRole('button', { name: 'Billing date' }).click()
  await page.getByRole('grid', { name: 'Calendar dates' }).waitFor()
  await shot(page, 'billing-date-picker-phone')
})
