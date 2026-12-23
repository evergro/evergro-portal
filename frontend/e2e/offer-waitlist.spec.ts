import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'

// Spec 027: a pin outside every Route Zone goes through the same steps, sees the working-out moment and then the
// waitlist. Spec 048: everyone fills the same details form, so nothing tells the visitor before that moment. The map needs a Google key with billing, so the drawing is put in the flow state and the
// measure step's own Save is pressed, which checks the area on the server.
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (...args: string[]) => execFileSync('bench', ['--site', site, ...args], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' })
const metres = (north: number, east: number) => [north / 111320, east / 99960]
const rectangle = (lat: number, lng: number, north: number, east: number) => {
  const [dLat, dLng] = metres(north, east)
  return [{ lat, lng }, { lat: lat + dLat, lng }, { lat: lat + dLat, lng: lng + dLng }, { lat, lng: lng + dLng }]
}
// In the empty Karoo: dev sites have hand-drawn zones far round Johannesburg
const FAR = { lat: -31.5, lng: 22 }

test.beforeAll(() => bench('execute', 'portal.tests.e2e_seed.seed_offer_flow'))

async function answerAndMeasure(page: Page, pin: { lat: number; lng: number }) {
  await page.goto('/offer/e2e-offer/address')
  await page.evaluate(() => sessionStorage.removeItem('evergro-offer-flow'))
  await page.goto('/offer/e2e-offer/address')
  await page.getByTestId('offer-street').fill('1 Far Road')
  await page.getByTestId('offer-suburb').fill('Faraway')
  await page.getByTestId('offer-city').fill('Nowhere')
  await page.getByTestId('offer-postal-code').fill('9999')
  await page.getByTestId('offer-address-next').click()
  await page.getByTestId('offer-answer-goal-green').click()
  await page.getByTestId('offer-answer-dog-yes').click()
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/measure/)
  await page.evaluate(([shapes, at]) => {
    const state = JSON.parse(sessionStorage.getItem('evergro-offer-flow')!)
    sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ ...state, shapes, pin: at }))
  }, [[{ type: 'grass', path: rectangle(pin.lat, pin.lng, 20, 20) }], pin] as const)
  await page.reload()
  await page.getByTestId('measure-save').click()
}

test('a pin outside every zone goes questions, measure, details, the working-out moment and the waitlist', async ({ page }) => {
  const prices: string[] = []
  page.on('response', (response) => response.url().includes('get_offer_quote') && prices.push(response.url()))
  await answerAndMeasure(page, FAR)
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/details/)
  await expect(page.getByTestId('offer-birthday')).toHaveCount(0)
  await expect(page.getByTestId('offer-accept-terms')).toHaveCount(0)
  await page.getByTestId('offer-name').fill('Wanda Waiting')
  await page.getByTestId('offer-phone').fill('082 555 0144')
  await page.getByTestId('offer-email').fill('e2e-waitlist@example.com')
  await page.getByTestId('offer-consent').check()
  await page.getByTestId('offer-send').click()
  await expect(page.getByTestId('offer-working-out')).toBeVisible()
  await expect(page.getByTestId('offer-working-out')).toContainText('Checking your area')
  await expect(page.getByTestId('offer-working-line-1')).toHaveAttribute('data-done', 'true')
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/waitlist/)
  await expect(page.getByTestId('offer-waitlist-heading')).toHaveText("We're not in Faraway yet.")
  await expect(page.getByTestId('offer-waitlist-text')).toContainText('Thank you, Wanda.')
  await expect(page.getByTestId('offer-waitlist-text')).toContainText("You're on our waitlist")
  await expect(page.getByTestId('offer-waitlist-share')).toBeVisible()
  await expect(page.locator('body')).not.toContainText(/R\d/)
  expect(prices).toEqual([])
  await page.getByTestId('offer-waitlist-back').click()
  await expect(page).toHaveURL(/\/offer\/e2e-offer$/)
})

test('a pin inside a zone gets the same details form, the same working-out moment and then the plan', async ({ page }) => {
  await answerAndMeasure(page, { lat: -26.205, lng: 28.005 })
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/details/)
  await expect(page.getByTestId('offer-accept-terms')).toHaveCount(0)
  await page.getByTestId('offer-name').fill('Sam Served')
  await page.getByTestId('offer-phone').fill('082 555 0145')
  await page.getByTestId('offer-email').fill('e2e-served@example.com')
  await page.getByTestId('offer-consent').check()
  await page.getByTestId('offer-send').click()
  await expect(page.getByTestId('offer-working-out')).toContainText('Checking your area')
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/plan/)
  await expect(page.getByTestId('offer-plan')).toBeVisible()
})

// Spec 048 Decision 12: the how-to card at the top of the map closes, stays closed for the visit and comes back on ?
test('the map help closes, stays closed and comes back', async ({ page }) => {
  await page.goto('/offer/e2e-offer/address')
  // The address page saves the campaign's question count when it loads; wait, so it cannot overwrite what we put in
  await page.waitForLoadState('networkidle')
  await page.evaluate(() => sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ campaign: 'e2e-offer', street: '12 Acacia Road', suburb: 'Rosebank', city: 'Johannesburg', postalCode: '2196', pin: { lat: -26.205, lng: 28.005 } })))
  await page.goto('/offer/e2e-offer/measure')
  const help = page.getByTestId('measure-help')
  await expect(help).toBeVisible({ timeout: 20_000 })
  await expect(help).toContainText('Grass, Paving or Garden beds')
  await page.getByTestId('measure-help-close').click()
  await expect(help).toHaveCount(0)
  await page.reload()
  await expect(page.getByTestId('measure-help-open')).toBeVisible({ timeout: 20_000 })
  await expect(help).toHaveCount(0)
  await page.getByTestId('measure-help-open').click()
  await expect(help).toBeVisible()
})
