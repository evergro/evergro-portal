import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { devices, expect, test, type Page } from '@playwright/test'
import { customer, login, staff } from './helpers'

test.skip(!customer.email, 'E2E_CUSTOMER_* is not set')

const ADDRESS = '24 Jacaranda Lane - E2E Schedule Customer'
const measurePath = `/portal/account/properties/${encodeURIComponent(ADDRESS)}/measure`

// What staff or an earlier save leave on the Address, set on the site directly
function seed(method: 'seed_lawn' | 'clear_lawn') {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', `portal.tests.e2e_seed.${method}`], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
}

// Each test ends with the demo lawn back, even when it fails, so no test depends on the order they run in
test.afterEach(() => seed('seed_lawn'))

async function openFirstProperty(page: Page) {
  await login(page, customer)
  await page.goto('/portal/account/properties')
  await page.getByTestId('property-card').first().click()
}

async function openMeasuring(page: Page) {
  await login(page, customer)
  await page.goto(measurePath)
  await page.getByText('Report a map error').waitFor({ timeout: 30_000 })
  const box = (await page.getByTestId('measure-map').boundingBox())!
  // A pause between taps, or Google reads two quick taps as a double tap and zooms
  return async (x: number, y: number) => {
    await page.mouse.click(box.x + box.width * x, box.y + box.height * y)
    await page.waitForTimeout(600)
  }
}

// Lawns are priced per m² (the default), so no size band shows
test('A measured property shows its grass and paving, and no size band', async ({ page }) => {
  seed('seed_lawn')
  await openFirstProperty(page)
  await expect(page.getByTestId('lawn-area')).toHaveText('120 m²')
  await expect(page.getByTestId('paving-area')).toHaveText('Not measured yet')
  await expect(page.getByTestId('lawn-band')).toHaveCount(0)
  await expect(page.getByTestId('lawn-edit')).toHaveText(/Change/)
})

test('A property with no lawn says so and offers to measure it full screen', async ({ page }) => {
  seed('clear_lawn')
  await openFirstProperty(page)
  await expect(page.getByTestId('lawn-area')).toHaveText('Not measured yet')
  await page.getByTestId('lawn-edit').click()
  await expect(page).toHaveURL(/\/measure$/)
  await expect(page.getByTestId('measure-screen')).toBeVisible()
  // The buttons come with the map, which can be slow to load
  await page.getByText('Report a map error').waitFor({ timeout: 30_000 })
  await expect(page.getByTestId('measure-save')).toBeDisabled()
})

test('Points, undo and the keys: Backspace takes a point off, Esc drops the shape', async ({ page }) => {
  seed('clear_lawn')
  const tap = await openMeasuring(page)
  await tap(0.3, 0.3)
  await tap(0.5, 0.3)
  await expect(page.getByTestId('measure-hint')).toHaveText(/1 more to make a shape/)
  await page.getByTestId('measure-undo').click()
  await expect(page.getByTestId('measure-hint')).toHaveText(/2 more to make a shape/)
  await tap(0.5, 0.3)
  await page.keyboard.press('Backspace')
  await expect(page.getByTestId('measure-hint')).toHaveText(/2 more to make a shape/)
  await page.keyboard.press('Escape')
  await expect(page.getByTestId('measure-undo')).toBeDisabled()
  await expect(page.getByTestId('measure-total-grass')).toHaveText('0 m²')
})

