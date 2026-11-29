import { expect, test, type Page } from '@playwright/test'
import type { Property } from '../src/types'
import { customer, login, otherCustomer } from './helpers'

// Needs the demo data: seed_schedule, then seed_properties (portal.tests.e2e_seed)
test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

async function getProperties(page: Page): Promise<Property[]> {
  const response = await page.request.get('/api/method/portal.api.portal.get_properties')
  expect(response.ok()).toBe(true)
  return (await response.json()).message
}

test('My properties lists every property of the customer', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account/properties')
  const properties = await getProperties(page)
  expect(properties.map((property) => property.address)).toEqual([
    '24 Jacaranda Lane, Johannesburg',
    '8 Oxford Road, Rosebank',
  ])
  const cards = page.getByTestId('property-card')
  await expect(cards).toHaveCount(2)
  await expect(cards.nth(0)).toContainText('Weekly Lawn Care R800 +1')
  await expect(cards.nth(0)).toContainText('Weekly')
  await expect(cards.nth(0)).toContainText(properties[0].lastVisit!)
  await expect(cards.nth(0).getByRole('img', { name: /Garden at/ })).toBeVisible()
  // The second property has no plan, visit or photo yet
  await expect(cards.nth(1)).toContainText('No plan')
  await expect(cards.nth(1)).toContainText('No visits yet')
  await expect(cards.nth(1).getByRole('img', { name: /No photo/ })).toBeVisible()
})

test('A property shows its plans, last visit, photo and access notes', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account/properties')
  const [first] = await getProperties(page)
  await page.getByTestId('property-card').first().click()
  await expect(page).toHaveURL(new RegExp(`/portal/account/properties/${encodeURIComponent(first.id)}$`))
  const plans = page.getByTestId('property-plan')
  await expect(plans).toHaveCount(2)
  await expect(plans.nth(0)).toContainText('Weekly Lawn Care R800')
  await expect(plans.nth(0)).toContainText('Weekly')
  await expect(plans.nth(0)).toContainText('R 200.00')
  await expect(plans.nth(1)).toContainText('Monthly Garden Care R600')
  await expect(plans.nth(1)).toContainText('R 600.00')
  await expect(page.getByTestId('property-detail')).toContainText(`Last visit ${first.lastVisit}`)
  await expect(page.getByTestId('access-notes')).toContainText(first.accessNotes!)
  // The private photo loads through get_private_image
  const photo = page.getByRole('img', { name: /Garden at/ })
  await expect(photo).toBeVisible()
  await expect.poll(() => photo.evaluate((image: HTMLImageElement) => image.naturalWidth)).toBeGreaterThan(0)
})

test('A property without a plan says so', async ({ page }) => {
  await login(page, customer)
  const [, second] = await getProperties(page)
  await page.goto(`/portal/account/properties/${encodeURIComponent(second.id)}`)
  await expect(page.getByTestId('property-plan')).toContainText('No plan on this property')
  await expect(page.getByTestId('access-notes')).toContainText('No access notes yet.')
})

test("Another customer's property is not found", async ({ page }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  await login(page, customer)
  const [mine] = await getProperties(page)
  await page.context().clearCookies()
  await login(page, otherCustomer)
  await page.goto(`/portal/account/properties/${encodeURIComponent(mine.id)}`)
  await expect(page.getByText('We couldn’t find that property.')).toBeVisible()
})
