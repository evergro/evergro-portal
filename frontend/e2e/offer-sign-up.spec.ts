import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'

// A guest with a price signs up from the Spring special, does the card check and lands in the portal (spec 029).
// The map needs a Google key with billing, so the drawn lawn is put in the flow state, as the measure step leaves it.
// Paystack's window is replaced, as the payments tests do, so no real card is charged.
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')
const rectangle = (lat: number, lng: number, north: number, east: number) => {
  const [dLat, dLng] = [north / 111320, east / 99960]
  return [{ lat, lng }, { lat: lat + dLat, lng }, { lat: lat + dLat, lng: lng + dLng }, { lat, lng: lng + dLng }]
}

let slug = ''
test.describe.configure({ mode: 'serial' })
// The whole journey with a real sign-up and the card check takes longer than the default 30 seconds
test.setTimeout(120_000)
test.beforeAll(() => {
  bench('clear_offer_sign_ups')
  slug = bench('get_spring_special_slug')
})
test.afterAll(() => bench('clear_offer_sign_ups'))

async function mockPaystack(page: Page) {
  await page.route('https://js.paystack.co/v2/inline.js', (route) =>
    route.fulfill({
      contentType: 'application/javascript',
      body: `window.PaystackPop = function () { return { newTransaction: function (options) { setTimeout(function () { options.onSuccess({ reference: options.reference }) }, 50) } } }`,
    }),
  )
}

async function reachDetails(page: Page) {
  await page.goto(`/offer/${slug}/address`)
  await page.evaluate(() => sessionStorage.removeItem('evergro-offer-flow'))
  await page.goto(`/offer/${slug}/address`)
  await page.getByTestId('offer-street').fill('29 Signup Avenue')
  await page.getByTestId('offer-suburb').fill('Rosebank')
  await page.getByTestId('offer-city').fill('Johannesburg')
  await page.getByTestId('offer-postal-code').fill('2196')
  await page.getByTestId('offer-address-next').click()
  await expect(page).toHaveURL(/\/questions/)
  await page.evaluate((shapes) => {
    const state = JSON.parse(sessionStorage.getItem('evergro-offer-flow')!)
    sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ ...state, shapes, pin: { lat: -26.205, lng: 28.005 } }))
  // Garden beds too: Standard shows only when beds are drawn (spec 041)
  }, [{ type: 'grass', path: rectangle(-26.205, 28.005, 28, 25) }, { type: 'beds', path: rectangle(-26.2052, 28.0045, 3, 4) }])
  await page.goto(`/offer/${slug}/plan`)
  await page.getByTestId('offer-package-PKG-STANDARD').click()
  await page.getByTestId('offer-plan-next').click()
  await expect(page.getByRole('heading', { name: 'Start your plan' })).toBeVisible()
}

test('a guest signs up, adds a card and lands in the portal', async ({ page }) => {
  await mockPaystack(page)
  await reachDetails(page)
  const email = `e2e-signup-${Date.now()}@example.com`
  await page.getByTestId('offer-name').fill('Thandi Signup')
  await page.getByTestId('offer-phone').fill(`082 ${String(Date.now()).slice(-7)}`)
  await page.getByTestId('offer-email').fill(email)
  await page.getByTestId('offer-password').fill('short')
  await page.getByTestId('offer-send').click()
  await expect(page.getByTestId('offer-error')).toContainText('at least 8')
  await page.getByTestId('offer-password').fill('Green lawns 4 every Tuesday!')
  const days = page.getByTestId('offer-first-visit').getByRole('radio')
  await expect(days).toHaveCount(5)
  await expect(days.first()).toHaveAttribute('aria-checked', 'true')
  await days.nth(1).click()
  const chosenDay = await days.nth(1).textContent()
  await page.getByTestId('offer-consent').check()
  await page.getByTestId('offer-accept-terms').check()
  await page.getByTestId('offer-send').click()

  await expect(page).toHaveURL(/\/portal\/account\/payments\/card\?first=1/, { timeout: 30_000 })
  await expect(page.getByTestId('card-first')).toContainText('Standard plan is ready')
  await page.getByTestId('card-add').click()
  await page.getByTestId('card-notice-continue').click()
  const check = page.frameLocator('[data-testid="card-check-frame"]')
  await check.getByRole('checkbox', { name: /charge this card automatically/s }).check()
  await check.getByRole('button', { name: /^Pay R/ }).click()

  await expect(page.getByTestId('offer-success')).toBeVisible({ timeout: 30_000 })
  await expect(page.getByTestId('offer-success-day')).toHaveText(chosenDay!.trim())
  await expect(page.getByTestId('offer-success-price')).toContainText('a month')
  await expect(page.getByTestId('offer-success')).toContainText('Your card pays it on the day')
  await page.getByTestId('offer-success-portal').click()
  await expect(page.getByRole('heading', { name: 'Hi Thandi' })).toBeVisible({ timeout: 30_000 })
  await expect(page.getByTestId('checklist-card')).toBeVisible()
})

