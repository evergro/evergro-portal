import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'

// A guest goes through a Campaign's steps with real data (spec 025). The map needs a Google key with billing, so
// the drawn shapes are put in the flow state, as the measure step would leave them.
const site = process.env.E2E_SITE ?? 'evergro.local'
const metres = (north: number, east: number) => [north / 111320, east / 99960]
const rectangle = (lat: number, lng: number, north: number, east: number) => {
  const [dLat, dLng] = metres(north, east)
  return [{ lat, lng }, { lat: lat + dLat, lng }, { lat: lat + dLat, lng: lng + dLng }, { lat, lng: lng + dLng }]
}

// The conversation's replies and the working-out screen take longer than the default 30 seconds
test.setTimeout(90_000)
test.beforeAll(() => {
  execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_seed.seed_offer_flow'], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' })
})

async function fillDetails(page: Page, email = 'e2e-offer-guest@example.com') {
  await page.getByTestId('offer-name').fill('E2E Guest')
  await page.getByTestId('offer-phone').fill('082 555 0177')
  await page.getByTestId('offer-email').fill(email)
  await page.getByTestId('offer-consent').check()
}

// Spec 048: address, questions, measure, the details with consent, the working out, the plan, then Start your plan
test('a guest leaves their details before the price, then starts the plan with only what is left', async ({ page }) => {
  await page.goto('/offer/e2e-offer/address')
  await page.evaluate(() => sessionStorage.removeItem('evergro-offer-flow'))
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
  // Two questions: address, two answers, drawing and details are five steps, and the bar moves one each (spec 052)
  const bar = page.getByTestId('journey-progress')
  await expect(bar).toHaveAttribute('aria-valuenow', '33')
  await page.getByTestId('offer-answer-goal-green').click()
  await page.getByTestId('offer-answer-dog-yes').click()
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/measure/)

  await page.evaluate((shapes) => {
    const state = JSON.parse(sessionStorage.getItem('evergro-offer-flow')!)
    sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ ...state, shapes, pin: { lat: -26.205, lng: 28.005 } }))
  }, [{ type: 'grass', path: rectangle(-26.205, 28.005, 28, 25) }])
  // The plan needs the details first
  await page.goto('/offer/e2e-offer/plan')
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/details/)
  await expect(page.getByTestId('offer-address-summary')).toContainText('Johannesburg 2196')
  await expect(page.getByTestId('offer-details-form')).not.toContainText('Birthday')
  await page.getByTestId('offer-name').fill('E2E Guest')
  await page.getByTestId('offer-phone').fill('082 555 0177')
  await page.getByTestId('offer-email').fill('e2e-offer-guest@example.com')
  await page.getByTestId('offer-send').click()
  await expect(page.getByTestId('offer-error')).toContainText('tick the box')
  await page.getByTestId('offer-consent').check()
  await page.getByTestId('offer-send').click()

  // The same working-out screen the waitlist has, then the plan
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/plan/)
  await expect(page.getByTestId('offer-working-out')).toBeVisible()
  await expect(page.getByTestId('offer-plan')).toBeVisible()
  await expect(page.getByTestId('journey-progress')).toHaveCount(0)
  await expect(page.getByTestId('offer-package-PKG-PREMIUM')).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByTestId('offer-package-PKG-ESSENTIAL').getByTestId('offer-package-price')).toContainText('R1')
  await expect(page.getByTestId('offer-addon-SRV-POOP-SCOOP-ADDON')).toHaveAttribute('aria-checked', 'true')
  // No last-cut answer of "Longer than that": no clean-up at all (spec 048 Decision 1)
  await expect(page.getByTestId('offer-addon-SRV-CLEANUP')).toHaveCount(0)
  await page.getByTestId('offer-plan-next').click()

  // Start your plan: the details as a summary with Edit, no name, phone or email fields (spec 048 Decision 5)
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/start/)
  await expect(page.getByRole('heading', { name: 'Start your plan' })).toBeVisible()
  await expect(page.getByTestId('offer-details-summary')).toContainText('E2E Guest')
  await expect(page.getByTestId('offer-details-summary')).toContainText('e2e-offer-guest@example.com')
  await expect(page.getByTestId('offer-details-summary')).toContainText('Johannesburg 2196')
  await expect(page.getByTestId('offer-name')).toHaveCount(0)
  await expect(page.getByTestId('offer-consent')).toHaveCount(0)
  await page.getByTestId('offer-send').click()
  await expect(page.getByTestId('offer-error')).toContainText('at least 8')
  await page.getByTestId('offer-password').fill('Green lawns 4 every Tuesday!')
  await page.getByTestId('offer-send').click()
  await expect(page.getByTestId('offer-error')).toContainText('accept the terms and conditions')
  await expect(page.locator('label').filter({ has: page.getByTestId('offer-accept-terms') })).toHaveText('I accept the terms and conditions.')
  await expect(page.getByTestId('offer-send')).toHaveText(/Start my plan/)

  // Edit goes to the details and Save comes straight back
  await page.getByTestId('offer-details-edit').click()
  await expect(page).toHaveURL(/\/details\?then=start/)
  await page.getByTestId('offer-name').fill('E2E Guest Edited')
  await page.getByTestId('offer-send').click()
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/start/)
  await expect(page.getByTestId('offer-details-summary')).toContainText('E2E Guest Edited')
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
  const answers = ['goal-simple', 'today-self', 'lastcut-long', 'bother-time', 'home-none', 'look-sharp', 'access-open', 'wow-done']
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
  await page.goto('/offer/e2e-conversation/details')
  await fillDetails(page)
  await page.getByTestId('offer-send').click()
  await expect(page.getByTestId('offer-plan-heading')).toHaveText('We recommend Standard.')
  const standard = page.getByTestId('offer-package-PKG-STANDARD')
  const panel = page.getByTestId('offer-plan-panel')
  await expect(standard).toHaveAttribute('aria-selected', 'true')
  await expect(standard.getByTestId('offer-recommended-badge')).toBeVisible()
  await expect(page).toHaveURL(/plan=standard/)
  await expect(panel.getByTestId('offer-panel-name')).toHaveText('Standard Yard Maintenance - Weekly')
  await expect(panel.getByTestId('offer-reasons')).toContainText('of garden beds, so Standard looks after them')
  await expect(panel.getByTestId('offer-reasons')).toContainText('always sharp, so we come every week')
  await expect(panel.getByTestId('offer-package-measured')).toContainText('garden beds 80 m²')
  await expect(page.getByTestId('offer-plan')).toContainText('No VAT is added')
  // The summary: the chosen package, the add-ons, the month's total and the once-off apart (spec 052)
  await expect(page.getByTestId('offer-summary')).toContainText('Standard Yard Maintenance - Weekly')
  await expect(page.getByTestId('offer-plan-total')).toContainText(/Each month\s*R[\d\s,]+/)
  await expect(page.getByTestId('offer-plan-once-off')).toContainText(/R[\d\s]+/)
  // The panel: what Standard adds to Essential, and everything it keeps (spec 060)
  await expect(panel.getByTestId('offer-package-added')).toContainText('Flower bed maintenance')
  await expect(panel.getByTestId('offer-package-added')).toContainText('Hard surface weed control')
  await expect(panel.getByTestId('offer-package-added')).not.toContainText('Mowing and edging')
  await expect(panel.getByTestId('offer-package-kept')).toContainText('Everything in Essential')
  await expect(panel.getByTestId('offer-package-kept')).toContainText('Mowing and edging')
  await expect(panel).not.toContainText('visits a month')
  // No paving drawn: the retired weed control add-on is gone; the clean-up has its once-off price for this lawn
  await expect(page.getByTestId('offer-addon-SRV-PAVE-WEED-ADDON')).toHaveCount(0)
  await expect(page.getByTestId('offer-addon-SVC-EDGE')).toHaveCount(0)
  // "Longer than that": the clean-up is ticked, locked and priced for this lawn (spec 048 Decision 1)
  const cleanUp = page.getByTestId('offer-addon-SRV-CLEANUP')
  await expect(cleanUp).toContainText(/R[\d\s\u00a0]+ once-off/)
  await expect(cleanUp.getByTestId('offer-addon-about')).not.toBeEmpty()
  await expect(cleanUp).toHaveAttribute('aria-checked', 'true')
  await expect(cleanUp.getByTestId('offer-addon-required')).toBeVisible()
  await expect(cleanUp).toHaveAttribute('aria-disabled', 'true')
  await cleanUp.click({ force: true })
  await expect(cleanUp).toHaveAttribute('aria-checked', 'true')
  // A tap on Premium shows the whole of it, and the address follows
  await page.getByTestId('offer-package-PKG-PREMIUM').click()
  await expect(page).toHaveURL(/plan=premium/)
  await expect(panel.getByTestId('offer-package-added')).toContainText('fertilization and lawn weed control')
  await expect(panel.getByTestId('offer-package-kept')).toContainText('Everything in Standard')
  await expect(panel).not.toContainText('aeration')
  await expect(page.getByTestId('offer-package-PKG-PREMIUM')).toHaveAttribute('aria-selected', 'true')
  // A refresh keeps the choice
  await page.reload()
  await expect(page.getByTestId('offer-package-PKG-PREMIUM')).toHaveAttribute('aria-selected', 'true')
  await page.getByTestId('offer-plan-next').click()
  await expect(page).toHaveURL(/\/offer\/e2e-conversation\/start/)
})

