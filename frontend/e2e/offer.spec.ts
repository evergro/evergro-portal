import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { isLight, readPixels } from './pixels'

// A guest opens a Campaign's offer page (spec 024)
test.beforeAll(() => {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_hero_offer'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
})

test('a guest sees a running offer with its reward and a contact button', async ({ page }) => {
  await page.goto('/offer/e2e-offer')
  await expect(page.getByRole('heading', { name: 'Your first cut is on us' })).toBeVisible()
  await expect(page.getByTestId('offer-reward')).toHaveText('15% off')
  await expect(page.getByTestId('offer-cta')).toHaveAttribute('href', /\/offer\/e2e-offer\/address$/)
})

test('an address that names no offer is a 404 page that links to the standard offer (spec 059)', async ({ page }) => {
  const response = await page.goto('/offer/no-such-offer')
  expect(response?.status()).toBe(404)
  await expect(page.locator('a[href="/offer/standard"]').first()).toBeVisible()
})

test('the standard page starts the flow with no deal', async ({ page }) => {
  await page.goto('/offer/standard')
  await expect(page.getByTestId('offer-reward')).toHaveCount(0)
  await expect(page.getByText(/^Ends /)).toHaveCount(0)
  await page.getByTestId('offer-cta').click()
  await expect(page).toHaveURL(/\/offer\/standard\/address$/)
  await expect(page.getByTestId('offer-street')).toBeVisible()
})

test('a hero image is shown clean, and the landing page never shows the packages', async ({ page }) => {
  await page.goto('/offer/e2e-hero-offer')
  const hero = page.getByTestId('offer-hero')
  await expect(hero).toBeVisible()
  const style = await hero.evaluate((element) => {
    const css = getComputedStyle(element)
    return { opacity: css.opacity, filter: css.filter, parent: element.parentElement?.querySelectorAll('img').length }
  })
  expect(style.opacity).toBe('1')
  expect(style.filter).toBe('none')
  await expect(page.getByTestId('offer-package-chips')).toHaveCount(0)
  await expect(page.getByTestId('offer-packages')).toHaveCount(0)
  await page.goto('/offer/e2e-offer')
  await expect(page.getByTestId('offer-brand-panel')).toBeVisible()
  await expect(page.getByText('Essential', { exact: true })).toHaveCount(0)
})

// The way out of an offer is the Evergro logo, to the public landing page, on a phone and on a laptop (hotfix 2026-12-07).
// The app's own "/" redirects to /portal, so the logo must be a plain link and show on the phone's story page too.
for (const [device, size] of [['phone', { width: 390, height: 844 }], ['laptop', { width: 1280, height: 800 }]] as const) {
  test(`the logo on the offer leaves for the landing page, not the portal, on a ${device}`, async ({ page }) => {
    await page.setViewportSize(size)
    await page.goto('/offer/e2e-offer')
    const logo = page.getByTestId('offer-logo')
    await expect(logo).toBeVisible()
    await expect(logo).toHaveAttribute('href', '/')
    await logo.click()
    await page.waitForURL((url) => url.pathname === '/')
    await expect(page).not.toHaveURL(/\/portal|\/login/)
  })
}

test('the header has the Support menu with call and WhatsApp', async ({ page }) => {
  await page.goto('/offer/e2e-offer')
  await page.getByTestId('promo-support').click()
  await expect(page.getByTestId('support-call')).toContainText('Call us')
  await expect(page.getByTestId('support-whatsapp')).toContainText('WhatsApp us')
})

// No white strip at the right edge of any dark promo page, with scrollbars visible, where the page scrolls and where it does not
// (owner, 2026-12-02). The edge columns are read from a screenshot, so the real scrollbar track is looked at.
const FLOW_STATE = { campaign: 'standard', street: '12 Acacia Road', suburb: 'Rosebank', city: 'Johannesburg', postalCode: '2196', pin: { lat: -26.205, lng: 28.005 }, shapes: [] }
for (const path of ['/offer/e2e-offer', '/offer/e2e-hero-offer', '/offer/standard', '/offer/standard/address', '/offer/standard/questions', '/offer/standard/details', '/offer/standard/done']) {
  for (const [width, height] of [[1280, 800], [1280, 360], [414, 896]]) {
    test(`${path} has no light strip at the right edge at ${width}x${height}`, async ({ page }) => {
      await page.setViewportSize({ width, height })
      await page.goto('/offer/standard/address')
      // The address page saves the campaign's question count when it loads; wait, so it cannot overwrite what we put in
      await page.waitForLoadState('networkidle')
      await page.evaluate((state) => sessionStorage.setItem('evergro-offer-flow', JSON.stringify(state)), FLOW_STATE)
      await page.goto(path)
      await page.waitForTimeout(900)
      const html = await page.evaluate(() => ({ background: getComputedStyle(document.documentElement).backgroundColor, scheme: getComputedStyle(document.documentElement).colorScheme }))
      expect(html.background).toBe('rgb(7, 59, 36)')
      expect(html.scheme).toBe('dark')
      const pixels = readPixels(await page.screenshot())
      for (let x = pixels.width - 24; x < pixels.width; x++) {
        let light = 0
        for (let y = 0; y < pixels.height; y += 4) if (isLight(pixels.at(x, y))) light++
        expect(light, `column ${x - pixels.width} is light`).toBeLessThan(pixels.height / 4 / 2)
      }
    })
  }
}

