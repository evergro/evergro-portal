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
      await page.getByTestId('offer-cta').waitFor()
      await shot('standard')
      await page.goto('/offer/e2e-offer/address')
      await page.getByTestId('offer-street').fill('12 Acacia Road')
      await page.getByTestId('offer-suburb').fill('Rosebank')
      await page.getByTestId('offer-city').fill('Johannesburg')
      await page.getByTestId('offer-postal-code').fill('2196')
      await shot('address')
      await page.getByTestId('offer-address-next').click()
      await page.getByTestId('offer-question').waitFor()
      await shot('question')
      await page.evaluate((shapes) => {
        const state = JSON.parse(sessionStorage.getItem('evergro-offer-flow')!)
        sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ ...state, answers: { goal: 'green', dog: 'yes' }, shapes, pin: { lat: -26.205, lng: 28.005 } }))
      }, [{ type: 'grass', path: rectangle(-26.205, 28.005, 28, 25) }])
      // The details come before the price for everyone (spec 048)
      await page.goto('/offer/e2e-offer/details')
      await page.getByTestId('offer-name').fill('Thandi Mokoena')
      await page.getByTestId('offer-phone').fill('082 555 0290')
      await page.getByTestId('offer-email').fill('thandi@example.com')
      await page.getByTestId('offer-consent').check()
      await shot('details')
      await page.getByTestId('offer-send').click()
      await page.getByTestId('offer-working-out').waitFor()
      await shot('working-out')
      await page.getByTestId('offer-plan').waitFor()
      await shot('plan')
      await page.getByTestId('offer-plan-next').click()
      // Start your plan (spec 048): the details as a summary, the password, the first visit day and how to pay
      await page.getByTestId('offer-first-visit').getByRole('radio').first().waitFor()
      await page.getByTestId('offer-password').fill('Green lawns 4 ever')
      await shot('start')
      // The success screen after the card page, from what a sign-up answers
      await page.evaluate(() => {
        const state = JSON.parse(sessionStorage.getItem('evergro-offer-flow')!)
        const signUp = { redirect: '/portal/account/payments/card?first=1', firstVisit: '2026-12-15', packageName: 'Premium', frequency: 'Weekly', perMonth: 2706, onceOff: [] }
        sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ ...state, signUp }))
      })
      await page.goto('/offer/e2e-offer/done?outcome=signed-up&card=saved')
      await page.getByTestId('offer-success').waitFor()
      await shot('success')
    })
  })
}

// The questions and the address on a desktop, where the question has a picture or the promises beside it
for (const scheme of ['light', 'dark'] as const) {
  test(`the questions on a desktop in ${scheme}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: scheme })
    await page.setViewportSize({ width: 1440, height: 900 })
    mkdirSync(directory, { recursive: true })
    await page.goto('/offer/standard/address')
    await page.getByTestId('offer-street').fill('12 Acacia Road')
    await page.getByTestId('offer-suburb').fill('Rosebank')
    await page.getByTestId('offer-city').fill('Johannesburg')
    await page.getByTestId('offer-postal-code').fill('2196')
    await page.waitForTimeout(500)
    await page.screenshot({ path: join(directory, `offer-address-desktop-${scheme}.png`) })
    await page.getByTestId('offer-address-next').click()
    await page.getByTestId('offer-question').waitFor()
    await page.getByTestId('offer-answer-goal-kids').click()
    await page.waitForTimeout(500)
    await page.screenshot({ path: join(directory, `offer-question-desktop-${scheme}.png`) })
  })
}