test('the visitor switches between Weekly and Biweekly on the plan, and every price follows', async ({ page }) => {
  await page.goto('/offer/e2e-conversation/address')
  // The address page saves the campaign's question count when it loads; wait, so it cannot overwrite what we put in
  await page.waitForLoadState('networkidle')
  await page.evaluate((shapes) => sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ campaign: 'e2e-conversation', street: '1 Oak Road', suburb: 'Rosebank', city: 'Johannesburg', postalCode: '2196', answers: { look: 'relaxed' }, shapes, pin: { lat: -26.205, lng: 28.005 }, details: { name: 'E2E Guest', phone: '082 555 0177', email: 'e2e@example.com' }, consent: true })), [{ type: 'grass', path: rectangle(-26.205, 28.005, 28, 25) }])
  await page.goto('/offer/e2e-conversation/plan')
  await expect(page.getByTestId('offer-plan')).toContainText('biweekly plan')
  await expect(page.getByTestId('offer-frequency-Fortnightly')).toHaveAttribute('aria-checked', 'true')
  const price = (id: string) => page.getByTestId(`offer-package-${id}`).getByTestId('offer-package-price')
  const money = async (id: string) => Number(((await price(id).textContent()) ?? '').replace(/[^\d,.]/g, '').replace(/\s/g, '').replace(',', '.'))
  const biweekly = await money('PKG-ESSENTIAL')
  await page.getByTestId('offer-package-PKG-PREMIUM').click()
  await page.getByTestId('offer-frequency-Weekly').click()
  await expect(page.getByTestId('offer-plan')).toContainText('weekly plan')
  await expect(page.getByTestId('offer-frequency-Weekly')).toHaveAttribute('aria-checked', 'true')
  await expect.poll(() => money('PKG-ESSENTIAL')).toBeGreaterThan(biweekly)
  // The package choice stays, and its name says Weekly
  await expect(page.getByTestId('offer-package-PKG-PREMIUM')).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByTestId('offer-panel-name')).toHaveText('Premium Yard Maintenance - Weekly')
  await expect(page.getByTestId('offer-summary')).toContainText('every week')
  await page.getByTestId('offer-frequency-Fortnightly').click()
  await expect(page.getByTestId('offer-panel-name')).toHaveText('Premium Yard Maintenance - Biweekly')
  await expect(page.getByTestId('offer-summary')).toContainText('every 2 weeks')
})