// The owner's flow: grass and paving drawn, saved, verified by staff in Desk, then locked for the customer
test('Draw grass and paving, save, staff verify in Desk, and the portal locks it', async ({ page, browser }) => {
  test.setTimeout(150_000)
  test.skip(!staff.email, 'E2E_STAFF_* is not set')
  const pageErrors: string[] = []
  page.on('pageerror', (error) => pageErrors.push(error.message))
  seed('clear_lawn')
  const tap = await openMeasuring(page)

  // Grass: four points, closed by tapping the first one again
  for (const [x, y] of [[0.2, 0.2], [0.45, 0.2], [0.45, 0.45], [0.2, 0.45], [0.2, 0.2]]) await tap(x, y)
  await expect(page.getByTestId('measure-total-grass')).not.toHaveText('0 m²')
  // Paving: three points, closed with Finish
  await page.getByTestId('measure-type-paving').click()
  for (const [x, y] of [[0.6, 0.2], [0.8, 0.2], [0.7, 0.4]]) await tap(x, y)
  await page.getByTestId('measure-finish').click()
  await expect(page.getByTestId('measure-total-paving')).not.toHaveText('0 m²')
  // The sizes are listed under the map, not drawn on the shapes (spec 045)
  await expect(page.locator('[data-measure-label]:visible')).toHaveCount(0)
  await expect(page.getByTestId('measure-shapes').getByRole('button')).toHaveCount(2)
  await page.getByTestId('measure-shape-1').click()
  await expect(page.getByTestId('measure-shape-1')).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByTestId('measure-delete')).toBeEnabled()
  await page.getByTestId('measure-shape-1').click()
  await expect(page.locator('[data-testid="measure-map"] div[style*="crosshair"]').first()).toBeAttached()
  const grass = await page.getByTestId('measure-total-grass').textContent()
  const paving = await page.getByTestId('measure-total-paving').textContent()
  expect(pageErrors).toEqual([])

  await page.getByTestId('measure-save').click()
  await expect(page).toHaveURL(/properties\/[^/]+$/)
  await expect(page.getByText('Lawn saved')).toBeVisible()
  await expect(page.getByTestId('lawn-area')).toHaveText(grass!)
  await expect(page.getByTestId('paving-area')).toHaveText(paving!)

  // Staff tick Verified by staff on the Address form, where the same map shows both totals
  const desk = await (await browser.newContext()).newPage()
  await login(desk, staff)
  await desk.goto(`/app/address/${encodeURIComponent(ADDRESS)}`)
  await desk.locator('.pm-map-box').scrollIntoViewIfNeeded({ timeout: 30_000 })
  await expect(desk.locator('.pm-map').getByText('Report a map error')).toBeVisible({ timeout: 30_000 })
  await expect(desk.locator('[data-type="grass"] .pm-total')).toHaveText(grass!)
  await expect(desk.locator('[data-type="paving"] .pm-total')).toHaveText(paving!)
  await desk.locator('input[data-fieldname="custom_lawn_verified"]').check()
  await desk.keyboard.press('Control+s')
  await expect(desk.locator('.indicator-pill').filter({ hasText: 'Not Saved' })).toHaveCount(0)
  await desk.context().close()

  // The customer now sees it read only, and the server refuses a change
  await page.reload()
  await expect(page.getByTestId('lawn-verified')).toBeVisible()
  await expect(page.getByTestId('lawn-edit')).toHaveText(/View/)
  await page.goto(measurePath)
  await expect(page.getByTestId('measure-verified')).toContainText('Verified by Evergro. Contact us to change it.')
  await expect(page.getByTestId('measure-save')).toHaveCount(0)
  const refused = await page.evaluate(async () => {
    const response = await fetch('/api/method/portal.api.portal.set_property_location', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Frappe-CSRF-Token': (window as any).csrf_token },
      body: JSON.stringify({ property_id: '24 Jacaranda Lane - E2E Schedule Customer', latitude: -26.1, longitude: 28.05, shapes: [{ type: 'grass', path: [{ lat: -26.1, lng: 28.05 }, { lat: -26.1001, lng: 28.05 }, { lat: -26.1001, lng: 28.0501 }] }] }),
    })
    return { status: response.status, text: await response.text() }
  })
  expect(refused.status).toBe(403)
  expect(refused.text).toContain('Verified by Evergro')
})

// Staff measure on the Address form with the portal's drawing. In this file, not its own, so no two workers seed the same Address at once
test('The Address form has the measuring map, its totals, full screen and the staff check', async ({ page }) => {
  test.skip(!staff.email, 'E2E_STAFF_* is not set')
  seed('seed_lawn')
  const pageErrors: string[] = []
  page.on('pageerror', (error) => pageErrors.push(error.message))
  await login(page, staff)
  await page.goto(`/app/address/${encodeURIComponent(ADDRESS)}`)
  await page.locator('.pm-map-box').scrollIntoViewIfNeeded({ timeout: 30_000 })
  await expect(page.locator('.pm-map').getByText('Report a map error')).toBeVisible({ timeout: 30_000 })
  await expect(page.locator('[data-type="grass"] .pm-total')).toHaveText('120 m²')
  await expect(page.locator('[data-type="paving"] .pm-total')).toHaveText('0 m²')
  await page.getByRole('button', { name: 'Open full screen' }).click()
  await expect(page.locator('.pm-root.pm-fullscreen')).toBeVisible()
  await page.getByRole('button', { name: 'Close full screen' }).click()
  await expect(page.locator('[data-fieldname="custom_lawn_verified"]').first()).toBeVisible()
  // Opening the form changes nothing, so it is not marked unsaved
  await expect(page.locator('.indicator-pill').filter({ hasText: 'Not Saved' })).toHaveCount(0)
  expect(pageErrors).toEqual([])
})

