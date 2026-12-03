import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'

// A guest opens a quote from the email link, ticks an extra, accepts it and is sent to the deposit (spec 035)
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')

test.use({ viewport: { width: 414, height: 896 } })
test.setTimeout(90_000)

test('a wrong key shows the one not-valid page', async ({ page }) => {
  const link = bench('seed_quote_link')
  await page.goto(link.replace(/key=.*/, 'key=wrong'))
  await expect(page.getByTestId('quote-invalid')).toContainText('This link is not valid')
  await expect(page.getByTestId('quote-lines')).toHaveCount(0)
})

test('ticking an extra adds it to the total, and accepting opens the deposit', async ({ page }) => {
  await page.goto(bench('seed_quote_link'))
  await expect(page.getByTestId('quote-total')).toHaveText(/^R1\s000,00$/)
  await page.getByText('Extra 200').click()
  await expect(page.getByTestId('quote-total')).toHaveText(/^R1\s200,00$/)
  await page.getByTestId('quote-accept-button').click()
  await expect(page.getByTestId('quote-error')).toContainText('full name')
  await page.getByTestId('quote-name').fill('Thandi Mokoena')
  await page.getByTestId('quote-accept-button').click()
  await expect(page.getByTestId('quote-accepted')).toContainText('R600')
  await expect(page.getByTestId('quote-pay-deposit')).toHaveAttribute('href', /^\/paystack-checkout\//)
  // Opened again, the link says it is accepted and still offers the deposit
  await page.reload()
  await expect(page.getByTestId('quote-accepted')).toContainText('This quote is accepted')
  await expect(page.getByTestId('quote-pay-deposit')).toBeVisible()
  await expect(page.getByTestId('quote-accept')).toHaveCount(0)
})