// Spec 043: the visitor pays the first month, or a year, now in the checkout, which saves the card with consent
for (const period of ['month', 'year'] as const) test(`a guest pays the first ${period} now and sees what was paid`, async ({ page }) => {
  // Sign-up allows three calls in five minutes from one address; the helper clears it with the earlier sign-ups' leftovers
  bench('clear_offer_sign_ups')
  await mockPaystack(page)
  await reachDetails(page)
  await page.getByTestId('offer-name').fill('Thandi Paysnow')
  await page.getByTestId('offer-phone').fill(`083 ${String(Date.now()).slice(-7)}`)
  await page.getByTestId('offer-email').fill(`e2e-signup-${period}-${Date.now()}@example.com`)
  await page.getByTestId('offer-password').fill('Green lawns 4 every Tuesday!')
  await expect(page.getByTestId('offer-payment').getByRole('radio')).toHaveCount(3)
  await expect(page.getByTestId('offer-payment-service_day')).toHaveAttribute('aria-checked', 'true')
  await expect(page.getByTestId('offer-payment-service_day-amount')).toHaveText('R1 now')
  await expect(page.getByTestId('offer-payment-year')).toContainText('% off')
  const amount = (await page.getByTestId(`offer-payment-${period}-amount`).textContent())!.replace(' now', '')
  await page.getByTestId(`offer-payment-${period}`).click()
  await page.getByTestId('offer-consent').check()
  await page.getByTestId('offer-accept-terms').check()
  await page.getByTestId('offer-send').click()

  await expect(page).toHaveURL(/\/portal\/account\/payments\/checkout\?invoice=.+&first=1/, { timeout: 30_000 })
  await expect(page.getByTestId('checkout-first')).toContainText(`pay ${amount}`)
  const checkout = page.frameLocator('[data-testid="checkout-frame"]')
  const newCard = checkout.getByText('Add a new card')
  if (await newCard.isVisible().catch(() => false)) await newCard.click()
  await checkout.getByRole('checkbox', { name: /will charge your card/s }).check()
  await checkout.getByRole('button', { name: /^(Pay R|Subscribe)/ }).click()

  await expect(page.getByTestId('offer-success')).toBeVisible({ timeout: 30_000 })
  await expect(page.getByTestId('offer-success-price')).toHaveText(`${amount} for a ${period}`)
  await expect(page.getByTestId('offer-success')).toContainText(`You paid ${amount} for your first ${period}`)
})

test('the same email again gets the neutral message and stays on the form', async ({ page }) => {
  await reachDetails(page)
  const email = execFileSync('bench', ['--site', site, 'execute', 'frappe.db.get_value', '--args', `["User", {"name": ["like", "e2e-signup-%@example.com"]}, "name"]`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().replace(/^"|"$/g, '')
  await page.getByTestId('offer-name').fill('Thandi Again')
  await page.getByTestId('offer-phone').fill('082 555 0001')
  await page.getByTestId('offer-email').fill(email)
  await page.getByTestId('offer-password').fill('Green lawns 4 every Tuesday!')
  await page.getByTestId('offer-consent').check()
  await page.getByTestId('offer-accept-terms').check()
  await page.getByTestId('offer-send').click()
  await expect(page.getByTestId('offer-error')).toHaveText('We could not create an account with this email. If you already have one, please log in.')
  await expect(page).toHaveURL(/\/details/)
})
