import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { login, staff } from './helpers'

// A verified drawing shows read only on the Address form, with its totals and the search (spec 030 Phase 1)
test.skip(!staff.email, 'E2E_STAFF_* is not set')

const site = process.env.E2E_SITE ?? 'evergro.local'

function seedVerifiedAddress(): string {
  const output = execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_seed.seed_verified_address'], { cwd: join(import.meta.dirname, '..', '..', '..', '..') })
  return JSON.parse(output.toString().trim().split('\n').pop()!)
}

test('A verified Address shows its drawing read only, and a search moves the view without changing the form', async ({ page }) => {
  const address = seedVerifiedAddress()
  const pageErrors: string[] = []
  page.on('pageerror', (error) => pageErrors.push(error.message))
  await login(page, staff)
  await page.goto(`/app/address/${encodeURIComponent(address)}`)
  const map = page.locator('[data-fieldname="custom_lawn_map"]')
  await expect(map.locator('.pm-map').getByText('Report a map error')).toBeVisible({ timeout: 30_000 })
  await expect(map.getByText('Verified by staff. To change the drawing, untick')).toBeVisible()
  await expect(map.locator('[data-type="grass"] .pm-total')).toHaveText('120 m²')
  await expect(map.locator('[data-type="paving"] .pm-total')).toHaveText('30 m²')
  await map.locator('.pm-map').scrollIntoViewIfNeeded()
  await expect(map.locator('[data-measure-label]').filter({ hasText: '120 m²' })).toBeInViewport()
  for (const tool of ['Add point', 'Move pin', 'Undo', 'Finish', 'Delete shape']) await expect(map.getByRole('button', { name: tool })).toHaveCount(0)
  await expect(map.getByRole('button', { name: 'Zoom in' })).toBeVisible()

  const pin = () => page.evaluate(() => [(window as any).cur_frm.doc.custom_latitude, (window as any).cur_frm.doc.custom_longitude])
  const before = await pin()
  const search = map.getByRole('searchbox', { name: 'Search for an address' })
  await search.fill('Heidelberg, Gauteng')
  await search.press('Enter')
  // The labels follow the map: once the view leaves the park, the drawing's label is off screen
  await expect(map.locator('[data-measure-label]').filter({ hasText: '120 m²' })).not.toBeInViewport({ timeout: 15_000 })
  expect(await pin()).toEqual(before)
  await map.getByRole('button', { name: 'Zoom out' }).click()
  await expect(page.locator('.indicator-pill').filter({ hasText: 'Not Saved' })).toHaveCount(0)
  expect(pageErrors).toEqual([])
})
