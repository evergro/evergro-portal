import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

// What staff or an earlier save leave on the Address, set on the site directly
function seed(method: 'seed_lawn' | 'clear_lawn') {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', `portal.tests.e2e_seed.${method}`], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
}

// Each test ends with the demo lawn back, even when it fails, so no test depends on the order they run in
test.afterEach(() => seed('seed_lawn'))

async function openFirstProperty(page: import('@playwright/test').Page) {
  await login(page, customer)
  await page.goto('/portal/account/properties')
  await page.getByTestId('property-card').first().click()
}

test('A measured property shows its lawn area and size band', async ({ page }) => {
  seed('seed_lawn')
  await openFirstProperty(page)
  await expect(page.getByTestId('lawn-area')).toHaveText('120 m²')
  await expect(page.getByTestId('lawn-band')).toHaveText('100 to 150 m²')
  await expect(page.getByTestId('lawn-edit')).toHaveText(/Change/)
})

test('A property with no lawn says so and offers to measure it', async ({ page }) => {
  seed('clear_lawn')
  await openFirstProperty(page)
  await expect(page.getByTestId('lawn-area')).toHaveText('Not measured yet')
  await expect(page.getByTestId('lawn-band')).toHaveText('We will quote you by hand')
})

test('Measure opens the map with the corner count and a Save button that waits for three corners', async ({ page }) => {
  seed('clear_lawn')
  await openFirstProperty(page)
  await page.getByTestId('lawn-edit').click()
  await expect(page.getByTestId('lawn-canvas')).toBeVisible()
  await expect(page.getByTestId('lawn-live-area')).toHaveText('0 of 3 corners')
  await expect(page.getByTestId('lawn-save')).toBeDisabled()
})
