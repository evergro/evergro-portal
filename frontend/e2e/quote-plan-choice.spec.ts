import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'

// A maintenance quote with every plan on it: the pills and the Weekly or Biweekly switch recalculate the total, and
// accepting starts the plan that was picked, not the one the quote was made for (spec 061 Phase 5)
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')

test.setTimeout(120_000)

test.afterAll(() => {
  bench('clear_property_price')
})

for (const width of [414, 1280]) {
  test(`switch the plan and the frequency at ${width} px, then accept`, async ({ page }) => {
    await page.setViewportSize({ width, height: 896 })
    const [, link] = bench('seed_plan_choice_quote').split('|')
    await page.goto(link)
    const total = page.getByTestId(width < 768 ? 'quote-total-mobile' : 'quote-total')
    await expect(page.getByTestId('quote-plan-picker')).toBeVisible()
    await expect(page.getByTestId('offer-recommended-badge')).toBeVisible()
    await expect(page.getByTestId('offer-package-PKG-STANDARD')).toHaveAttribute('aria-selected', 'true')
    const standardWeekly = await total.innerText()
    await page.getByTestId('offer-package-PKG-PREMIUM').click()
    await expect(total).not.toHaveText(standardWeekly)
    const premiumWeekly = await total.innerText()
    await page.getByTestId('offer-frequency-Fortnightly').click()
    await expect(total).not.toHaveText(premiumWeekly)
    // Back to where it began: the same price again
    await page.getByTestId('offer-frequency-Weekly').click()
    await page.getByTestId('offer-package-PKG-STANDARD').click()
    await expect(total).toHaveText(standardWeekly)
    await page.getByTestId('offer-package-PKG-PREMIUM').click()
    await page.getByTestId('offer-frequency-Fortnightly').click()
    await page.getByTestId(width < 768 ? 'quote-accept-open-mobile' : 'quote-accept-open').click()
    await page.getByTestId('quote-name').fill('Thandi Mokoena')
    await page.getByTestId('quote-accept-button').click()
    await expect(page.getByTestId('quote-accepted')).toBeVisible()
    await expect(page.getByTestId('quote-plan-picker')).toHaveCount(0)
    await page.reload()
    await expect(page.getByTestId('quote-accepted')).toBeVisible()
    await expect(page.getByTestId('quote-lines')).toContainText('Premium Yard Maintenance - Biweekly')
    await expect(page.getByTestId('quote-lines')).not.toContainText('Weekly')
  })
}
