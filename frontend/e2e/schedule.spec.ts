import { expect, test, type Page } from '@playwright/test'
import { customer, login, otherCustomer } from './helpers'

// Needs the demo data: bench --site evergro.local execute portal.tests.e2e_seed.seed_schedule
// with E2E_CUSTOMER_PASSWORD and E2E_OTHER_PASSWORD set, and E2E_CUSTOMER_EMAIL=e2e-schedule@example.com
test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

const phone = { width: 390, height: 844 }
const laptop = { width: 1280, height: 900 }
const list = (page: Page) => page.getByTestId('visit-list')
const detail = (page: Page) => page.getByTestId('visit-detail')
const card = (page: Page, status: string) => list(page).locator('article').filter({ hasText: status }).first()

async function openSchedule(page: Page, size: { width: number; height: number }) {
  await page.setViewportSize(size)
  await login(page, customer)
  await page.goto('/portal/schedule')
  await expect(list(page)).toBeVisible()
}

test.describe('laptop', () => {
  test('shows the next visit beside the list, and a picked visit loads there with its own URL', async ({ page }) => {
    await openSchedule(page, laptop)
    await expect(detail(page)).toContainText('Upcoming')
    // An upcoming visit has no arrival yet, so it shows the time window
    await expect(detail(page)).toContainText('Time window')
    await expect(detail(page)).not.toContainText('Arrived')
    await card(page, 'Completed').locator('a').first().click()
    await expect(page).toHaveURL(/\/portal\/schedule\/SV-/)
    await expect(detail(page)).toContainText('Arrived')
    await expect(list(page)).toBeVisible()
    await expect(page.getByRole('button', { name: 'Go back' })).toBeHidden()
    const url = page.url()
    await page.reload()
    await expect(detail(page)).toContainText('Arrived')
    expect(page.url()).toBe(url)
    await expect(list(page).locator('a[aria-current="true"]')).toHaveCount(1)
  })

  test('a skipped visit shows why', async ({ page }) => {
    await openSchedule(page, laptop)
    await card(page, 'Skipped').locator('a').first().click()
    await expect(detail(page)).toContainText('Why we skipped')
    await expect(detail(page)).toContainText('gate was locked')
  })
})

test('filters narrow the list and stay after a refresh and after picking a visit', async ({ page }) => {
  await openSchedule(page, laptop)
  await page.getByTestId('visit-filters').getByRole('combobox').first().click()
  await page.getByRole('option', { name: 'Completed' }).click()
  await expect(page).toHaveURL(/status=Completed/)
  await expect(list(page).locator('article')).not.toHaveCount(0)
  await expect(list(page)).not.toContainText('Upcoming')
  await expect(list(page)).not.toContainText('Skipped')
  await page.reload()
  await expect(list(page)).not.toContainText('Skipped')
  await card(page, 'Completed').locator('a').first().click()
  await expect(page).toHaveURL(/\/portal\/schedule\/SV-.*status=Completed/)
  await expect(list(page)).not.toContainText('Upcoming')
})

test.describe('phone', () => {
  test('a list card expands into a preview, and View more opens the visit full screen with Back', async ({ page }) => {
    await openSchedule(page, phone)
    await expect(detail(page)).toBeHidden()
    const completed = card(page, 'Completed')
    await completed.locator('a').first().click()
    await expect(completed.getByTestId('visit-preview')).toContainText('Arrived')
    await expect(page).toHaveURL(/\/portal\/schedule$/)
    await completed.getByRole('link', { name: 'View more' }).click()
    await expect(page).toHaveURL(/\/portal\/schedule\/SV-/)
    await expect(detail(page)).toContainText('On site')
    await expect(list(page)).toBeHidden()
    await page.getByRole('button', { name: 'Go back' }).click()
    await expect(page).toHaveURL(/\/portal\/schedule$/)
    await expect(list(page)).toBeVisible()
  })
})

test("another customer's visit is not found", async ({ page, browser }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  const theirs = await browser.newPage()
  await login(theirs, otherCustomer)
  const response = await theirs.request.get('/api/method/portal.api.portal.get_visits')
  const theirId = (await response.json()).message[0].id
  await theirs.close()

  await openSchedule(page, laptop)
  const attempt = await page.request.get(`/api/method/portal.api.portal.get_visit?visit_id=${theirId}`)
  expect(attempt.status()).toBe(404)
  await page.goto(`/portal/schedule/${theirId}`)
  await expect(page.getByText('We couldn’t find that visit.')).toBeVisible()
})
