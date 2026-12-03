import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { customer, login, staff } from './helpers'

// Skip a visit, and ask to move one that staff then accept in Desk (spec 042). The seed makes two upcoming visits
// for e2e-changes@example.com, whose password is E2E_CUSTOMER_PASSWORD.
const site = process.env.E2E_SITE ?? 'evergro.local'
const changes = { email: 'e2e-changes@example.com', password: customer.password }
const laptop = { width: 1280, height: 900 }
let visits: { skip: string; move: string }

test.skip(!customer.password || !staff.email, 'E2E_CUSTOMER_PASSWORD and E2E_STAFF_* are needed')
test.describe.configure({ mode: 'serial' })
test.setTimeout(120_000)
test.beforeAll(() => {
  const output = execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_visit_changes_seed.seed_visit_changes'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'ignore'],
  })
  visits = JSON.parse(output.trim().split('\n').pop()!)
})

async function openVisit(page: Page, id: string) {
  await page.setViewportSize(laptop)
  await login(page, changes)
  await page.goto(`/portal/schedule/${id}`)
  await expect(page.getByTestId('visit-detail')).toBeVisible()
}

test('a customer skips a visit and sees it skipped', async ({ page }) => {
  await openVisit(page, visits.skip)
  await page.getByTestId('visit-skip').click()
  await expect(page.getByRole('dialog', { name: 'Skip this visit?' })).toContainText('Your price stays the same')
  await page.getByRole('button', { name: 'Skip visit' }).click()
  const detail = page.getByTestId('visit-detail')
  await expect(detail.getByTestId('visit-reason')).toContainText('You skipped this visit')
  await expect(detail.getByTestId('visit-change')).toBeHidden()
  await expect(page.locator(`article[data-visit-id="${visits.skip}"]`)).toContainText('Skipped')
  await page.reload()
  await expect(page.getByTestId('visit-detail')).toContainText('Skipped')
})

test('a customer asks to move a visit, staff accept it in Desk, and the customer sees the new date', async ({ browser }) => {
  const customerPage = await (await browser.newContext()).newPage()
  await openVisit(customerPage, visits.move)
  await customerPage.getByTestId('visit-move').click()
  const dialog = customerPage.getByTestId('visit-move-dialog')
  const firstDate = dialog.locator('label').first()
  const label = (await firstDate.innerText()).trim()
  await firstDate.click()
  await dialog.locator('textarea').fill('We have a party on the lawn.')
  await customerPage.getByTestId('visit-move-send').click()
  await expect(customerPage.getByTestId('visit-request-waiting')).toContainText(`Waiting for us to confirm`)
  await expect(customerPage.getByTestId('visit-request-waiting')).toContainText(label)
  await expect(customerPage.locator(`article[data-visit-id="${visits.move}"]`).getByTestId('visit-move-asked')).toBeVisible()

  const staffPage = await (await browser.newContext()).newPage()
  await staffPage.setViewportSize(laptop)
  await login(staffPage, staff)
  await staffPage.goto(`/app/service-visit/${visits.move}`)
  await staffPage.getByRole('button', { name: 'Accept reschedule' }).click()
  await staffPage.locator('.modal.show').getByRole('button', { name: 'Yes' }).click()
  await expect(staffPage.locator('.indicator-pill').filter({ hasText: 'Rescheduled' }).first()).toBeVisible()

  await customerPage.reload()
  const reason = customerPage.getByTestId('visit-reason')
  await expect(reason).toContainText(`Moved to ${label} at your request.`)
  await reason.getByTestId('new-visit-link').click()
  await expect(customerPage.getByTestId('visit-detail')).toContainText(label)
  await expect(customerPage.getByTestId('visit-detail')).toContainText('Upcoming')
})
