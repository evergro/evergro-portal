import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import type { Property } from '../src/types'
import { customer, login, otherCustomer } from './helpers'

// Needs the demo data: seed_schedule, then seed_properties (portal.tests.e2e_seed)
test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

// The home tests clear the access notes (make_new_member), so put the demo properties back before these run
test.beforeAll(() => {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_properties'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
})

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
  // The badge shows on phones; the laptop row lists every plan with its status
  await expect(cards.nth(0)).toContainText('Weekly Lawn Care R800')
  await expect(cards.nth(0)).toContainText('Monthly Garden Care R600')
  await expect(cards.nth(0)).toContainText('Active')
  await expect(cards.nth(0)).toContainText(properties[0].lastVisit!)
  await expect(cards.nth(0).getByRole('img', { name: /Garden at/ })).toBeVisible()
  // The second property has no plan, visit or photo yet
  await expect(cards.nth(1)).toContainText(/No plan/)
  await expect(cards.nth(1)).toContainText('No visits yet')
  await expect(cards.nth(1).getByRole('img', { name: /No photo/ })).toBeVisible()
})

test('A property shows its plans with their status, last visit, photo and access notes', async ({ page }) => {
  await login(page, customer)
  await page.goto('/portal/account/properties')
  const [first] = await getProperties(page)
  await page.getByTestId('property-card').first().click()
  await expect(page).toHaveURL(new RegExp(`/portal/account/properties/${encodeURIComponent(first.id)}$`))
  const plans = page.getByTestId('property-plan')
  await expect(plans).toHaveCount(2)
  await expect(plans.nth(0)).toContainText('Weekly Lawn Care R800')
  await expect(plans.nth(0)).toContainText('Weekly')
  await expect(plans.nth(0)).toContainText('Active')
  await expect(plans.nth(1)).toContainText('Monthly Garden Care R600')
  await expect(plans.nth(1)).toContainText('Monthly')
  // What a visit costs is not shown to customers
  await expect(page.getByTestId('property-detail')).not.toContainText(/R\s?\d+\.\d{2}|Per visit/)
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

test("Another customer's property is not found", async ({ page, browser }) => {
  test.skip(!otherCustomer.email, 'E2E_OTHER_* is not set')
  await login(page, customer)
  const [mine] = await getProperties(page)
  // A browser of its own, so the first login cannot leak into the second
  const other = await browser.newContext()
  try {
    const otherPage = await other.newPage()
    await login(otherPage, otherCustomer)
    await otherPage.goto(`/portal/account/properties/${encodeURIComponent(mine.id)}`)
    await expect(otherPage.getByText('We couldn’t find that property.')).toBeVisible()
  } finally {
    await other.close()
  }
})

test('The customer edits the access notes and they stay after a refresh', async ({ page }) => {
  await login(page, customer)
  const [first] = await getProperties(page)
  const original = first.accessNotes ?? ''
  const changed = `Gate code ${Date.now() % 10000}. Ring twice.`
  await page.goto(`/portal/account/properties/${encodeURIComponent(first.id)}`)
  const notes = page.getByTestId('access-notes')
  try {
    await notes.getByRole('button', { name: 'Edit' }).click()
    await notes.getByLabel('Access notes').fill(changed)
    await notes.getByRole('button', { name: 'Save notes' }).click()
    await expect(page.getByText('Access notes saved')).toBeVisible()
    await expect(notes).toContainText(changed)
    await page.reload()
    await expect(page.getByTestId('access-notes')).toContainText(changed)
  } finally {
    // Put the demo notes back, so the other tests and the screenshots see them
    const csrf = await page.evaluate(() => (window as unknown as { csrf_token: string }).csrf_token)
    await page.request.post('/api/method/portal.api.portal.update_access_notes', {
      headers: { 'X-Frappe-CSRF-Token': csrf },
      form: { property_id: first.id, notes: original },
    })
  }
})

test('Access notes that are too long are refused with a message', async ({ page }) => {
  await login(page, customer)
  const [first] = await getProperties(page)
  await page.goto(`/portal/account/properties/${encodeURIComponent(first.id)}`)
  const notes = page.getByTestId('access-notes')
  await notes.getByRole('button', { name: 'Edit' }).click()
  await notes.getByLabel('Access notes').fill('x'.repeat(5000))
  await notes.getByRole('button', { name: 'Save notes' }).click()
  await expect(notes.getByRole('alert')).toContainText('Keep the access notes to')
  await page.reload()
  await expect(page.getByTestId('access-notes')).toContainText(first.accessNotes!)
})

test('On a phone the property card shows the first plan and how many more', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await login(page, customer)
  await page.goto('/portal/account/properties')
  const first = page.getByTestId('property-card').first()
  await expect(first.getByText('Weekly Lawn Care R800 +1')).toBeVisible()
  await expect(first.getByText('Monthly Garden Care R600')).toBeHidden()
})
