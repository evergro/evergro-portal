import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'

// The one-screen offer page and the ended page for docs/guides (spec 025). Runs only when E2E_SCREENSHOT_DIR is set, after seed_offer.
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory, 'E2E_SCREENSHOT_DIR is needed')
test.use({ deviceScaleFactor: 2 })

for (const scheme of ['light', 'dark'] as const) {
  for (const [name, width, height] of [['phone-small', 360, 640], ['phone', 414, 896], ['tablet', 768, 1024], ['laptop', 1440, 900]] as const) {
    test(`landing ${name} ${scheme}`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme })
      await page.setViewportSize({ width, height })
      mkdirSync(directory, { recursive: true })
      for (const [file, path] of [['landing', '/offer/e2e-offer'], ['hero', '/offer/e2e-hero-offer'], ['members', '/offer/e2e-members-offer'], ['standard', '/offer/no-such-offer']]) {
        await page.goto(path)
        await page.waitForTimeout(600)
        await page.screenshot({ path: join(directory, `offer-${file}-${name}-${scheme}.png`) })
      }
    })
  }
}

// Spec 049: a question as the next page of the story on a phone
test('a question on a phone', async ({ page }) => {
  mkdirSync(directory, { recursive: true })
  await page.setViewportSize({ width: 414, height: 896 })
  await page.goto('/offer/standard/address')
  // The address page saves the campaign's question count when it loads; wait, so it cannot overwrite what we put in
  await page.waitForLoadState('networkidle')
  await page.evaluate(() => sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ campaign: 'standard', street: '12 Acacia Road', suburb: 'Rosebank', city: 'Johannesburg', postalCode: '2196', pin: { lat: -26.205, lng: 28.005 }, shapes: [] })))
  await page.goto('/offer/standard/questions')
  await page.waitForTimeout(1200)
  await page.screenshot({ path: join(directory, 'offer-question-phone-light.png') })
})
