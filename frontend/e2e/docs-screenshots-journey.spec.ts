import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { test, type Page } from '@playwright/test'
import { customer, login, staff } from './helpers'

// Screenshots for the customer journey (spec 061): the "what happens next" card on Home, the offer opened from the
// area-open link, and the staff preview in Desk. Runs only when E2E_SCREENSHOT_DIR is set, with the demo data from
// portal.tests.e2e_seed (never a real customer: the images are published).
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!directory || !customer.email || !staff.email, 'E2E_SCREENSHOT_DIR, E2E_CUSTOMER_* and E2E_STAFF_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })

const phone = { width: 414, height: 896 }
const laptop = { width: 1280, height: 900 }
const bench = join(import.meta.dirname, '..', '..', '..', '..')

async function shot(page: Page, name: string) {
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, `${name}-light.png`) })
}

for (const [label, size] of [['phone', phone], ['laptop', laptop]] as const) {
  test(`the what-happens-next card on a ${label}`, async ({ page }) => {
    await page.setViewportSize(size)
    await login(page, customer)
    await page.goto('/portal')
    await page.getByText('Maybe later').click({ timeout: 3000 }).catch(() => {})
    const card = page.getByTestId('journey-timeline')
    await card.waitFor()
    await card.scrollIntoViewIfNeeded()
    await shot(page, `home-timeline-${label}`)
  })
}

test('the offer opened from the area-open link, at the price', async ({ page }) => {
  const token = execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_resume_link'], { cwd: bench, encoding: 'utf8' }).trim().split('\n').at(-1)!.replace(/"/g, '')
  await page.setViewportSize(phone)
  await page.goto(`/offer/e2e-offer?resume=${token}`)
  await page.getByTestId('offer-plan').waitFor()
  await shot(page, 'offer-resume-plan-phone')
})

test('the staff preview of the area-open messages in Desk', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await login(page, staff)
  await page.goto('/app/route-zone/E2E%20offer%20zone')
  await page.getByRole('button', { name: 'Send area-open messages' }).click()
  await page.locator('.modal-dialog table').waitFor()
  await shot(page, 'area-open-preview-desk')
})
