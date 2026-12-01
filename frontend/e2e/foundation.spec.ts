import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

const hasCustomer = Boolean(customer.email && customer.name)

test('the side nav shows the real name of the person from the API', async ({ page }) => {
  test.skip(!hasCustomer, 'E2E_CUSTOMER_EMAIL and E2E_CUSTOMER_NAME are not set')
  await login(page, customer)
  await page.goto('/portal')
  await expect(page.locator('aside').getByText(customer.name!)).toBeVisible()
})

test('the built page carries the CSRF token', async ({ page }) => {
  test.skip(!hasCustomer, 'E2E_CUSTOMER_EMAIL and E2E_CUSTOMER_NAME are not set')
  await login(page, customer)
  await page.goto('/portal')
  expect(await page.evaluate(() => (window as any).csrf_token)).toMatch(/\w{10,}/)
})

test('a deep link and a refresh load the scripts and the right name', async ({ page }) => {
  test.skip(!hasCustomer, 'E2E_CUSTOMER_EMAIL and E2E_CUSTOMER_NAME are not set')
  const failedAssets: string[] = []
  page.on('response', (response) => {
    if (response.url().includes('/assets/') && response.status() >= 400) failedAssets.push(response.url())
  })
  await login(page, customer)
  await page.goto('/portal/account/profile')
  await expect(page.locator('aside').getByText(customer.name!)).toBeVisible()
  await page.reload()
  await expect(page.locator('aside').getByText(customer.name!)).toBeVisible()
  expect(failedAssets).toEqual([])
})

test('a guest at the old /promo is sent to the offer page', async ({ page }) => {
  const response = await page.goto('/promo')
  expect(response?.status()).toBe(200)
  await expect(page).toHaveURL(/\/offer\/spring-special$/)
  await expect(page.locator('#root')).not.toBeEmpty()
})

test('a guest at a flow step without an address is sent to the address step', async ({ page }) => {
  await page.goto('/start/locate')
  await expect(page).toHaveURL(/\/offer\/spring-special\/address$/)
})

test('the existing summer special page is still served', async ({ page }) => {
  const response = await page.goto('/promo/summer-special')
  expect(response?.status()).toBe(200)
  await expect(page.locator('#root')).toHaveCount(0)
})
