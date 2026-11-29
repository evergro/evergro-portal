import { expect, test } from '@playwright/test'
import { login, type Account } from './helpers'

// Needs the demo login: bench --site evergro.local execute portal.tests.e2e_seed.seed_profile
// It has a login of its own because these tests change its phone and password.
const person: Account = {
  email: process.env.E2E_PROFILE_EMAIL ?? '',
  password: process.env.E2E_PROFILE_PASSWORD ?? '',
  name: process.env.E2E_PROFILE_NAME ?? '',
}
test.skip(!person.email || !person.password, 'E2E_PROFILE_* is not set')
// The tests share one login and change it, so they run in order
test.describe.configure({ mode: 'serial' })

test('Account shows the real name and customer since', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(person.name!)
  await expect(page.getByText(/Evergro customer since [A-Z][a-z]+ \d{4}/)).toBeVisible()
})

test('Profile shows the real details, and name and email cannot be edited', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account/profile')
  await expect(page.getByLabel('Full name')).toHaveValue(person.name!)
  await expect(page.getByLabel('Full name')).not.toBeEditable()
  await expect(page.getByLabel('Email')).toHaveValue(person.email)
  await expect(page.getByLabel('Email')).not.toBeEditable()
  await expect(page.getByLabel('Phone')).toHaveValue('0825550177')
  await expect(page.getByLabel('Birthday')).toHaveValue('1990-05-04')
})
