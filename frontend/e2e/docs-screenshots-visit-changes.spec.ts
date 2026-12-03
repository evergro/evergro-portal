import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { customer, login, staff } from './helpers'

// Skip and reschedule screenshots (spec 042) for docs/guides and the walk-through. Runs only with E2E_SCREENSHOT_DIR,
// with the demo customer from portal.tests.e2e_visit_changes_seed (never a real customer: the images are published).
// Then: ~/frappe-bench/env/bin/python scripts/to_webp.py $E2E_SCREENSHOT_DIR docs/images/guides
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const site = process.env.E2E_SITE ?? 'evergro.local'
const changes = { email: 'e2e-changes@example.com', password: customer.password }
test.skip(!directory || !customer.password || !staff.email, 'E2E_SCREENSHOT_DIR, E2E_CUSTOMER_PASSWORD and E2E_STAFF_* are needed')
test.use({ colorScheme: 'light', deviceScaleFactor: 2 })
test.setTimeout(180_000)

const phone = { width: 414, height: 896 }
const laptop = { width: 1280, height: 900 }
const wide = { width: 1440, height: 900 }

async function shot(page: Page, name: string) {
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, `${name}-light.png`) })
}

async function showVisit(page: Page, id: string, size: typeof phone) {
  await page.setViewportSize(size)
  await page.goto(`/portal/schedule/${id}`)
  await page.getByTestId('visit-detail').waitFor()
  await page.getByText('Maybe later').click({ timeout: 1000 }).catch(() => {})
}

test('skip and reschedule screens', async ({ browser }) => {
  const output = execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_visit_changes_seed.seed_visit_changes'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'ignore'],
  })
  const visits: { skip: string; move: string } = JSON.parse(output.trim().split('\n').pop()!)
  const page = await (await browser.newContext()).newPage()
  await login(page, changes)

  await showVisit(page, visits.move, laptop)
  await shot(page, 'visit-change-laptop')
  await showVisit(page, visits.move, wide)
  await shot(page, 'visit-change-wide')
  await showVisit(page, visits.skip, phone)
  await page.getByTestId('visit-change').scrollIntoViewIfNeeded()
  await shot(page, 'visit-change-phone')
  await page.getByTestId('visit-skip').click()
  await shot(page, 'visit-skip-phone')
  await page.getByRole('button', { name: 'Skip visit' }).click()
  await expect(page.getByTestId('visit-reason')).toBeVisible()
  await shot(page, 'visit-skipped-phone')

  await showVisit(page, visits.move, laptop)
  await page.getByTestId('visit-move').click()
  await page.getByTestId('visit-move-dialog').locator('label').nth(2).click()
  await page.getByTestId('visit-move-dialog').locator('textarea').fill('We have a party on the lawn that day.')
  await shot(page, 'visit-move-dialog-laptop')
  await page.setViewportSize(phone)
  await shot(page, 'visit-move-dialog-phone')
  await page.getByTestId('visit-move-send').click()
  await expect(page.getByTestId('visit-request-waiting')).toBeVisible()
  await showVisit(page, visits.move, laptop)
  await shot(page, 'visit-waiting-laptop')
  await showVisit(page, visits.move, phone)
  await shot(page, 'visit-waiting-phone')

  const desk = await (await browser.newContext()).newPage()
  await desk.setViewportSize(laptop)
  await login(desk, staff)
  await desk.goto('/app/service-visit?customer=E2E%20Changes%20Customer')
  await desk.locator('.list-row').first().waitFor()
  await shot(desk, 'reschedule-request-list-desk')
  await desk.goto(`/app/service-visit/${visits.move}`)
  await desk.getByRole('button', { name: 'Accept reschedule' }).waitFor()
  await shot(desk, 'reschedule-request-desk')
  await desk.getByRole('button', { name: 'Decline reschedule' }).click()
  await desk.locator('.modal.show textarea').fill('Our crew is fully booked that week. Pick another day and we will fit you in.')
  await shot(desk, 'reschedule-decline-desk')
  await desk.locator('.modal.show').getByRole('button', { name: 'Decline' }).click()
  await expect(desk.getByText('Request declined.')).toBeVisible()

  await showVisit(page, visits.move, phone)
  await expect(page.getByTestId('visit-request-declined')).toBeVisible()
  await shot(page, 'visit-declined-phone')
  await showVisit(page, visits.move, laptop)
  await shot(page, 'visit-declined-laptop')
})
