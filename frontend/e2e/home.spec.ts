import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

// Needs the demo data: bench --site evergro.local execute portal.tests.e2e_seed.seed_schedule
test.skip(!customer.email || !customer.name, 'E2E_CUSTOMER_* is not set')

test('Home greets the logged in person by first name from get_home', async ({ page }) => {
  await login(page, customer)
  const home = page.waitForResponse((response) => response.url().includes('portal.api.portal.get_home'))
  await page.goto('/portal')
  expect((await home).ok()).toBe(true)
  await expect(page.getByRole('heading', { level: 1 }).first()).toHaveText(`Hi ${customer.name!.split(' ')[0]}`)
})
