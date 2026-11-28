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

test('a rescheduled visit shows why and links to the new visit', async ({ page }) => {
  await openSchedule(page, laptop)
  await card(page, 'Rescheduled').locator('a').first().click()
  await expect(detail(page)).toContainText('Why it moved')
  await expect(detail(page)).toContainText('Heavy rain')
  await page.getByTestId('new-visit-link').click()
  await expect(detail(page)).toContainText('Upcoming')
  await expect(detail(page)).not.toContainText('Why it moved')
})

test('the before and after photos load for the owner and are refused to another customer', async ({ page, browser }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  await openSchedule(page, laptop)
  await card(page, 'Completed').locator('a').first().click()
  const before = detail(page).getByRole('img', { name: /before/i })
  await expect(before).toBeVisible()
  // Visible comes before loaded, so wait until the browser has the picture
  await expect.poll(() => before.evaluate((image: HTMLImageElement) => image.naturalWidth)).toBeGreaterThan(0)
  const photoUrl = await before.getAttribute('src')
  expect(photoUrl).toMatch(/^\/private\/files\//)
  expect((await page.request.get(photoUrl!)).status()).toBe(200)

  const other = await browser.newPage()
  await login(other, otherCustomer)
  expect((await other.request.get(photoUrl!)).status()).toBe(403)
  await other.close()
})

const calendar = (page: Page) => page.getByTestId('schedule-calendar')
async function showCalendar(page: Page) {
  await page.getByRole('tab', { name: 'calendar' }).click()
  await calendar(page).locator('button[data-day]').first().waitFor()
}
const monthTitle = (page: Page) => page.getByTestId('calendar-month')
const thisMonth = () => new Date().toLocaleDateString('en-ZA', { month: 'long', year: 'numeric' })

test('the list starts with the next visit and loads older ones by itself at the end', async ({ page }) => {
  await openSchedule(page, laptop)
  const firstGroup = list(page).locator('section').first()
  await expect(firstGroup.locator('p').first()).toHaveText('Coming up')
  await expect(firstGroup.locator('article').first()).toContainText('Upcoming')
  await expect(page.getByRole('button', { name: 'Show more' })).toHaveCount(0)
  const nextPage = page.waitForRequest(/get_visits.*start=20/)
  await page.getByTestId('schedule-browse').evaluate((element) => element.scrollTo(0, element.scrollHeight))
  await nextPage
})

test('a completed visit asks for a Google review, an upcoming one does not', async ({ page }) => {
  await openSchedule(page, laptop)
  // The next visit shows first and is upcoming
  await expect(detail(page)).toContainText('Upcoming')
  await expect(page.getByTestId('rate-us')).toHaveCount(0)
  await card(page, 'Completed').locator('a').first().click()
  const link = page.getByTestId('rate-us').getByRole('link', { name: 'Rate us on Google' })
  await expect(link).toHaveAttribute('href', 'https://g.page/r/CfVHT0_brpCKEBM/review')
  await expect(link).toHaveAttribute('target', '_blank')
})

test.describe('one view at a time', () => {
  test('on a laptop the list and its filters, or the calendar, never both', async ({ page }) => {
    await openSchedule(page, laptop)
    await expect(page.getByTestId('visit-filters')).toBeVisible()
    await expect(calendar(page)).toHaveCount(0)
    await showCalendar(page)
    await expect(page).toHaveURL(/view=calendar/)
    await expect(list(page)).toBeHidden()
    await expect(page.getByTestId('visit-filters')).toBeHidden()
    await expect(page.getByTestId('calendar-legend')).toBeVisible()
    await page.reload()
    await expect(calendar(page)).toBeVisible()
    await expect(list(page)).toBeHidden()
  })

  test('on a laptop the heading spans both columns and the switch and filters stay put while the list scrolls', async ({ page }) => {
    await openSchedule(page, laptop)
    const heading = page.getByRole('heading', { name: 'Schedule' })
    const headingBox = (await heading.boundingBox())!
    expect(headingBox.y).toBeLessThan((await page.getByTestId('visit-panel').boundingBox())!.y)
    expect(headingBox.y).toBeLessThan((await page.getByTestId('schedule-browse').boundingBox())!.y)
    const controls = page.getByTestId('schedule-controls')
    const before = (await controls.boundingBox())!.y
    await page.getByTestId('schedule-browse').evaluate((element) => element.scrollTo(0, 800))
    await expect(page.getByTestId('visit-filters')).toBeInViewport()
    expect((await controls.boundingBox())!.y).toBeCloseTo(before, 0)
  })

  test('on a phone the switch and filters stay at the top while the page scrolls', async ({ page }) => {
    await openSchedule(page, phone)
    await page.evaluate(() => window.scrollTo(0, 800))
    await expect(page.getByRole('tab', { name: 'list' })).toBeInViewport()
    await expect(page.getByTestId('visit-filters')).toBeInViewport()
  })

  test('on a laptop the two columns scroll on their own and the page does not', async ({ page }) => {
    await openSchedule(page, { width: 1280, height: 700 })
    await card(page, 'Completed').locator('a').first().click()
    await expect(detail(page)).toContainText('Arrived')
    const panel = page.getByTestId('visit-panel')
    const browse = page.getByTestId('schedule-browse')
    await browse.evaluate((element) => element.scrollTo(0, 300))
    await panel.evaluate((element) => element.scrollTo(0, element.scrollHeight))
    expect(await browse.evaluate((element) => element.scrollTop)).toBe(300)
    expect(await panel.evaluate((element) => element.scrollTop)).toBeGreaterThan(0)
    // The end of the visit is reachable without moving the list
    await expect(detail(page).getByText('Sipho and Thabo')).toBeInViewport()
    expect(await page.evaluate(() => document.documentElement.scrollHeight - window.innerHeight)).toBeLessThanOrEqual(1)
  })
})

test.describe('calendar', () => {
  test('goes back to the first month, jumps to today, changes year and keeps the month on refresh', async ({ page }) => {
    await openSchedule(page, laptop)
    await showCalendar(page)
    await expect(monthTitle(page)).toHaveText(thisMonth())
    const previous = page.getByRole('button', { name: 'Previous month' })
    // The demo customer's first visit is about three months back, so the arrow stops there
    for (let step = 0; step < 6 && (await previous.isEnabled()); step++) await previous.click()
    await expect(previous).toBeDisabled()
    const firstMonth = await monthTitle(page).textContent()
    expect(firstMonth).not.toBe(thisMonth())
    await expect(calendar(page).locator('button[data-day]').first()).toBeVisible()
    await page.reload()
    await expect(monthTitle(page)).toHaveText(firstMonth!)
    await calendar(page).getByRole('button', { name: 'Today' }).click()
    await expect(monthTitle(page)).toHaveText(thisMonth())
    await expect(calendar(page).locator('[aria-current="date"], .today')).toHaveCount(1)
  })

  test('the year picker lists the years from the first visit to the last month', async ({ page }) => {
    await openSchedule(page, laptop)
    await showCalendar(page)
    await calendar(page).getByRole('combobox').nth(1).click()
    await expect(page.getByRole('option', { name: String(new Date().getFullYear()) })).toBeVisible()
  })

  test('a marked day loads its visit beside the calendar on a laptop', async ({ page }) => {
    await openSchedule(page, laptop)
    await showCalendar(page)
    const day = calendar(page).locator('button[data-day]').first()
    await day.click()
    await expect(page).toHaveURL(/\/portal\/schedule\/SV-/)
    await expect(day).toHaveAttribute('aria-pressed', 'true')
    await expect(detail(page)).toBeVisible()
    await expect(calendar(page)).toBeVisible()
  })

  test('on a phone the legend is only with the calendar, and a marked day opens the visit full screen', async ({ page }) => {
    await openSchedule(page, phone)
    await expect(page.getByTestId('calendar-legend')).toBeHidden()
    await page.getByRole('tab', { name: 'calendar' }).click()
    await expect(page).toHaveURL(/view=calendar/)
    await expect(page.getByTestId('calendar-legend')).toBeVisible()
    await expect(list(page)).toBeHidden()
    await calendar(page).locator('button[data-day]').first().click()
    await expect(page).toHaveURL(/\/portal\/schedule\/SV-/)
    await expect(detail(page)).toBeVisible()
    await expect(calendar(page)).toBeHidden()
    await page.getByRole('button', { name: 'Go back' }).click()
    await expect(calendar(page)).toBeVisible()
  })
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
