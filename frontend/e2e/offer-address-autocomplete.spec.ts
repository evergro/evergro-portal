import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'

// The offer's Street address suggests South African places and one tap fills the address (spec 047). Google is
// replaced by a small stand-in, so the test needs no key and costs nothing.
const site = process.env.E2E_SITE ?? 'evergro.local'

test.beforeAll(() => {
  execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_seed.seed_offer_flow'], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), stdio: 'ignore' })
})

// The loader takes an existing google.maps with geometry and places as loaded, so no script is fetched
async function fakeGoogle(page: Page) {
  await page.addInitScript(() => {
    const text = (value: string) => ({ toString: () => value })
    const place = {
      location: { toJSON: () => ({ lat: -26.3005, lng: 28.1203 }) },
      addressComponents: [
        { longText: '14', types: ['street_number'] },
        { longText: 'Watervalspruit Street', types: ['route'] },
        { longText: 'Sky City', types: ['sublocality_level_1', 'sublocality', 'political'] },
        { longText: 'Alberton', types: ['locality', 'political'] },
        { longText: '1449', types: ['postal_code'] },
      ],
      fetchFields: async () => undefined,
    }
    // Google's prediction keeps its state in private fields, so a Vue proxy round it throws, as the real one does
    class Prediction {
      #place = place
      text: { toString: () => string }
      mainText: { toString: () => string }
      constructor(line: string) {
        this.text = text(line)
        this.mainText = text(line.split(',')[0])
      }
      toPlace() {
        return this.#place
      }
    }
    const prediction = (line: string) => new Prediction(line)
    ;(window as any).google = {
      maps: {
        geometry: {},
        places: {
          AutocompleteSessionToken: class {},
          AutocompleteSuggestion: {
            fetchAutocompleteSuggestions: async ({ input, includedRegionCodes, locationBias }: { input: string; includedRegionCodes: string[]; locationBias?: unknown }) => ({
              // The request's bias, for the test to read (spec 048 Decision 13)
              ...((window as unknown as { lastBias: unknown }).lastBias = locationBias ?? null, {}),
              suggestions: includedRegionCodes.includes('za') && input.toLowerCase().startsWith('14 water')
                ? [prediction('14 Watervalspruit Street, Sky City, Alberton, South Africa'), prediction('14 Waterval Road, Germiston, South Africa')].map((placePrediction) => ({ placePrediction }))
                : [],
            }),
          },
        },
      },
    }
  })
}

test('typing a street suggests places and one tap fills the address', async ({ page }) => {
  await fakeGoogle(page)
  await page.goto('/offer/e2e-offer/address')
  const street = page.getByTestId('offer-street')
  await expect(street).toHaveAttribute('placeholder', '14 Watervalspruit Street')
  await expect(page.getByTestId('offer-postal-code')).toHaveAttribute('placeholder', '1449')
  await street.click()
  await street.pressSequentially('14 Water')
  await expect(page.getByTestId('offer-street-suggestion')).toHaveCount(2)
  // Gauteng first: the offer's street asks Google to rank places round Johannesburg and Alberton
  expect(await page.evaluate(() => (window as unknown as { lastBias: unknown }).lastBias)).toEqual({ center: { lat: -26.24, lng: 28.08 }, radius: 50000 })
  await page.getByTestId('offer-street-suggestion').first().click()

  await expect(page.getByTestId('offer-street-suggestions')).toBeHidden()
  await expect(street).toHaveValue('14 Watervalspruit Street')
  await expect(page.getByTestId('offer-suburb')).toHaveValue('Sky City')
  await expect(page.getByTestId('offer-city')).toHaveValue('Alberton')
  await expect(page.getByTestId('offer-postal-code')).toHaveValue('1449')
  // The place's location becomes the measure step's pin (Decision 6)
  const pin = () => page.evaluate(() => JSON.parse(sessionStorage.getItem('evergro-offer-flow')!).pin)
  expect(await pin()).toEqual({ lat: -26.3005, lng: 28.1203 })

  // Every field stays editable, and the postal code is still checked
  await page.getByTestId('offer-postal-code').fill('14')
  await page.getByTestId('offer-address-next').click()
  await expect(page.getByRole('alert')).toContainText('like 1449')
  await page.getByTestId('offer-postal-code').fill('1450')
  // Typing another street drops the picked pin, so the measure step finds the typed address
  await street.fill('15 Watervalspruit Street')
  await expect.poll(pin).toBeNull()
  await page.getByTestId('offer-address-next').click()
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/questions/)
})

test('the keyboard picks a suggestion', async ({ page }) => {
  await fakeGoogle(page)
  await page.goto('/offer/e2e-offer/address')
  const street = page.getByTestId('offer-street')
  await street.click()
  await street.pressSequentially('14 Water')
  await expect(page.getByTestId('offer-street-suggestion')).toHaveCount(2)
  await street.press('ArrowDown')
  await street.press('Enter')
  await expect(page.getByTestId('offer-suburb')).toHaveValue('Sky City')
  await expect(page).toHaveURL(/\/address$/)
})

test('without Google the street is a plain field and no error shows', async ({ page }) => {
  await page.route('https://maps.googleapis.com/**', (route) => route.abort())
  await page.goto('/offer/e2e-offer/address')
  const street = page.getByTestId('offer-street')
  await street.click()
  await street.pressSequentially('14 Watervalspruit Street')
  await page.waitForTimeout(500)
  await expect(page.getByTestId('offer-street-suggestions')).toHaveCount(0)
  await expect(page.getByRole('alert')).toHaveCount(0)
  await page.getByTestId('offer-suburb').fill('Sky City')
  await page.getByTestId('offer-city').fill('Alberton')
  await page.getByTestId('offer-postal-code').fill('1449')
  await page.getByTestId('offer-address-next').click()
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/questions/)
})

// A 414 px phone with the keyboard up leaves about 480 px: the list opens where it fits, never under the keyboard
test('on a short phone screen the whole list stays in view', async ({ page }) => {
  await page.setViewportSize({ width: 414, height: 480 })
  await fakeGoogle(page)
  await page.goto('/offer/e2e-offer/address')
  const street = page.getByTestId('offer-street')
  await street.click()
  await street.pressSequentially('14 Water')
  const list = page.getByTestId('offer-street-suggestions')
  await expect(page.getByTestId('offer-street-suggestion')).toHaveCount(2)
  // Inside the step's scroll area, which ends above the Continue button
  const box = (await list.boundingBox())!
  const area = (await page.locator('main.promo-scroll').boundingBox())!
  expect(box.y).toBeGreaterThanOrEqual(area.y)
  expect(box.y + box.height).toBeLessThanOrEqual(area.y + area.height)
  expect(await street.evaluate((input) => getComputedStyle(input).fontSize)).toBe('16px')
  await page.getByTestId('offer-street-suggestion').last().click()
  await expect(page.getByTestId('offer-city')).toHaveValue('Alberton')
})
