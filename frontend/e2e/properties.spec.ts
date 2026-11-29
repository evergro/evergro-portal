import { expect, test, type Page } from '@playwright/test'
import type { Property } from '../src/types'
import { customer, login } from './helpers'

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
