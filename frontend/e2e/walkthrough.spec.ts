import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'

// Spec 040: the customer and employee journeys at a laptop and a phone width, one screenshot per step, and a list
// of the screens that scroll sideways. Runs only when E2E_WALKTHROUGH_DIR is set (outside the repo). The map needs
// a Google key with billing, so the drawing is put in the flow state, as the offer tests do.
const directory = process.env.E2E_WALKTHROUGH_DIR ?? ''
test.skip(!directory, 'E2E_WALKTHROUGH_DIR is not set')
test.setTimeout(240_000)

const site = process.env.E2E_SITE ?? 'evergro.local'
const benchFolder = join(import.meta.dirname, '..', '..', '..', '..')
const execute = (method: string, kwargs?: object) =>
  execFileSync('bench', ['--site', site, 'execute', method, ...(kwargs ? ['--kwargs', JSON.stringify(kwargs)] : [])], { cwd: benchFolder, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] })
    .trim()
    .split('\n')
    .pop()!
    .replace(/^"|"$/g, '')
const rectangle = (lat: number, lng: number, north: number, east: number) => {
  const [dLat, dLng] = [north / 111320, east / 99960]
  return [{ lat, lng }, { lat: lat + dLat, lng }, { lat: lat + dLat, lng: lng + dLng }, { lat, lng: lng + dLng }]
}
const DEVICES = [
  { name: 'laptop', width: 1280, height: 900 },
  { name: 'phone', width: 414, height: 896 },
] as const
const overflowing: string[] = []

async function shot(page: Page, journey: string, step: string, device: string) {
  await page.waitForLoadState('networkidle', { timeout: 5_000 }).catch(() => undefined)
  await page.waitForTimeout(400)
  mkdirSync(directory, { recursive: true })
  await page.screenshot({ path: join(directory, `${journey}-${step}-${device}.png`), fullPage: true })
  const wide = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
  if (wide > 1) overflowing.push(`${journey}-${step}-${device}: ${wide}px wider than the screen (${page.url()})`)
}

async function mockPaystack(page: Page) {
  await page.route('https://js.paystack.co/v2/inline.js', (route) =>
    route.fulfill({
      contentType: 'application/javascript',
      body: `window.PaystackPop = function () { return { newTransaction: function (options) { setTimeout(function () { options.onSuccess({ reference: options.reference }) }, 50) } } }`,
    }),
  )
}

async function answerQuestions(page: Page, device: string) {
  for (let step = 1; step <= 12 && /\/questions/.test(page.url()); step++) {
    if (step <= 2) await shot(page, 'customer', `03-question-${step}`, device)
    const title = await page.getByTestId('offer-question').textContent()
    await page.locator('[data-testid^="offer-answer-"]').first().click()
    // The reply shows for a moment before the next question
    await expect
      .poll(async () => !/\/questions/.test(page.url()) || (await page.getByTestId('offer-question').textContent().catch(() => '')) !== title, { timeout: 10_000 })
      .toBe(true)
  }
}

async function fillAddress(page: Page, slug: string, street: string, suburb: string) {
  await page.goto(`/offer/${slug}/address`)
  await page.evaluate(() => sessionStorage.removeItem('evergro-offer-flow'))
  await page.goto(`/offer/${slug}/address`)
  await page.getByTestId('offer-street').fill(street)
  await page.getByTestId('offer-suburb').fill(suburb)
  await page.getByTestId('offer-city').fill('Johannesburg')
  await page.getByTestId('offer-postal-code').fill('2196')
}

async function drawAndSave(page: Page, pin: { lat: number; lng: number }) {
  await page.evaluate(([shapes, at]) => {
    const state = JSON.parse(sessionStorage.getItem('evergro-offer-flow')!)
    sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ ...state, shapes, pin: at }))
  }, [[{ type: 'grass', path: rectangle(pin.lat, pin.lng, 28, 25) }], pin] as const)
  await page.reload()
  await page.getByTestId('measure-save').click()
}

