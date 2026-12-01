import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test, type Page } from '@playwright/test'
import { customer, login, staff } from './helpers'

// Screenshots for the owner's review of 2026-12-01. Runs only when E2E_SCREENSHOT_DIR is set, with demo records
// from portal.tests.e2e_seed.seed_owner_review_screens (never a real customer: the images are published).
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !customer.email || !staff.email, 'E2E_SCREENSHOT_DIR, E2E_CUSTOMER_* and E2E_STAFF_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

const phone = { width: 390, height: 844 }
const laptop = { width: 1280, height: 900 }
const bench = join(import.meta.dirname, '..', '..', '..', '..')
const site = process.env.E2E_SITE ?? 'evergro.local'
let referrerCode = ''

function seed(method: string, args: string[] = []): string {
  return execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`, ...(args.length ? ['--args', JSON.stringify(args)] : [])], { cwd: bench }).toString().trim().split('\n').pop() ?? ''
}

test.beforeAll(() => {
  seed('seed_lawn')
  referrerCode = seed('seed_owner_review_screens')
})
test.afterAll(() => {
  seed('clear_owner_review_screens')
  seed('run_refer_friend_check', ['prepare'])
})

async function shot(page: Page, name: string, fullPage = false) {
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(1500)
  await page.screenshot({ path: join(directory, `${name}-light.png`), fullPage })
}

for (const [name, size] of [['phone', phone], ['laptop', laptop]] as const) {
  test(`the lawn map on a ${name}`, async ({ page }) => {
    await page.setViewportSize(size)
    await login(page, customer)
    await page.goto('/portal/account/properties/E2E%20Schedule%20Customer-Billing')
    await page.getByText('Maybe later').click({ timeout: 1000 }).catch(() => {})
    await page.getByTestId('lawn-edit').click()
    await page.getByTestId('lawn-canvas').waitFor()
    await page.getByTestId('lawn-canvas').scrollIntoViewIfNeeded()
    await page.getByText('Report a map error').waitFor({ timeout: 30_000 })
    await page.getByTestId('lawn-hint').scrollIntoViewIfNeeded()
    await shot(page, `property-lawn-map-${name}`)
  })

  test(`the referral page after the fix on a ${name}`, async ({ page }) => {
    await page.setViewportSize(size)
    await login(page, customer)
    await page.goto('/portal/account/refer')
    await page.getByTestId('refer-terms').waitFor()
    await shot(page, `refer-${name}`, name === 'phone')
  })

  test(`the friend's page on a ${name}`, async ({ page }) => {
    await page.setViewportSize(size)
    await page.goto(`/refer/${referrerCode}`)
    await page.getByRole('button', { name: 'Claim my free first cut' }).waitFor()
    await shot(page, `refer-friend-${name}`, true)
  })
}

test('the friend sees a thank-you', async ({ page }) => {
  await page.setViewportSize(phone)
  await page.goto(`/refer/${referrerCode}`)
  await page.getByLabel('Your name').fill('Thabo Friend')
  await page.getByLabel('Cell phone number').fill('082 555 0144')
  await page.getByLabel('Email').fill('e2e-referred-friend@example.com')
  await page.getByLabel('Street address').fill('12 Acacia Road')
  await page.getByLabel('Suburb').fill('Rosebank')
  await page.getByRole('button', { name: 'Claim my free first cut' }).click()
  await page.getByText("We'll be in touch soon.").waitFor()
  await shot(page, 'refer-friend-thanks-phone')
})

test('the share fallback on a laptop', async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(navigator, 'share', { value: undefined }))
  await page.setViewportSize(laptop)
  await login(page, customer)
  await page.goto('/portal/account/refer')
  await page.getByRole('button', { name: /Share your referral link/ }).click()
  await page.getByText('Referral link copied').waitFor()
  await shot(page, 'refer-share-fallback-laptop')
})

test('Desk pages', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 1000 })
  await login(page, staff)
  const desk = async (path: string, name: string, ready: string) => {
    await page.goto(path)
    await page.locator(ready).first().waitFor({ timeout: 30_000 })
    await shot(page, name)
  }
  await desk('/app/lawn-area-band', 'lawn-area-band-list-desk', '.list-row-container')
  await desk('/app/lawn-area-band/150%20to%20200%20m%C2%B2', 'lawn-area-band-desk', '.form-layout')
  await desk('/app/address/E2E%20Schedule%20Customer-Billing', 'address-lawn-fields-desk', '[data-fieldname="custom_lawn_area"]')
  await page.getByText('Report a map error').waitFor({ timeout: 30_000 })
  await page.locator('[data-fieldname="custom_lawn_area"]').first().scrollIntoViewIfNeeded()
  await shot(page, 'address-lawn-fields-desk')
  await page.locator('.portal-lawn-map').scrollIntoViewIfNeeded()
  await page.evaluate(() => window.scrollBy(0, 200))
  await shot(page, 'address-lawn-map-desk')
  await desk('/app/evergro-portal-settings', 'portal-settings-desk', '[data-fieldname="quote_follow_up_agent"]')
  await page.locator('[data-fieldname="quote_follow_up_agent"]').first().scrollIntoViewIfNeeded()
  await shot(page, 'portal-settings-desk')
  await desk('/app/notification?name=%5B%22like%22%2C%22Quote%20Follow-up%25%22%5D', 'quote-follow-up-notifications-desk', '.list-row-container')
  await desk('/app/todo?allocated_to=e2e-staff%40example.com', 'quote-follow-up-todo-desk', '.list-row-container')
})
