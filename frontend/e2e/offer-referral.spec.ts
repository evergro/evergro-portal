import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'

// A friend opens a customer's referral link on a phone, goes through the offer steps and signs up; the referrer then
// sees the friend on Refer a friend (spec 032). The map needs a Google key with billing, so the drawn lawn is put in
// the flow state, as the measure step leaves it. Paystack's window is never opened: the test stops at the card page.
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')
const rectangle = (lat: number, lng: number, north: number, east: number) => {
  const [dLat, dLng] = [north / 111320, east / 99960]
  return [{ lat, lng }, { lat: lat + dLat, lng }, { lat: lat + dLat, lng: lng + dLng }, { lat, lng: lng + dLng }]
}

let code = ''
test.describe.configure({ mode: 'serial' })
test.setTimeout(120_000)
test.beforeAll(() => {
  bench('clear_offer_sign_ups')
  bench('seed_offer_flow')
  code = bench('get_referral_code')
})
test.afterAll(() => {
  bench('clear_offer_sign_ups')
  bench('end_referrer_sessions')
})

async function reachDetails(page: Page) {
  await page.goto(`/refer/${code}`)
  await expect(page).toHaveURL(new RegExp(`/offer/[0-9a-f]{40}\\?ref=${code}$`))
  await expect(page.getByTestId('offer-invited-by')).toHaveText('E2E invited you')
  // The headline names the reward, so the reward pill is not shown a second time (spec 040)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(/first cut is on us/i)
  await expect(page.getByTestId('offer-reward')).toHaveCount(0)
  await page.getByTestId('offer-cta').click()
  await page.getByTestId('offer-street').fill('31 Referral Lane')
  await page.getByTestId('offer-suburb').fill('Rosebank')
  await page.getByTestId('offer-city').fill('Johannesburg')
  await page.getByTestId('offer-postal-code').fill('2196')
  await page.getByTestId('offer-address-next').click()
  await expect(page).toHaveURL(/\/questions/)
  await page.evaluate((given) => {
    const state = JSON.parse(sessionStorage.getItem('evergro-offer-flow')!)
    const [shapes, details] = given
    sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ ...state, shapes, pin: { lat: -26.205, lng: 28.005 }, details, consent: true }))
  // Garden beds too: Standard shows only when beds are drawn (spec 041). The details step comes before the plan (spec 048)
  }, [[{ type: 'grass', path: rectangle(-26.205, 28.005, 28, 25) }, { type: 'beds', path: rectangle(-26.2052, 28.0045, 3, 4) }], { name: 'Sipho Friend', phone: `082 ${String(Date.now()).slice(-7)}`, email: `e2e-signup-referral-${Date.now()}@example.com` }] as const)
  await page.goto(page.url().replace(/questions.*$/, 'plan'))
  await page.getByTestId('offer-package-PKG-STANDARD').click()
}

test('an unknown code shows the offer with no name', async ({ page }) => {
  await page.goto('/refer/NOBODY999')
  await expect(page.getByTestId('offer-cta')).toBeVisible()
  await expect(page.getByTestId('offer-invited-by')).toHaveCount(0)
})

test('a friend signs up from the link and the referrer sees them', async ({ page, context }) => {
  await page.setViewportSize({ width: 414, height: 896 })
  await reachDetails(page)
  await expect(page.getByTestId('offer-deals')).toContainText('Your first cut is free')
  await page.getByTestId('offer-plan-next').click()
  await expect(page.getByRole('heading', { name: 'Start your plan' })).toBeVisible()
  await expect(page.getByTestId('offer-details-summary')).toContainText('Sipho Friend')
  await page.getByTestId('offer-password').fill('Green lawns 4 every Tuesday!')
  await page.getByTestId('offer-accept-terms').check()
  await page.getByTestId('offer-send').click()
  await expect(page).toHaveURL(/\/portal\/account\/payments\/card\?first=1/, { timeout: 30_000 })
  expect(bench('get_signed_up_referral')).toBe('Signed up Refer a friend')

  await context.clearCookies()
  await context.addCookies([{ name: 'sid', value: bench('make_referrer_session'), domain: new URL(page.url()).hostname, path: '/' }])
  await page.goto('/portal/account/refer')
  await expect(page.getByTestId('refer-friend').filter({ hasText: 'Sipho Friend' })).toContainText('Not started')
})
