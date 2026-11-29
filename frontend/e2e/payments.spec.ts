import { expect, test } from '@playwright/test'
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