// Spec 052: on a phone the total and Continue stay at the bottom; on a laptop the summary stays beside the packages
for (const [width, height] of [[414, 896], [1280, 800]]) {
  test(`the total and Continue stay in view at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height })
    await page.goto('/offer/e2e-conversation/address')
    await page.waitForLoadState('networkidle')
    await page.evaluate((shapes) => sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ campaign: 'e2e-conversation', street: '1 Oak Road', suburb: 'Rosebank', city: 'Johannesburg', postalCode: '2196', answers: {}, shapes, pin: { lat: -26.205, lng: 28.005 }, details: { name: 'E2E Guest', phone: '082 555 0177', email: 'e2e@example.com' }, consent: true })), [{ type: 'grass', path: rectangle(-26.205, 28.005, 28, 25) }])
    await page.goto('/offer/e2e-conversation/plan')
    const next = page.getByTestId('offer-plan-next')
    await expect(next).toBeVisible()
    await page.getByTestId('offer-package-PKG-ESSENTIAL').scrollIntoViewIfNeeded()
    await page.mouse.wheel(0, 500)
    await expect(next).toBeInViewport({ ratio: 1 })
    await expect(page.getByTestId('offer-plan-total')).toBeInViewport({ ratio: 1 })
    const [button, card] = await Promise.all([next.boundingBox(), page.getByTestId('offer-package-PKG-ESSENTIAL').boundingBox()])
    if (width > 800) expect(button!.x).toBeGreaterThan(card!.x + card!.width)
    else expect(height - (button!.y + button!.height)).toBeLessThan(40)
    // The three pills sit in one row with nothing clipped, the badge shows, and a phone has no sideways scroll (spec 060)
    const boxes = await Promise.all(['ESSENTIAL', 'STANDARD', 'PREMIUM'].map((name) => page.getByTestId(`offer-package-PKG-${name}`).boundingBox()))
    expect(new Set(boxes.map((box) => Math.round(box!.y))).size).toBe(1)
    for (const box of boxes) expect(box!.x + box!.width).toBeLessThanOrEqual(width)
    await expect(page.getByTestId('offer-recommended-badge')).toBeVisible()
    const pillTexts = page.getByTestId('offer-pills').locator('[role=tab]')
    for (let index = 0; index < 3; index += 1) expect(await pillTexts.nth(index).evaluate((pill) => pill.scrollWidth <= pill.clientWidth + 1)).toBe(true)
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0)
  })
}
