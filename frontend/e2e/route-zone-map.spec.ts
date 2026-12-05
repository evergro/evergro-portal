import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { login, staff } from './helpers'

// The Route Zone map has a place search and shows the other active zones faint with their weekday (spec 030 Phase 2)
test.skip(!staff.email, 'E2E_STAFF_* is not set')

test.use({ viewport: { width: 1280, height: 1000 } })

test.beforeAll(() => {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_zone_map'], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' })
})

test('The zone map has a search that moves it, and the neighbouring zone shows faint with its weekday', async ({ page }) => {
  const pageErrors: string[] = []
  page.on('pageerror', (error) => pageErrors.push(error.message))
  await login(page, staff)
  await page.goto('/app/route-zone/E2E map zone A')
  const map = page.locator('[data-fieldname="boundary_map"]')
  await map.locator('.pm-map-box').scrollIntoViewIfNeeded({ timeout: 30_000 })
  await expect(map.locator('.pm-map').getByText('Report a map error')).toBeVisible({ timeout: 30_000 })
  const neighbour = map.locator('[data-measure-label]').filter({ hasText: 'E2E map zone B · Thursday' })
  await expect(neighbour).toHaveCount(1)
  await map.locator('.pm-map').scrollIntoViewIfNeeded()
  await expect(neighbour).toBeInViewport()
  // Its own zone is the shape being edited, not an outline
  await expect(map.locator('[data-measure-label]').filter({ hasText: 'E2E map zone A ·' })).toHaveCount(0)

  const search = map.getByRole('searchbox', { name: 'Search for a suburb or place' })
  await expect(search).toBeVisible()
  await search.fill('Heidelberg, Gauteng')
  await search.press('Enter')
  await expect(neighbour).not.toBeInViewport({ timeout: 15_000 })
  await expect(page.locator('.indicator-pill').filter({ hasText: 'Not Saved' })).toHaveCount(0)
  expect(pageErrors).toEqual([])
})
