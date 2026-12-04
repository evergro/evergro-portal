import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'

// A guest goes through a Campaign's steps with real data (spec 025). The map needs a Google key with billing, so
// the drawn shapes are put in the flow state, as the measure step would leave them.
const site = process.env.E2E_SITE ?? 'evergro.local'
const metres = (north: number, east: number) => [north / 111320, east / 99960]
const rectangle = (lat: number, lng: number, north: number, east: number) => {
  const [dLat, dLng] = metres(north, east)
  return [{ lat, lng }, { lat: lat + dLat, lng }, { lat: lat + dLat, lng: lng + dLng }, { lat, lng: lng + dLng }]
}

test.beforeAll(() => {
  execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_seed.seed_offer_flow'], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' })
})

test('a guest answers the questions, sees priced packages and reaches the sign-up', async ({ page }) => {
  await page.goto('/offer/e2e-offer/address')
  await page.getByTestId('offer-street').fill('12 Acacia Road')
  await page.getByTestId('offer-suburb').fill('Rosebank')
  await page.getByTestId('offer-address-next').click()
  await expect(page.getByRole('alert')).toContainText('city')
  await page.getByTestId('offer-city').fill('Johannesburg')
  await page.getByTestId('offer-postal-code').fill('21')
  await page.getByTestId('offer-address-next').click()
  await expect(page.getByRole('alert')).toContainText('4 digit')
  await page.getByTestId('offer-postal-code').fill('2196')
  await page.getByTestId('offer-address-next').click()
  await page.getByTestId('offer-answer-goal-green').click()
  await page.getByTestId('offer-answer-dog-yes').click()
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/measure/)

  await page.evaluate((shapes) => {
    const state = JSON.parse(sessionStorage.getItem('evergro-offer-flow')!)
    sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ ...state, shapes, pin: { lat: -26.205, lng: 28.005 } }))
  }, [{ type: 'grass', path: rectangle(-26.205, 28.005, 28, 25) }])
  await page.goto('/offer/e2e-offer/plan')
  // The price is worked out in view: a spinner shows for at least a moment, then the plan
  await expect(page.getByTestId('offer-plan-loading')).toBeVisible()
  await expect(page.getByTestId('offer-plan')).toBeVisible()
  await expect(page.getByTestId('offer-package-PKG-PREMIUM')).toHaveAttribute('aria-checked', 'true')
  await expect(page.getByTestId('offer-package-PKG-ESSENTIAL').getByTestId('offer-package-price')).toContainText('R1')
  await expect(page.getByTestId('offer-addon-SRV-POOP-SCOOP-ADDON')).toHaveAttribute('aria-checked', 'true')
  // A once-off add-on says so, not "a month" (spec 028); the clean-up is priced from this lawn (spec 045)
  await expect(page.getByTestId('offer-addon-SRV-CLEANUP')).toContainText(/R[\d\s\u00a0]+ once-off/)
  await page.getByTestId('offer-plan-next').click()

  await expect(page.getByTestId('offer-address-summary')).toContainText('Johannesburg 2196')
  // A priced plan signs the visitor up on this step (spec 029); offer-sign-up.spec.ts goes on from here
  await expect(page.getByRole('heading', { name: 'Start your plan' })).toBeVisible()
  await page.getByTestId('offer-name').fill('E2E Guest')
  await page.getByTestId('offer-phone').fill('082 555 0177')
  await page.getByTestId('offer-email').fill('e2e-offer-guest@example.com')
  await page.getByTestId('offer-send').click()
  await expect(page.getByTestId('offer-error')).toContainText('at least 8')
  await page.getByTestId('offer-password').fill('Green lawns 4 every Tuesday!')
  await page.getByTestId('offer-send').click()
  await expect(page.getByTestId('offer-error')).toContainText('tick the box')
  await page.getByTestId('offer-consent').check()
  await page.getByTestId('offer-send').click()
  await expect(page.getByTestId('offer-error')).toContainText('accept the terms and conditions')
  await expect(page.locator('label').filter({ has: page.getByTestId('offer-accept-terms') })).toHaveText('I accept the terms and conditions.')
  await expect(page.getByTestId('offer-send')).toHaveText(/Start my plan/)
})

