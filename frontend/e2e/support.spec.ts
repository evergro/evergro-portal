import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

// What staff do in Desk on the default Company, done on the site directly
function setNumbers(phone: string, whatsapp: string) {
  execFileSync(
    'bench',
    ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.set_support_numbers', '--kwargs', JSON.stringify({ phone, whatsapp })],
    { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' },
  )
}

test('The Support tab calls and messages the numbers on the company', async ({ page }) => {
  setNumbers('082 925 4447', '27829254447')
  await login(page, customer)
  await page.goto('/portal/support')
  await expect(page.getByTestId('support-call')).toHaveAttribute('href', 'tel:0829254447')
  await expect(page.getByTestId('support-whatsapp')).toHaveAttribute('href', 'https://wa.me/27829254447')
  await expect(page.getByTestId('support-whatsapp')).toHaveText('WhatsApp us')
  await expect(page.getByRole('main')).not.toContainText('082 925 4447')
})

test('The Support tab hides the WhatsApp button when the company has no number', async ({ page }) => {
  setNumbers('082 925 4447', '')
  await login(page, customer)
  await page.goto('/portal/support')
  await expect(page.getByTestId('support-call')).toBeVisible()
  await expect(page.getByTestId('support-whatsapp')).toHaveCount(0)
  setNumbers('082 925 4447', '27829254447')
})

test('The promo page shows the company numbers to a guest', async ({ page }) => {
  setNumbers('082 925 4447', '27829254447')
  await page.goto('/offer/e2e-offer')
  await page.getByTestId('promo-support').click()
  await expect(page.getByTestId('support-call')).toHaveAttribute('href', 'tel:0829254447')
  await expect(page.getByTestId('support-whatsapp')).toHaveAttribute('href', 'https://wa.me/27829254447')
})
