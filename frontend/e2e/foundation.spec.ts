import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

test.skip(!customer.email || !customer.name, 'E2E_CUSTOMER_EMAIL and E2E_CUSTOMER_NAME are not set')

test('the portal header shows the real customer name from the API', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal')
  await expect(page.locator('header').getByText(customer.name!)).toBeVisible()
})

test('the built page carries the CSRF token', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal')
  expect(await page.evaluate(() => (window as any).csrf_token)).toMatch(/\w{10,}/)
})
