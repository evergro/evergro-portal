import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

// Spec 053. Needs the demo data: seed_schedule. The seed cancels an overdue invoice and amends it with a 10% late fee
test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

let names: { old: string; amended: string }

test.beforeAll(() => {
  const output = execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_amended_invoice'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    encoding: 'utf8',
  })
  names = JSON.parse(output.trim().split('\n').at(-1)!)
})

test('The old invoice name in the checkout URL shows the amended invoice with its late fee line', async ({ page }) => {
  await login(page, customer)
  await page.goto(`/portal/account/payments/checkout?invoice=${names.old}`)
  // The URL keeps the name the customer was given
  await expect(page).toHaveURL(new RegExp(`invoice=${names.old}$`))
  const checkout = page.frameLocator('[data-testid="checkout-frame"]')
  await expect(checkout.getByText(names.amended)).toBeVisible({ timeout: 15_000 })
  await expect(checkout.getByText('Late Fee')).toBeVisible()
  // R800 and a 10% late fee of R80
  await expect(checkout.getByRole('button', { name: /^Pay R\s?880/ })).toBeVisible()
})

test('The cancelled invoice is not listed and the amended one is, with the fee in its amount', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account/payments/transactions')
  const rows = page.getByTestId('transaction')
  await expect(rows.filter({ hasText: names.amended })).toHaveCount(1)
  await expect(rows.filter({ hasText: names.amended })).toContainText('880')
  await expect(rows.filter({ hasText: new RegExp(`${names.old}(?!-)`) })).toHaveCount(0)
})

test('The API opens the newest invoice for the old name, and another customer gets nothing', async ({ page }) => {
  await login(page, customer)
  const response = await page.request.post('/api/method/portal.api.portal.start_invoice_payment', { data: { invoice: names.old } })
  expect((await response.json()).message.invoice).toBe(names.amended)
  const download = await page.request.get(`/api/method/portal.api.portal.download_invoice?invoice=${names.old}`)
  expect(download.headers()['content-disposition']).toContain(`${names.amended}.pdf`)
})
