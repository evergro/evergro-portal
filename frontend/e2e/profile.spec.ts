import { expect, test, type Page } from '@playwright/test'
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

async function savePhone(page: Page, phone: string) {
  await page.getByLabel('Phone').fill(phone)
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.getByText('Profile saved')).toBeVisible()
}

test('a new phone number is saved and shows after a refresh', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account/profile')
  await savePhone(page, '+27 82 555 0178')
  await page.reload()
  // The server keeps one form of the number
  await expect(page.getByLabel('Phone')).toHaveValue('0825550178')
  await savePhone(page, '0825550177')
})

test('a wrong number is explained next to the field and not saved', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account/profile')
  await page.getByLabel('Phone').fill('011 555 0188')
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.locator('#phone-error')).toHaveText('Enter a South African mobile number, like 082 123 4567.')
  await expect(page.getByLabel('Phone')).toHaveAttribute('aria-invalid', 'true')
  await page.reload()
  await expect(page.getByLabel('Phone')).toHaveValue('0825550177')
})

test('leaving with unsaved changes asks first', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account/profile')
  await page.getByLabel('Phone').fill('0825550199')
  await page.getByRole('link', { name: 'contact us' }).click()
  const dialog = page.getByRole('dialog', { name: 'Leave without saving?' })
  await expect(dialog).toBeVisible()
  await dialog.getByRole('button', { name: 'Keep editing' }).click()
  await expect(page).toHaveURL(/\/portal\/account\/profile$/)
  await expect(page.getByLabel('Phone')).toHaveValue('0825550199')
  await page.getByRole('link', { name: 'contact us' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Leave' }).click()
  await expect(page).toHaveURL(/\/portal\/support$/)
})
