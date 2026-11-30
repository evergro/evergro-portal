import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test, type Page } from '@playwright/test'
import { customer, login, otherCustomer, type Account } from './helpers'

// Home screenshots for docs/guides. Runs only when E2E_SCREENSHOT_DIR is set, with the demo customers from
// portal.tests.e2e_seed (never a real customer: the images are published).
// Then: uv run --no-project --with pillow python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !customer.email || !otherCustomer.email, 'E2E_SCREENSHOT_DIR, E2E_CUSTOMER_* and E2E_OTHER_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

const phone = { width: 390, height: 844 }
const laptop = { width: 1280, height: 900 }

async function openHome(page: Page, account: Account, size: typeof phone) {
  await page.setViewportSize(size)
  await login(page, account)
  await page.goto('/portal')
  await page.getByTestId('last-visit').waitFor()
  await page.getByText('Maybe later').click({ timeout: 3000 }).catch(() => {})
  await page.locator('[data-testid="last-visit"] figure[aria-busy="true"]').first().waitFor({ state: 'detached' }).catch(() => {})
}

async function shot(page: Page, name: string) {
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, `${name}-light.png`) })
}

test('home with visits on a laptop', async ({ page }) => {
  await openHome(page, customer, laptop)
  await shot(page, 'home-visits-laptop', true)
})

test('home with visits on a phone', async ({ page }) => {
  await openHome(page, customer, phone)
  // Two screens, not one full page: the tab bar is fixed, so a full-page shot puts it in the middle
  await shot(page, 'home-visits-phone')
  await page.getByTestId('last-visit').scrollIntoViewIfNeeded()
  await shot(page, 'home-last-visit-phone')
})

test('home with nothing booked on a phone', async ({ page }) => {
  await openHome(page, otherCustomer, phone)
  await shot(page, 'home-nothing-booked-phone')
})

test('home with the getting started checklist on a phone', async ({ page }) => {
  const seed = (name: string) =>
    execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', `portal.tests.e2e_seed.${name}`, '--kwargs', JSON.stringify({ customer: customer.customerName })], {
      cwd: join(import.meta.dirname, '..', '..', '..', '..'),
      stdio: 'ignore',
    })
  seed('make_new_member')
  await page.setViewportSize(phone)
  await login(page, customer)
  await page.goto('/portal')
  await page.getByTestId('checklist').waitFor()
  await shot(page, 'home-checklist-phone')
  seed('make_old_member')
})