// The owner's bug: grass closed, Paving chosen, then a click that lands on the grass turned the drawing back to grass
test('After grass, Paving stays chosen even when a click lands on the grass', async ({ page }) => {
  seed('clear_lawn')
  const tap = await openMeasuring(page)
  for (const [x, y] of [[0.2, 0.2], [0.6, 0.2], [0.6, 0.6], [0.2, 0.6]]) await tap(x, y)
  await page.getByTestId('measure-finish').click()
  await page.getByTestId('measure-type-paving').click()
  // Inside the grass, away from its size label in the middle (a tap on the label selects the shape)
  await tap(0.27, 0.27)
  await expect(page.getByTestId('measure-type-paving')).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByTestId('measure-hint')).toHaveText(/2 more to make a shape/)
  await tap(0.34, 0.27)
  await tap(0.3, 0.33)
  await page.getByTestId('measure-finish').click()
  await expect(page.getByTestId('measure-total-paving')).not.toHaveText('0 m²')
})

// A mouse has no crosshair: a click adds a corner, and Move pin means the next click is the new pin position
test('With a mouse a click adds a point and Move pin waits for a click', async ({ page }) => {
  seed('clear_lawn')
  const tap = await openMeasuring(page)
  await expect(page.getByTestId('measure-crosshair')).toHaveCount(0)
  await expect(page.getByTestId('measure-add-point')).toHaveCount(0)
  await tap(0.3, 0.3)
  await expect(page.getByTestId('measure-hint')).toHaveText(/2 more to make a shape/)
  await page.getByTestId('measure-move-pin').click()
  await expect(page.getByTestId('measure-hint')).toHaveText(/Click the map where the pin should go/)
  await tap(0.7, 0.7)
  await expect(page.getByTestId('measure-move-pin')).toHaveText(/Move pin/)
  await expect(page.getByTestId('measure-hint')).toHaveText(/2 more to make a shape/)
})

test.describe('On a phone', () => {
  const { defaultBrowserType: _browser, ...pixel } = devices['Pixel 7']
  test.use(pixel)

  // QuoteIQ style: the map moves under a fixed crosshair and Add point adds its spot; a tap on the map adds nothing
  test('Add point draws at the crosshair, and the pin moves only between Move pin and Done', async ({ page }) => {
    test.setTimeout(90_000)
    seed('clear_lawn')
    await login(page, customer)
    await page.goto(measurePath)
    await page.getByTestId('measure-crosshair').waitFor({ timeout: 30_000 })
    await page.waitForTimeout(2000)
    const box = (await page.getByTestId('measure-map').boundingBox())!
    const centre = { x: box.x + box.width / 2, y: box.y + box.height / 2 }
    await page.touchscreen.tap(centre.x - 60, centre.y - 60)
    await page.waitForTimeout(600)
    await expect(page.getByTestId('measure-undo')).toBeDisabled()

    // Three corners: add, move the map with the zoom out and back, add again
    const add = page.getByTestId('measure-add-point')
    await add.click()
    await expect(page.getByTestId('measure-hint')).toHaveText(/2 more to make a shape/)
    for (const offset of [[80, 0], [0, 80]]) {
      await page.mouse.move(centre.x, centre.y)
      await page.mouse.down()
      await page.mouse.move(centre.x - offset[0], centre.y - offset[1], { steps: 8 })
      await page.mouse.up()
      await page.waitForTimeout(600)
      await add.click()
    }
    await page.getByTestId('measure-finish').click()
    await expect(page.getByTestId('measure-total-grass')).not.toHaveText('0 m²')

    // The pin: Move pin unlocks it, Save waits until Done
    await page.getByTestId('measure-move-pin').click()
    await expect(page.getByTestId('measure-move-pin')).toHaveText(/Done/)
    await expect(page.getByTestId('measure-save')).toBeDisabled()
    await expect(add).toBeDisabled()
    await page.getByTestId('measure-move-pin').click()
    await expect(page.getByTestId('measure-move-pin')).toHaveText(/Move pin/)
    await expect(page.getByTestId('measure-save')).toBeEnabled()
    // No Google controls: Street View, map type, zoom and full screen are all off
    await expect(page.locator('.gm-svpc:visible, .gm-style-mtc:visible, .gm-fullscreen-control:visible, .gm-bundled-control button:visible')).toHaveCount(0)
  })
})
