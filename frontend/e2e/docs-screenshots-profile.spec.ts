import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test, type Page } from '@playwright/test'
import { login, type Account } from './helpers'

// Profile and password screenshots for docs/guides. Runs only when E2E_SCREENSHOT_DIR is set, with the demo login
// from portal.tests.e2e_seed.seed_profile (never a real customer: the images are published). Nothing is saved.
// Then: uv run --no-project --with pillow python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const person: Account = { email: process.env.E2E_PROFILE_EMAIL ?? '', password: process.env.E2E_PROFILE_PASSWORD ?? '' }
test.skip(!directory || !person.email, 'E2E_SCREENSHOT_DIR and E2E_PROFILE_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2, locale: 'en-ZA' })

const phone = { width: 390, height: 844 }
const laptop = { width: 1280, height: 900 }

async function open(page: Page, path: string, size: typeof phone) {
  await page.setViewportSize(size)
  await login(page, person)
  await page.goto(path)
  await page.getByRole('button', { name: /Save/ }).waitFor()
}

async function shot(page: Page, name: string) {
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, `${name}-light.png`) })
}

test('profile on a phone', async ({ page }) => {
  await open(page, '/portal/account/profile', phone)
  await shot(page, 'profile-phone')
})

test('profile on a laptop', async ({ page }) => {
  await open(page, '/portal/account/profile', laptop)
  await shot(page, 'profile-laptop')
})

test('profile with a wrong phone number on a phone', async ({ page }) => {
  await open(page, '/portal/account/profile', phone)
  await page.getByLabel('Phone').fill('011 555 0188')
  await page.getByRole('button', { name: 'Save changes' }).click()
  await page.locator('#phone-error').getByText('South African').waitFor()
  await shot(page, 'profile-phone-error')
})

test('change password on a phone', async ({ page }) => {
  await open(page, '/portal/account/password', phone)
  await shot(page, 'password-phone')
})

test('birthday calendar on a phone', async ({ page }) => {
  await open(page, '/portal/account/profile', phone)
  await page.locator('#birthday').click()
  await page.getByRole('grid', { name: 'Calendar dates' }).waitFor()
  await shot(page, 'profile-birthday-phone')
})