// Every step that does not really need length fits the viewport: the page never scrolls, and the step's own area does not either.
// Steps that do need length (details with its terms, the plan) may scroll, but only inside their own area (owner, 2026-12-02).
const SIZES = [[360, 640], [414, 896], [768, 1024], [1440, 900]]
const getFit = (page: Page) =>
  page.evaluate(() => {
    const area = document.querySelector('.promo-scroll')
    return { document: document.documentElement.scrollHeight, viewport: window.innerHeight, body: document.body.scrollHeight, inner: area ? area.scrollHeight - area.clientHeight : 0 }
  })

for (const [width, height] of SIZES) {
  for (const path of ['/offer/e2e-offer', '/offer/e2e-hero-offer', '/offer/standard', '/offer/e2e-members-offer']) {
    test(`${path} does not scroll at ${width}x${height}`, async ({ page }) => {
      await page.setViewportSize({ width, height })
      await page.goto(path)
      const button = page.getByTestId(path.includes('members') ? 'offer-login' : 'offer-cta')
      await expect(button).toBeVisible()
      const fit = await getFit(page)
      expect(fit.document).toBe(fit.viewport)
      expect(fit.body).toBeLessThanOrEqual(fit.viewport)
      const box = await button.boundingBox()
      expect(box!.y + box!.height).toBeLessThanOrEqual(height)
    })
  }

  test(`the address, every question and the done page fit at ${width}x${height}`, async ({ page }) => {
    test.setTimeout(90_000)
    await page.setViewportSize({ width, height })
    await page.goto('/offer/standard/address')
    await page.getByTestId('offer-street').fill('12 Acacia Road')
    await page.getByTestId('offer-suburb').fill('Rosebank')
    await page.getByTestId('offer-city').fill('Johannesburg')
    await page.getByTestId('offer-postal-code').fill('2196')
    expect(await getFit(page)).toMatchObject({ inner: 0 })
    expect((await getFit(page)).document).toBe(height)
    await page.getByTestId('offer-address-next').click()
    await expect(page.getByTestId('offer-address-next')).toContainText('Got it')
    for (let index = 0; index < 20; index++) {
      const question = page.getByTestId('offer-question')
      await expect(question).toBeVisible()
      const title = await question.textContent()
      const fit = await getFit(page)
      expect(fit.document, `${title} document`).toBe(fit.viewport)
      expect(fit.inner, `${title} scrolls inside`).toBeLessThanOrEqual(0)
      await page.locator('[role=radio]').first().click()
      await expect(page.getByTestId('offer-reply')).not.toBeEmpty()
      if (/measure$/.test(page.url())) break
      await expect(question).not.toHaveText(title!, { timeout: 5000 }).catch(() => undefined)
      if (/measure$/.test(page.url())) break
    }
    await page.evaluate(() => sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ campaign: 'standard', street: 'a', suburb: 'b', city: 'c', postalCode: '2196', pin: { lat: -26.2, lng: 28 }, shapes: [] })))
    await page.goto('/offer/standard/done')
    const done = await getFit(page)
    expect(done.document).toBe(done.viewport)
    expect(done.inner).toBeLessThanOrEqual(0)
  })

  test(`the details step scrolls only inside its own area at ${width}x${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height })
    await page.goto('/offer/e2e-offer/address')
    // The address page saves the campaign's question count when it loads; wait, so it cannot overwrite what we put in
    await page.waitForLoadState('networkidle')
    await page.evaluate(() => sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ campaign: 'e2e-offer', street: 'a', suburb: 'b', city: 'c', postalCode: '2196' })))
    await page.goto('/offer/e2e-offer/details')
    await expect(page.getByTestId('offer-send')).toBeVisible()
    const fit = await getFit(page)
    expect(fit.document).toBe(fit.viewport)
  })
}

test('the offer details open behind a link', async ({ page }) => {
  await page.goto('/offer/e2e-offer')
  await expect(page.getByTestId('offer-details-open')).toHaveText('Terms and conditions')
  await page.getByTestId('offer-details-open').click()
  await expect(page.getByRole('dialog', { name: 'Terms and conditions' })).toContainText('Terms for the e2e offer')
  await expect(page.getByTestId('offer-terms').locator('h3')).toBeVisible()
})

// Evergro's Google rating, from a seeded cache: Google is not called while billing is off (spec 039)
test('the offer page and the landing page show the cached Google rating', async ({ page }) => {
  const run = (method: string) =>
    execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' })
  run('seed_google_rating')
  await page.goto('/offer/e2e-offer')
  await expect(page.getByTestId('google-rating')).toContainText('37 Google reviews')
  await expect(page.getByTestId('google-rating')).toContainText('4.8')
  await page.goto('/')
  await expect(page.getByTestId('google-rating')).toContainText('Naledi M.')
  await expect(page.getByTestId('google-rating')).toContainText('Posted on Google')
  run('clear_google_rating')
  await page.goto('/offer/e2e-offer')
  await expect(page.getByTestId('offer-cta')).toBeVisible()
  await expect(page.getByTestId('google-rating')).toHaveCount(0)
  // The landing page on wide desktops shows the three reviews too (owner, 2026-12-03, spec 041)
  run('seed_google_rating')
  try {
    for (const width of [1440, 1920]) {
      await page.setViewportSize({ width, height: 1000 })
      await page.goto('/')
      const reviews = page.getByTestId('google-rating').locator('.review')
      await expect(reviews).toHaveCount(3)
      await reviews.first().scrollIntoViewIfNeeded()
      await expect(reviews.first()).toBeVisible()
      await expect(page.getByTestId('about-rating')).toContainText('4.8/5')
    }
  } finally {
    // Never leave the made-up rating on the site: the real one, or none (spec 041)
    run('restore_google_rating')
  }
})

// Spec 049 Decisions 15 and 16: on a phone the offer is a full-screen story and the questions follow it; desktop is unchanged
test('on a phone the offer is a full-screen story with Skip, the button, the terms and the notice', async ({ page }) => {
  await page.setViewportSize({ width: 414, height: 896 })
  await page.goto('/offer/e2e-hero-offer')
  await expect(page.getByTestId('offer-story')).toBeVisible()
  const hero = await page.getByTestId('offer-hero-mobile').boundingBox()
  expect(hero).toMatchObject({ x: 0, y: 0, width: 414, height: 896 })
  await expect(page.getByTestId('offer-skip')).toHaveAttribute('href', /\/offer\/e2e-hero-offer\/address$/)
  await expect(page.getByTestId('offer-cta')).toHaveAttribute('href', /\/offer\/e2e-hero-offer\/address$/)
  await expect(page.getByTestId('google-rating')).toBeVisible()
  const footer = page.getByTestId('offer-story-footer')
  await expect(footer).toContainText("Contact us to stop")
  await expect(page.getByTestId('offer-story')).not.toContainText(/cancel any ?time/i)
  await page.getByTestId('offer-details-open').click()
  await expect(page.getByTestId('offer-terms')).toBeVisible()
  await page.setViewportSize({ width: 1280, height: 800 })
  await expect(page.getByTestId('offer-story')).toHaveCount(0)
  await expect(page.getByTestId('offer-hero')).toBeVisible()
})

test('on a phone a question shows its picture full-bleed and the answers at the bottom', async ({ page }) => {
  await page.setViewportSize({ width: 414, height: 896 })
  await page.goto('/offer/standard/address')
  // The address page saves the campaign's question count when it loads; wait, so it cannot overwrite what we put in
  await page.waitForLoadState('networkidle')
  await page.evaluate((state) => sessionStorage.setItem('evergro-offer-flow', JSON.stringify(state)), FLOW_STATE)
  await page.goto('/offer/standard/questions')
  const picture = page.getByTestId('step-story-image')
  await expect(picture).toBeVisible()
  expect(await picture.boundingBox()).toMatchObject({ x: 0, width: 414, height: 896 })
  const lastAnswer = await page.locator('[data-testid^=offer-answer-]').last().boundingBox()
  expect(lastAnswer!.y).toBeGreaterThan(896 / 2)
  await page.setViewportSize({ width: 1280, height: 800 })
  await expect(picture).toBeHidden()
  await expect(page.getByTestId('step-aside')).toBeVisible()
})
