import { execFileSync } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { login } from './helpers'

// The grey winter rest band on the Schedule and the "visits delivered" line on Home (spec 061 Decision 26).
// Needs E2E_PLAN_PASSWORD. With E2E_SCREENSHOT_DIR set it also saves screenshots (then run scripts/to_webp.py).
const account = { email: 'plan-demo@example.com', password: process.env.E2E_PLAN_PASSWORD ?? '' }
const directory = process.env.E2E_SCREENSHOT_DIR ?? ''
test.skip(!account.password, 'E2E_PLAN_PASSWORD is not set')
test.setTimeout(120_000)
test.describe.configure({ mode: 'serial' })

const run = (method: string) =>
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', `portal.tests.e2e_plan_seed.${method}`], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
test.beforeAll(() => run('seed_winter_rest'))
test.afterAll(() => run('clear_winter_rest'))

const inThreeDays = () => {
  const day = new Date(Date.now() + 3 * 86_400_000)
  return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`
}

for (const [width, height, name] of [[414, 896, 'phone'], [1280, 900, 'laptop']] as const) {
  test(`the winter rest band and the visits delivered line at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height })
    await login(page, account)
    await page.goto('/portal')
    await expect(page.getByTestId('visits-delivered')).toContainText('1 visit delivered this year')
    if (directory) {
      mkdirSync(directory, { recursive: true })
      await page.screenshot({ path: join(directory, `home-visits-delivered-${name}-light.png`), fullPage: true })
    }

    const start = inThreeDays()
    await page.goto(`/portal/schedule?view=calendar&month=${start.slice(0, 7)}`)
    await expect(page.getByTestId('winter-rest-note')).toContainText('Winter rest')
    await expect(page.locator(`[data-day="${start}"]`)).toHaveClass(/bg-stone-200/)
    await expect(page.getByTestId('calendar-legend')).toContainText('Winter rest')
    if (directory) await page.screenshot({ path: join(directory, `schedule-winter-rest-${name}-light.png`), fullPage: true })
  })
}
