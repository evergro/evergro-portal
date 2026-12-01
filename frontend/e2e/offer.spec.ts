import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'

// A guest opens a Campaign's offer page (spec 024)
test.beforeAll(() => {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_offer'], {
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

test('an unknown offer says it has ended and offers a call', async ({ page }) => {
  await page.goto('/offer/no-such-offer')
  await expect(page.getByRole('heading', { name: 'This offer has ended' })).toBeVisible()
  await expect(page.getByTestId('offer-ended')).toBeVisible()
  await expect(page.getByTestId('offer-standard')).toHaveAttribute('href', /\/offer\/standard\/address$/)
})

test('the ended page starts the flow with no deal', async ({ page }) => {
  await page.goto('/offer/no-such-offer')
  await page.getByTestId('offer-standard').click()
  await expect(page).toHaveURL(/\/offer\/standard\/address$/)
  await expect(page.getByTestId('offer-street')).toBeVisible()
})

// The landing page fits one screen: the document is never taller than the viewport (owner, 2026-12-02)
for (const [width, height] of [[360, 640], [414, 896], [768, 1024], [1440, 900]]) {
  for (const path of ['/offer/e2e-offer', '/offer/no-such-offer']) {
    test(`${path} does not scroll at ${width}x${height}`, async ({ page }) => {
      await page.setViewportSize({ width, height })
      await page.goto(path)
      await expect(page.getByTestId(path.includes('no-such') ? 'offer-standard' : 'offer-cta')).toBeVisible()
      const sizes = await page.evaluate(() => ({ document: document.documentElement.scrollHeight, viewport: window.innerHeight, body: document.body.scrollHeight }))
      expect(sizes.document).toBe(sizes.viewport)
      expect(sizes.body).toBeLessThanOrEqual(sizes.viewport)
      const button = await page.getByTestId(path.includes('no-such') ? 'offer-standard' : 'offer-cta').boundingBox()
      expect(button!.y + button!.height).toBeLessThanOrEqual(height)
    })
  }
}

test('the offer details open behind a link', async ({ page }) => {
  await page.goto('/offer/e2e-offer')
  await page.getByTestId('offer-details-open').click()
  await expect(page.getByTestId('offer-details')).toContainText('Sign up before the end of the month')
})
