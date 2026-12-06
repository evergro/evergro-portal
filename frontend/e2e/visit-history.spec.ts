import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { customer, login, staff } from './helpers'

// Visits are never deleted and a plan brings its tasks (spec 056). Uses the demo customer of
// portal.tests.e2e_visit_changes_seed. With E2E_SCREENSHOT_DIR it also saves screenshots for the docs.
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
const site = process.env.E2E_SITE ?? 'evergro.local'
const demo = { email: 'e2e-changes@example.com', password: customer.password }
test.skip(!customer.password || !staff.email, 'E2E_CUSTOMER_PASSWORD and E2E_STAFF_* are needed')
test.setTimeout(180_000)

async function shot(page: Page, name: string, scheme: string) {
  if (!directory) return
  mkdirSync(directory, { recursive: true })
  await page.mouse.move(0, 0)
  await page.waitForTimeout(800)
  await page.screenshot({ path: join(directory, `${name}-${scheme}.png`) })
}

for (const scheme of ['light', 'dark'] as const) {
  test(`skipped and moved visits keep their history (${scheme})`, async ({ browser }) => {
    test.skip(scheme === 'dark' && !directory, 'Dark only matters for screenshots')
    const output = execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_visit_changes_seed.seed_visit_history'], {
      cwd: join(import.meta.dirname, '..', '..', '..', '..'),
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    })
    const ids: { planned: string; skipped: string; moved: string; new: string } = JSON.parse(output.trim().split('\n').pop()!)
    const context = await browser.newContext({ colorScheme: scheme, deviceScaleFactor: 2, viewport: { width: 1280, height: 900 } })
    const page = await context.newPage()
    await login(page, demo)

    await page.goto('/portal/schedule')
    await expect(page.getByText('Skipped').first()).toBeVisible()
    await expect(page.getByText('Rescheduled').first()).toBeVisible()
    await shot(page, 'schedule-history-laptop', scheme)

    await page.goto(`/portal/schedule/${ids.moved}`)
    await expect(page.getByTestId('visit-reason')).toContainText('Moved to suit the crew.')
    await expect(page.getByText('See the new visit')).toBeVisible()
    await expect(page.getByTestId('visit-tasks')).toHaveCount(0)

    await page.goto(`/portal/schedule/${ids.skipped}`)
    await expect(page.getByTestId('visit-reason')).toBeVisible()
    await expect(page.getByTestId('visit-tasks')).toHaveCount(0)

    await page.goto(`/portal/schedule/${ids.new}`)
    await expect(page.getByTestId('visit-tasks')).toContainText('What we’ll do')
    await expect(page.getByTestId('visit-tasks')).toContainText('Mowing and edging')
    await expect(page.getByText('What we did')).toHaveCount(0)
    await shot(page, 'visit-planned-tasks-laptop', scheme)

    const desk = await (await browser.newContext({ colorScheme: scheme, deviceScaleFactor: 2, viewport: { width: 1280, height: 900 } })).newPage()
    await login(desk, staff)
    await desk.goto(`/app/service-visit/${ids.new}`)
    await desk.getByRole('button', { name: 'Reschedule' }).waitFor()
    await expect(desk.locator('[data-fieldname="scheduled_date"] .control-value, [data-fieldname="scheduled_date"] .like-disabled-input').first()).toBeVisible()
    await shot(desk, 'service-visit-desk', scheme)
    await desk.goto(`/app/service-visit/${ids.moved}`)
    await desk.locator('.indicator-pill', { hasText: 'Rescheduled' }).waitFor()
    await expect(desk.getByRole('button', { name: 'Reschedule' })).toHaveCount(0)
    await shot(desk, 'service-visit-rescheduled-desk', scheme)
  })
}
