import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'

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

test('an unknown, ended or future address lands on the standard page', async ({ page }) => {
  await page.goto('/offer/no-such-offer')
  await expect(page).toHaveURL(/\/offer\/standard$/)
  await expect(page.getByTestId('offer-cta')).toHaveAttribute('href', /\/offer\/standard\/address$/)
  await expect(page.getByTestId('offer-reward')).toHaveCount(0)
  await expect(page.getByText(/^Ends /)).toHaveCount(0)
})

test('the standard page starts the flow with no deal', async ({ page }) => {
  await page.goto('/offer/no-such-offer')
  await page.getByTestId('offer-cta').click()
  await expect(page).toHaveURL(/\/offer\/standard\/address$/)
  await expect(page.getByTestId('offer-street')).toBeVisible()
})

test('a hero image is shown clean, and the packages become chips', async ({ page }) => {
  await page.goto('/offer/e2e-hero-offer')
  const hero = page.getByTestId('offer-hero')
  await expect(hero).toBeVisible()
  const style = await hero.evaluate((element) => {
    const css = getComputedStyle(element)
    return { opacity: css.opacity, filter: css.filter, parent: element.parentElement?.querySelectorAll('img').length }
  })
  expect(style.opacity).toBe('1')
  expect(style.filter).toBe('none')
  await expect(page.getByTestId('offer-package-chips')).toBeVisible()
  await expect(page.getByTestId('offer-packages')).toHaveCount(0)
})

test('the header has the Support menu with call and WhatsApp', async ({ page }) => {
  await page.goto('/offer/e2e-offer')
  await page.getByTestId('promo-support').click()
  await expect(page.getByTestId('support-call')).toContainText('Call us')
  await expect(page.getByTestId('support-whatsapp')).toContainText('WhatsApp us')
})

// No white strip where a scrollbar would be: every bare promo page gives the page behind it the brand colour (owner, 2026-12-02)
for (const path of ['/offer/e2e-offer', '/offer/standard/address', '/offer/standard/questions', '/offer/standard/done']) {
  test(`${path} has the brand colour behind the page`, async ({ page }) => {
    await page.goto('/offer/standard/address')
    await page.evaluate(() => sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ campaign: 'standard', street: '12 Acacia Road', suburb: 'Rosebank', city: 'Johannesburg', postalCode: '2196' })))
    await page.goto(path)
    await page.waitForTimeout(500)
    const html = await page.evaluate(() => ({ background: getComputedStyle(document.documentElement).backgroundColor, scheme: getComputedStyle(document.documentElement).colorScheme }))
    expect(html.background).toBe('rgb(7, 59, 36)')
    expect(html.scheme).toBe('dark')
  })
}

// The landing page fits one screen: the document is never taller than the viewport (owner, 2026-12-02)
for (const [width, height] of [[360, 640], [414, 896], [768, 1024], [1440, 900]]) {
  for (const path of ['/offer/e2e-offer', '/offer/e2e-hero-offer', '/offer/no-such-offer']) {
    test(`${path} does not scroll at ${width}x${height}`, async ({ page }) => {
      await page.setViewportSize({ width, height })
      await page.goto(path)
      await expect(page.getByTestId('offer-cta')).toBeVisible()
      const sizes = await page.evaluate(() => ({ document: document.documentElement.scrollHeight, viewport: window.innerHeight, body: document.body.scrollHeight }))
      expect(sizes.document).toBe(sizes.viewport)
      expect(sizes.body).toBeLessThanOrEqual(sizes.viewport)
      const button = await page.getByTestId('offer-cta').boundingBox()
      expect(button!.y + button!.height).toBeLessThanOrEqual(height)
    })
  }
}

test('the offer details open behind a link', async ({ page }) => {
  await page.goto('/offer/e2e-offer')
  await expect(page.getByTestId('offer-details-open')).toHaveText('Terms and conditions')
  await page.getByTestId('offer-details-open').click()
  await expect(page.getByRole('dialog', { name: 'Terms and conditions' })).toContainText('Terms for the e2e offer')
  await expect(page.getByTestId('offer-terms').locator('h3')).toBeVisible()
})
