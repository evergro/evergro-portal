import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { customer, login } from './helpers'

// Your price and Start this plan on the demo customer's second property (spec 028, Phase 3)
test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')
test.describe.configure({ mode: 'serial' })

function seed(method: string, kwargs = '') {
  const site = process.env.E2E_SITE ?? 'evergro.local'
  const command = ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`, ...(kwargs ? ['--kwargs', kwargs] : [])]
  return execFileSync('bench', command, { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')
}

let propertyPath = ''

test.beforeEach(() => {
  propertyPath = `/portal/account/properties/${encodeURIComponent(seed('seed_property_price'))}`
})
// The property is left with no drawing and no plan, as the properties tests expect it
test.afterAll(() => {
  seed('clear_property_price')
  seed('set_plan_card', "{'consent': 1}")
})

async function openPrice(page: Page) {
  await login(page, customer)
  await page.goto(propertyPath)
  await expect(page.getByTestId('property-price')).toBeVisible({ timeout: 30_000 })
}

test('A verified property shows three packages, the recommended one first, and every two weeks re-prices', async ({ page }) => {
  await openPrice(page)
  const packages = page.getByTestId('price-package')
  await expect(packages).toHaveCount(3)
  await expect(packages.first()).toContainText('Recommended')
  await expect(packages.first()).toContainText('Standard')
  await expect(packages.first().getByTestId('price-package-amount')).toHaveText('R2 205,40 /month')
  await expect(packages.first().getByTestId('price-package-features')).toContainText('Everything in Essential, plus:')
  await expect(packages.first()).not.toContainText('visits a month')
  await page.getByTestId('price-frequency-Fortnightly').click()
  // Standard sits 65% of the way from Essential to Premium (spec 060), here with half the visits and the uplift of 30%
  await expect(packages.first().getByTestId('price-package-amount')).toHaveText('R1 556,36 /month')
})

test('Without a card with consent the sheet sends the customer to the card page and back', async ({ page }) => {
  seed('set_plan_card', "{'consent': 0}")
  await openPrice(page)
  await page.getByTestId('price-start-PKG-STANDARD').click()
  await page.getByTestId('start-plan-card').click()
  await expect(page).toHaveURL(/\/portal\/account\/payments\/card\?return=/)
})

test('Start this plan books the package with an add-on and the price gives way to the plan', async ({ page }) => {
  seed('set_plan_card', "{'consent': 1}")
  await openPrice(page)
  await page.getByTestId('price-start-PKG-STANDARD').click()
  await page.getByTestId('start-addon-SRV-POOP-SCOOP-ADDON').click()
  await expect(page.getByTestId('start-plan-total')).toHaveText('R2 166')
  // The clean-up is once-off on the first visit, priced from this property, and not in the month (spec 045)
  await page.getByTestId('start-addon-SRV-CLEANUP').click()
  await expect(page.getByTestId('start-plan-total')).toHaveText('R2 166')
  await expect(page.getByTestId('start-plan-once-off')).toContainText('Once-off on your first visit')
  await page.getByTestId('start-plan-confirm').click()
  await expect(page.getByTestId('property-price')).toHaveCount(0)
  await expect(page.getByTestId('property-plan')).toHaveCount(2)
  await expect(page.getByTestId('property-plan').first()).toContainText('Standard package')
})
