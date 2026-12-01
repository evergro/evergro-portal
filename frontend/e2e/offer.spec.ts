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
  await expect(page.getByTestId('offer-cta')).toHaveAttribute('href', /^(https:\/\/wa\.me\/|tel:)/)
})

test('an unknown offer says it has ended and offers a call', async ({ page }) => {
  await page.goto('/offer/no-such-offer')
  await expect(page.getByRole('heading', { name: 'This offer has ended' })).toBeVisible()
  await expect(page.getByTestId('offer-ended')).toBeVisible()
})