// Spec 026: a natural conversation, then one recommended package with the visitor's reasons and the others beside it
test('the conversation leads to Standard for drawn beds, and the visitor can pick another package', async ({ page }) => {
  await page.goto('/offer/e2e-conversation/address')
  await page.evaluate(() => sessionStorage.removeItem('evergro-offer-flow'))
  await page.goto('/offer/e2e-conversation/address')
  await page.getByTestId('offer-street').fill('12 Acacia Road')
  await page.getByTestId('offer-suburb').fill('Rosebank')
  await page.getByTestId('offer-city').fill('Johannesburg')
  await page.getByTestId('offer-postal-code').fill('2196')
  await page.getByTestId('offer-address-next').click()
  await expect(page.getByTestId('offer-question')).toHaveText('What do you mostly use your garden for?')
  const answers = ['goal-simple', 'today-self', 'lastcut-recent', 'bother-time', 'home-none', 'look-sharp', 'access-open', 'wow-done']
  for (const answer of answers) {
    const button = page.getByTestId(`offer-answer-${answer}`)
    await expect(button).toBeVisible()
    if (answer === 'look-sharp') await expect(button).toHaveText('Always sharp')
    await button.click()
    if (answer === 'look-sharp') await expect(page.getByTestId('offer-reply')).toContainText('every week')
  }
  await expect(page).toHaveURL(/\/offer\/e2e-conversation\/measure/)

  await page.evaluate((shapes) => {
    const state = JSON.parse(sessionStorage.getItem('evergro-offer-flow')!)
    sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ ...state, shapes, pin: { lat: -26.205, lng: 28.005 } }))
  }, [{ type: 'grass', path: rectangle(-26.205, 28.005, 28, 25) }, { type: 'beds', path: rectangle(-26.2052, 28.005, 8, 10) }])
  await page.goto('/offer/e2e-conversation/plan')
  await expect(page.getByTestId('offer-plan-heading')).toHaveText('We recommend Standard.')
  const standard = page.getByTestId('offer-package-PKG-STANDARD')
  await expect(standard).toHaveAttribute('aria-checked', 'true')
  await expect(standard.getByTestId('offer-recommended-badge')).toBeVisible()
  await expect(standard.getByTestId('offer-reasons')).toContainText('of garden beds, so Standard looks after them')
  await expect(standard.getByTestId('offer-reasons')).toContainText('always sharp, so we come every week')
  await expect(standard.getByTestId('offer-package-measured')).toContainText('garden beds 80 m²')
  await expect(page.getByTestId('offer-plan')).toContainText('No VAT is added')
  // The card: the monthly price, then what it adds to the package before it, no per-visit price (spec 045)
  await expect(standard.getByTestId('offer-package-features')).toContainText('Everything in Essential, plus:')
  await expect(standard.getByTestId('offer-package-features')).toContainText('Garden bed turning and weeding')
  await expect(standard.getByTestId('offer-package-features')).not.toContainText('Mowing and edging')
  await expect(standard).not.toContainText('visits a month')
  await expect(standard).not.toContainText('a visit')
  // No paving drawn: weed control waits for it; the clean-up has its once-off price for this lawn
  await expect(page.getByTestId('offer-addon-SRV-PAVE-WEED-ADDON')).toContainText('Draw your paving to see this price')
  await expect(page.getByTestId('offer-addon-SRV-PAVE-WEED-ADDON')).toHaveAttribute('aria-disabled', 'true')
  await expect(page.getByTestId('offer-addon-SRV-CLEANUP')).toContainText(/R[\d\s\u00a0]+ once-off/)
  await expect(page.getByTestId('offer-upsell-weekly')).toHaveCount(0)
  await page.getByTestId('offer-package-PKG-PREMIUM').click()
  await expect(page.getByTestId('offer-package-PKG-PREMIUM').getByTestId('offer-package-features')).toContainText('Everything in Standard, plus:')
  await expect(page.getByTestId('offer-package-PKG-PREMIUM')).toHaveAttribute('aria-checked', 'true')
  await page.getByTestId('offer-plan-next').click()
  await expect(page).toHaveURL(/\/offer\/e2e-conversation\/details/)
})

test('a visitor who is fine with a little growth can choose every week on the plan', async ({ page }) => {
  await page.goto('/offer/e2e-conversation/address')
  await page.evaluate((shapes) => sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ campaign: 'e2e-conversation', street: '1 Oak Road', suburb: 'Rosebank', city: 'Johannesburg', postalCode: '2196', answers: { look: 'relaxed' }, shapes, pin: { lat: -26.205, lng: 28.005 } })), [{ type: 'grass', path: rectangle(-26.205, 28.005, 28, 25) }])
  await page.goto('/offer/e2e-conversation/plan')
  await expect(page.getByTestId('offer-plan')).toContainText('fortnightly plan')
  await page.getByTestId('offer-weekly-instead').click()
  await expect(page.getByTestId('offer-plan')).toContainText('weekly plan')
  await expect(page.getByTestId('offer-upsell-weekly')).toHaveCount(0)
  await expect(page.getByTestId('offer-package-PKG-ESSENTIAL').getByTestId('offer-package-price')).toContainText('/month')
})
