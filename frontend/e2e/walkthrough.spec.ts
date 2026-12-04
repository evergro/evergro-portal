import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { customer, login, staff } from './helpers'

// Spec 040: the customer and employee journeys at a laptop and a phone width, one screenshot per step, and a list
// of the screens that scroll sideways. Runs only when E2E_WALKTHROUGH_DIR is set (outside the repo). The map needs
// a Google key with billing, so the drawing is put in the flow state, as the offer tests do.
const directory = process.env.E2E_WALKTHROUGH_DIR ?? ''
test.skip(!directory, 'E2E_WALKTHROUGH_DIR is not set')
test.setTimeout(240_000)

const site = process.env.E2E_SITE ?? 'evergro.local'
const benchFolder = join(import.meta.dirname, '..', '..', '..', '..')
const baseURL = process.env.E2E_BASE_URL ?? 'http://evergro.local:8000'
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
  { name: 'desktop', width: 1440, height: 900 },
  { name: 'phone', width: 414, height: 896 },
] as const
const overflowing: string[] = []

async function shot(page: Page, journey: string, step: string, device: string) {
  await page.waitForLoadState('networkidle', { timeout: 5_000 }).catch(() => undefined)
  // The journey's progress bar slides for 700 ms
  await page.waitForTimeout(900)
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
    // A failed sign-up shows only "Something went wrong", so the server's answer goes to the test output
    page.on('response', async (response) => {
      if (response.url().includes('promo.start_subscription') && !response.ok()) console.log(`start_subscription ${response.status()}: ${await response.text()}`)
    })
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
    // The birthday is the portal's calendar in the offer's dark look, not the browser's date field
    await page.locator('#offer-birthday').evaluate((field) => field.scrollIntoView({ block: 'center' }))
    await page.locator('#offer-birthday').click()
    await expect(page.getByRole('grid', { name: 'Calendar dates' })).toBeVisible()
    await page.waitForTimeout(600)
    await page.screenshot({ path: join(directory, `customer-06-birthday-${device.name}.png`) })
    await page.keyboard.press('Escape')
    // The three ways to pay (spec 043): a shot with the year chosen, then back to the R1 card check
    await page.getByTestId('offer-payment-year').click()
    await shot(page, 'customer', '06-payment-choice', device.name)
    await page.getByTestId('offer-payment-service_day').click()
    await page.getByTestId('offer-consent').check()
    await page.getByTestId('offer-accept-terms').check()
    await page.getByTestId('offer-send').click()
    await expect(page).toHaveURL(/\/portal\/account\/payments\/card\?first=1/, { timeout: 30_000 })
    await shot(page, 'customer', '07-card', device.name)
    await page.getByTestId('card-add').click()
    await page.getByTestId('card-notice-continue').click()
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
    await context.addCookies([{ name: 'sid', value: sid, url: baseURL }])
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
      // The Service address on a Subscription offers only the customer's own addresses (spec 041)
      await page.goto(`/app/subscription/${encodeURIComponent(execute('portal.tests.e2e_seed.get_zone_demo_subscription'))}`)
      await page.waitForTimeout(2000)
      const serviceAddress = page.locator('[data-fieldname="custom_service_address"] input')
      await serviceAddress.fill('')
      await serviceAddress.click()
      await page.locator('[data-fieldname="custom_service_address"] ul[role="listbox"]').waitFor({ timeout: 10_000 })
      // The suggestions close on scroll, so this one is the window, not the full page
      await page.screenshot({ path: join(directory, `staff-09-subscription-service-address-${device.name}.png`) })
    } finally {
      execute('portal.tests.walkthrough_seed.end_sessions')
    }
    await page.goto(execute('portal.tests.e2e_seed.seed_quote_link'))
    await shot(page, 'staff', '08-quote-link', device.name)
  })

  test(`member offer and referral link on a ${device.name}`, async ({ page, context, browser }) => {
    await page.setViewportSize(device)
    execute('portal.tests.e2e_seed.seed_member_offer_plan')
    try {
      await context.addCookies([{ name: 'sid', value: execute('portal.tests.e2e_seed.make_referrer_session'), url: baseURL }])
      await page.goto('/portal')
      await expect(page.getByTestId('member-offer')).toBeVisible({ timeout: 30_000 })
      await shot(page, 'customer', '11-member-offer', device.name)
      await page.getByTestId('member-offer-accept').click()
      await expect(page.getByTestId('member-offer-confirm')).toBeVisible()
      await page.getByTestId('member-offer-property').last().click()
      await shot(page, 'customer', '11-member-offer-confirm', device.name)
      await page.getByTestId('member-offer-confirm-accept').click()
      await expect(page.getByTestId('member-offer-done')).toBeVisible()
      await shot(page, 'customer', '11-member-offer-done', device.name)
      const guest = await (await browser.newContext({ viewport: device })).newPage()
      await guest.goto(`/refer/${execute('portal.tests.e2e_seed.get_referral_code')}`)
      await expect(guest.getByTestId('offer-invited-by')).toBeVisible()
      await shot(guest, 'customer', '09-referral-link', device.name)
    } finally {
      execute('portal.tests.e2e_seed.clear_member_offer_plan')
      execute('portal.tests.e2e_seed.end_referrer_sessions')
    }
  })

  test(`notifications and push on a ${device.name}`, async ({ page, browser }) => {
    test.skip(!customer.password, 'E2E_CUSTOMER_PASSWORD is needed')
    await page.setViewportSize(device)
    execute('portal.tests.e2e_notifications_seed.seed_notifications')
    const account = { email: 'e2e-notifications@example.com', password: customer.password }
    await login(page, account)
    await page.goto('/portal')
    await page.locator('[data-testid=notification-bell]:visible').click()
    await page.waitForTimeout(800)
    await shot(page, 'customer', '12-notifications', device.name)
    // The installed app (spec 044 Decision 8) on a phone that was never asked. Push needs https, which dev has not,
    // so the page is told it is secure and gets an empty service worker; nothing is subscribed
    const context = await browser.newContext({ viewport: device })
    await context.addInitScript(() => {
      const original = window.matchMedia.bind(window)
      window.matchMedia = (query: string) =>
        query.includes('display-mode: standalone') ? ({ ...original(query), matches: true, media: query } as MediaQueryList) : original(query)
      Object.defineProperty(window, 'isSecureContext', { get: () => true })
      Object.defineProperty(navigator, 'serviceWorker', { get: () => ({ getRegistration: async () => undefined, register: async () => ({}), ready: new Promise(() => {}) }) })
      // Headless Chromium answers "denied" before anyone was asked
      Object.defineProperty(Notification, 'permission', { get: () => 'default' })
    })
    const app = await context.newPage()
    await login(app, account)
    await app.goto('/portal')
    await expect(app.getByTestId('push-prompt')).toBeVisible()
    await shot(app, 'customer', '13-push-prompt', device.name)
    await app.goto('/portal/account/notifications')
    await expect(app.getByTestId('push-device')).toBeVisible()
    await shot(app, 'customer', '13-push-setting', device.name)
    await context.close()
  })

  test(`skip and reschedule on a ${device.name}`, async ({ page, browser }) => {
    test.skip(!customer.password || !staff.email, 'E2E_CUSTOMER_PASSWORD and E2E_STAFF_* are needed')
    await page.setViewportSize(device)
    const visits = JSON.parse(execute('portal.tests.e2e_visit_changes_seed.seed_visit_changes').replace(/'/g, '"'))
    await login(page, { email: 'e2e-changes@example.com', password: customer.password })
    await page.goto(`/portal/schedule/${visits.skip}`)
    await expect(page.getByTestId('visit-detail')).toBeVisible()
    await shot(page, 'customer', '14-visit', device.name)
    await page.getByTestId('visit-skip').click()
    await expect(page.getByRole('dialog', { name: 'Skip this visit?' })).toBeVisible()
    await shot(page, 'customer', '14-skip-dialog', device.name)
    await page.getByRole('button', { name: 'Skip visit' }).click()
    await expect(page.getByTestId('visit-reason')).toContainText('You skipped this visit')
    await shot(page, 'customer', '14-skipped', device.name)
    await page.goto(`/portal/schedule/${visits.move}`)
    await page.getByTestId('visit-move').click()
    const dialog = page.getByTestId('visit-move-dialog')
    await dialog.locator('label').first().click()
    await dialog.locator('textarea').fill('We have a party on the lawn.')
    await shot(page, 'customer', '14-move-dialog', device.name)
    await page.getByTestId('visit-move-send').click()
    await expect(page.getByTestId('visit-request-waiting')).toBeVisible()
    await shot(page, 'customer', '14-move-waiting', device.name)
    const desk = await (await browser.newContext({ viewport: device })).newPage()
    await login(desk, staff)
    await desk.goto(`/app/service-visit/${visits.move}`)
    await expect(desk.locator('.indicator-pill:visible').filter({ hasText: 'Reschedule requested' }).first()).toBeVisible({ timeout: 30_000 })
    await desk.waitForTimeout(1500)
    await shot(desk, 'staff', '14-reschedule-request', device.name)
    // On a phone Desk puts the form's buttons in the ... menu
    const accept = desk.getByRole('button', { name: 'Accept reschedule' })
    if (!(await accept.isVisible())) {
      await desk.locator('.page-head .menu-btn-group button').first().click()
      await shot(desk, 'staff', '14-reschedule-menu', device.name)
      await desk.locator('.dropdown-menu.show').getByText('Accept reschedule').click()
    } else await accept.click()
    await desk.locator('.modal.show').getByRole('button', { name: 'Yes' }).click()
    await expect(desk.locator('.indicator-pill').filter({ hasText: 'Rescheduled' }).first()).toBeVisible()
    await shot(desk, 'staff', '14-reschedule-accepted', device.name)
    await page.reload()
    await expect(page.getByTestId('visit-reason')).toContainText('at your request')
    await shot(page, 'customer', '14-moved', device.name)
  })
}

test.afterAll(() => {
  execute('portal.tests.e2e_seed.clear_offer_sign_ups')
  console.log(overflowing.length ? `Screens wider than the window:\n${overflowing.join('\n')}` : 'No screen scrolls sideways')
})