for (const device of DEVICES) {
  test(`customer journey on a ${device.name}`, async ({ page }) => {
    await page.setViewportSize(device)
    await mockPaystack(page)
    execute('portal.tests.e2e_seed.clear_offer_sign_ups')
    const slug = execute('portal.tests.e2e_seed.get_spring_special_slug')
    await page.goto('/')
    await shot(page, 'customer', '01-landing', device.name)
    await page.goto(`/offer/${slug}`)
    await shot(page, 'customer', '01-offer', device.name)
    await fillAddress(page, slug, '29 Walkthrough Avenue', 'Rosebank')
    await shot(page, 'customer', '02-address', device.name)
    await page.getByTestId('offer-address-next').click()
    await expect(page).toHaveURL(/\/questions/)
    await answerQuestions(page, device.name)
    await expect(page).toHaveURL(/\/measure/)
    await shot(page, 'customer', '04-measure', device.name)
    await drawAndSave(page, { lat: -26.205, lng: 28.005 })
    await expect(page).toHaveURL(/\/plan/)
    await shot(page, 'customer', '05-plan', device.name)
    await page.getByTestId('offer-plan-next').click()
    await shot(page, 'customer', '06-details', device.name)
    await page.getByTestId('offer-name').fill('Walker Customer')
    await page.getByTestId('offer-phone').fill(`082 ${String(Date.now()).slice(-7)}`)
    await page.getByTestId('offer-email').fill(`e2e-signup-walk-${device.name}-${Date.now()}@example.com`)
    await page.getByTestId('offer-password').fill('Green lawns 4 every Tuesday!')
    await page.getByTestId('offer-consent').check()
    await page.getByTestId('offer-accept-terms').check()
    await page.getByTestId('offer-send').click()
    await expect(page).toHaveURL(/\/portal\/account\/payments\/card\?first=1/, { timeout: 30_000 })
    await shot(page, 'customer', '07-card', device.name)
    await page.getByRole('button', { name: 'Add card' }).click()
    await page.getByRole('button', { name: 'Continue' }).click()
    const check = page.frameLocator('[data-testid="card-check-frame"]')
    await check.getByRole('checkbox', { name: /charge this card automatically/s }).check()
    await shot(page, 'customer', '07-card-check', device.name)
    await check.getByRole('button', { name: /^Pay R/ }).click()
    await expect(page.getByTestId('offer-success')).toBeVisible({ timeout: 30_000 })
    await shot(page, 'customer', '07-success', device.name)
    for (const [step, path] of [
      ['08-home', '/portal'],
      ['08-schedule', '/portal/schedule'],
      ['08-support', '/portal/support'],
      ['08-account', '/portal/account'],
      ['08-properties', '/portal/account/properties'],
      ['08-payments', '/portal/account/payments'],
      ['08-notifications', '/portal/account/notifications'],
      ['09-refer', '/portal/account/refer'],
    ]) {
      await page.goto(path)
      await shot(page, 'customer', step, device.name)
    }
  })

  test(`out-of-area guest on a ${device.name}`, async ({ page }) => {
    await page.setViewportSize(device)
    execute('portal.tests.e2e_seed.seed_offer_flow')
    await fillAddress(page, 'e2e-offer', '1 Far Road', 'Faraway')
    await page.getByTestId('offer-address-next').click()
    await expect(page).toHaveURL(/\/questions/)
    await answerQuestions(page, `${device.name}-far`)
    await expect(page).toHaveURL(/\/measure/)
    await drawAndSave(page, { lat: -26.5, lng: 28.5 })
    await expect(page).toHaveURL(/\/details/)
    await shot(page, 'customer', '10-far-details', device.name)
    await page.getByTestId('offer-name').fill('Wanda Waiting')
    await page.getByTestId('offer-phone').fill('082 555 0144')
    await page.getByTestId('offer-email').fill('e2e-waitlist@example.com')
    await page.getByTestId('offer-consent').check()
    await page.getByTestId('offer-send').click()
    await expect(page).toHaveURL(/\/waitlist/, { timeout: 30_000 })
    await shot(page, 'customer', '10-waitlist', device.name)
  })

  test(`employee journey on a ${device.name}`, async ({ page, context }) => {
    await page.setViewportSize(device)
    const sid = execute('portal.tests.walkthrough_seed.start_session')
    await context.addCookies([{ name: 'sid', value: sid, url: process.env.E2E_BASE_URL ?? 'http://evergro.local:8000' }])
    try {
      for (const [step, path] of [
        ['01-workspace', '/app/evergro'],
        ['02-route-zone-list', '/app/route-zone'],
        ['02-route-zone-new', '/app/route-zone/new'],
        ['05-address-list', '/app/address?address_type=Billing'],
        ['06-quotation-list', '/app/quotation'],
        ['09-subscription-list', '/app/subscription'],
        ['09-service-visit-list', '/app/service-visit'],
        ['10-properties-by-zone', '/app/query-report/Properties by zone'],
        ['11-waitlist-by-area', '/app/query-report/Waitlist by area'],
        ['12-portal-rollout', '/app/query-report/Portal Rollout'],
      ]) {
        await page.goto(path)
        await page.waitForTimeout(1500)
        await shot(page, 'staff', step, device.name)
      }
      const verified = execute('portal.tests.e2e_seed.seed_verified_address')
      await page.goto(`/app/address/${encodeURIComponent(verified)}`)
      await page.waitForTimeout(2500)
      await shot(page, 'staff', '05-address-verified', device.name)
    } finally {
      execute('portal.tests.walkthrough_seed.end_sessions')
    }
    await page.goto(execute('portal.tests.e2e_seed.seed_quote_link'))
    await shot(page, 'staff', '08-quote-link', device.name)
  })
}

test.afterAll(() => {
  execute('portal.tests.e2e_seed.clear_offer_sign_ups')
  console.log(overflowing.length ? `Screens wider than the window:\n${overflowing.join('\n')}` : 'No screen scrolls sideways')
})
