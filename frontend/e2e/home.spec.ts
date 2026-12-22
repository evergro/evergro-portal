import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import type { HomeData } from '../src/types'
import { customer, login, otherCustomer, showOnlyAlert, type Account } from './helpers'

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
  // The demo visits have photos, so both load and stop pulsing
  await expect(last.getByRole('img', { name: /before/i })).toBeVisible()
  await expect(last.locator('figure[aria-busy="false"]')).toHaveCount(2)
})

test('Home says so when nothing is booked', async ({ page }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  const home = await openHome(page, otherCustomer)
  expect(home.nextVisit).toBeNull()
  await expect(page.getByTestId('next-visit')).toContainText('Nothing booked yet')
  await expect(page.getByTestId('last-visit')).toContainText(home.lastVisit!.date)
})

// The seed reschedules a past visit to the last upcoming one, so the demo customer always has a notice
test('a rescheduled visit shows its reason and links to the new visit', async ({ page }) => {
  await showOnlyAlert(page, 'notice')
  const home = await openHome(page, customer)
  expect(home.notice?.status).toBe('Rescheduled')
  const notice = page.getByTestId('visit-notice')
  await expect(notice).toContainText('Your visit was rescheduled')
  await expect(notice).toContainText(`Your visit of ${home.notice!.date} moved to ${home.notice!.newDate}.`)
  await expect(notice).toContainText(home.notice!.reason!)
  await notice.getByRole('link', { name: home.notice!.newDate! }).click()
  await expect(page).toHaveURL(new RegExp(`/portal/schedule/${home.notice!.newVisitId}$`))
  await expect(page.getByTestId('visit-detail')).toBeVisible()
})

test('the other demo customer has nothing to be told', async ({ page }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  const home = await openHome(page, otherCustomer)
  expect(home.notice).toBeNull()
  await expect(page.getByTestId('visit-notice')).toHaveCount(0)
})

// What the checklist test needs set on the site, done on the site directly
function seed(name: string) {
  execFileSync(
    'bench',
    ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', `portal.tests.e2e_seed.${name}`, '--kwargs', JSON.stringify({ customer: customer.customerName })],
    { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' },
  )
}

test.describe('the getting started checklist', () => {
  test.afterAll(() => seed('make_old_member'))

  test('a new customer sees the guide and saving notification settings ticks its item', async ({ page }) => {
    seed('make_new_member')
    await login(page, customer)
    await page.goto('/portal')
    const checklist = page.getByTestId('checklist')
    await expect(checklist).toBeVisible()
    await expect(checklist.getByRole('link')).toHaveCount(7)
    await expect(page.getByTestId('checklist-account')).toHaveAttribute('data-done', 'true')
    await expect(page.getByTestId('checklist-contact')).toHaveAttribute('data-done', 'false')

    await page.getByTestId('checklist-contact').click()
    await page.getByText('Emails').click()
    await page.getByText('Promotions').click()
    await page.getByTestId('notifications-save').click()
    await expect(page.getByText('Preference saved')).toBeVisible()

    await page.goto('/portal')
    await expect(page.getByTestId('checklist-contact')).toHaveAttribute('data-done', 'true')
    await expect(page.getByTestId('checklist-card')).toHaveAttribute('data-done', 'false')
  })

  test('the guide can be closed and stays closed for that person on any device', async ({ page }) => {
    seed('make_new_member')
    await login(page, customer)
    await page.goto('/portal')
    await page.getByRole('button', { name: 'Dismiss' }).click()
    await expect(page.getByTestId('checklist')).toHaveCount(0)
    await page.reload()
    await expect(page.getByTestId('checklist')).toHaveCount(0)
    await page.evaluate(() => localStorage.clear())
    await page.reload()
    await expect(page.getByTestId('greeting')).toBeVisible()
    await expect(page.getByTestId('checklist')).toHaveCount(0)
  })
})
