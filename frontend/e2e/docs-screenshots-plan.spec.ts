import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from '@playwright/test'

// The plan page with its pills and frequency switch (spec 060). Runs only when E2E_SCREENSHOT_DIR is set.
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const site = process.env.E2E_SITE ?? 'evergro.local'
test.skip(!directory, 'E2E_SCREENSHOT_DIR is needed')
test.setTimeout(90_000)
test.beforeAll(() => {
  execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_seed.seed_offer_flow'], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' })
})

const metres = (north: number, east: number) => [north / 111320, east / 99960]
const rectangle = (lat: number, lng: number, north: number, east: number) => {
  const [dLat, dLng] = metres(north, east)
  return [{ lat, lng }, { lat: lat + dLat, lng }, { lat: lat + dLat, lng: lng + dLng }, { lat, lng: lng + dLng }]
}

for (const [name, width, height] of [['phone', 414, 896], ['laptop', 1280, 900]] as const) {
  for (const scheme of ['light', 'dark'] as const) {
  test(`the plan page at ${width} px in ${scheme}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: scheme })
    mkdirSync(directory, { recursive: true })
    await page.setViewportSize({ width, height })
    await page.goto('/offer/e2e-conversation/address')
    await page.waitForLoadState('networkidle')
    await page.evaluate((shapes) => sessionStorage.setItem('evergro-offer-flow', JSON.stringify({ campaign: 'e2e-conversation', street: '12 Acacia Road', suburb: 'Rosebank', city: 'Johannesburg', postalCode: '2196', answers: { look: 'sharp' }, shapes, pin: { lat: -26.205, lng: 28.005 }, details: { name: 'Thandi Mokoena', phone: '082 555 0290', email: 'thandi@example.com' }, consent: true })), [{ type: 'grass', path: rectangle(-26.205, 28.005, 28, 25) }, { type: 'paving', path: rectangle(-26.2052, 28.005, 10, 12) }, { type: 'beds', path: rectangle(-26.2054, 28.005, 8, 10) }])
    await page.goto('/offer/e2e-conversation/plan')
    await page.getByTestId('offer-plan').waitFor()
    const shot = async (label: string, fullPage = true) => {
      await page.waitForTimeout(900)
      await page.screenshot({ path: join(directory, `offer-plan-${label}-${name}-${scheme}.png`), fullPage })
    }
    await shot('recommended')
    await page.getByTestId('offer-package-PKG-STANDARD').click()
    await shot('standard')
    await page.getByTestId('offer-package-PKG-PREMIUM').click()
    await shot('premium')
    await page.getByTestId('offer-frequency-Fortnightly').click()
    await page.waitForTimeout(1500)
    await shot('biweekly')
  })
  }
}
