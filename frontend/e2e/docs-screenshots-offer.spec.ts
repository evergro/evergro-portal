import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'

// Offer flow screenshots for docs/guides (spec 025). Runs only when E2E_SCREENSHOT_DIR is set, after offer-flow.spec.ts has seeded e2e-offer.
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory, 'E2E_SCREENSHOT_DIR is needed')
test.use({ deviceScaleFactor: 2, viewport: { width: 390, height: 844 } })

const metres = (north: number, east: number) => [north / 111320, east / 99960]
const rectangle = (lat: number, lng: number, north: number, east: number) => {
  const [dLat, dLng] = metres(north, east)
  return [{ lat, lng }, { lat: lat + dLat, lng }, { lat: lat + dLat, lng: lng + dLng }, { lat, lng: lng + dLng }]
}

for (const scheme of ['light', 'dark'] as const) {
  test.describe(scheme, () => {
    test.use({ colorScheme: scheme })

    test(`the offer steps in ${scheme}`, async ({ page }) => {
      mkdirSync(directory, { recursive: true })
      const shot = async (name: string) => {
        await page.waitForTimeout(700)
        await page.screenshot({ path: join(directory, `offer-${name}-phone-${scheme}.png`) })
      }
      await page.goto('/offer/no-such-offer')
      await page.getByTestId('offer-ended').waitFor()
      await shot('ended')
      await page.goto('/offer/e2e-offer/address')
      await page.getByTestId('offer-street').fill('12 Acacia Road')
      await page.getByTestId('offer-suburb').fill('Rosebank')
      await shot('address')
      await page.getByTestId('offer-address-next').click()
      await page.getByTestId('offer-question').waitFor()
      await shot('question')
      await page.evaluate((shapes) => {
        const state = JSON.parse(sessionStorage.getItem('evergro-offer-flow')!)
        sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ ...state, answers: { goal: 'green', dog: 'yes' }, shapes, pin: { lat: -26.205, lng: 28.005 } }))
      }, [{ type: 'grass', path: rectangle(-26.205, 28.005, 28, 25) }])
      await page.goto('/offer/e2e-offer/plan')
      await page.getByTestId('offer-plan').waitFor()
      await shot('plan')
      await page.goto('/offer/e2e-offer/details')
      await shot('details')
    })
  })
}
