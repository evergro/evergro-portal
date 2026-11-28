import { expect, test, type Page } from '@playwright/test'
import type { HomeData } from '../src/types'
import { customer, login, otherCustomer, type Account } from './helpers'

// Needs the demo data: bench --site evergro.local execute portal.tests.e2e_seed.seed_schedule
test.skip(!customer.email || !customer.name, 'E2E_CUSTOMER_* is not set')

async function openHome(page: Page, account: Account): Promise<HomeData> {
  await login(page, account)
  await page.goto('/portal')
  // The same session asks get_home, so the test knows which visits the cards should show
  const response = await page.request.get('/api/method/portal.api.portal.get_home')
  expect(response.ok()).toBe(true)
  return (await response.json()).message
}

test('Home greets the logged in person by first name from get_home', async ({ page }) => {
  await openHome(page, customer)
  await expect(page.getByRole('heading', { level: 1 }).first()).toHaveText(`Hi ${customer.name!.split(' ')[0]}`)
})

test('Home shows the next and the last visit', async ({ page }) => {
  const home = await openHome(page, customer)
  expect(home.nextVisit?.status).toBe('Upcoming')
  expect(home.lastVisit?.status).toBe('Completed')
  const next = page.getByTestId('next-visit')
  await expect(next).toContainText(home.nextVisit!.date)
  await expect(next).toContainText(home.nextVisit!.timeWindow)
  const last = page.getByTestId('last-visit')
  await expect(last).toContainText(home.lastVisit!.date)
  await expect(last).toContainText('Completed')
})

test('Home says so when nothing is booked', async ({ page }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  const home = await openHome(page, otherCustomer)
  expect(home.nextVisit).toBeNull()
  await expect(page.getByTestId('next-visit')).toContainText('Nothing booked yet')
  await expect(page.getByTestId('last-visit')).toContainText(home.lastVisit!.date)
})
