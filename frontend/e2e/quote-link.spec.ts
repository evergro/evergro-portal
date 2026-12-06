import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, type Page, test } from '@playwright/test'

// The quotation page, from the email link and inside the portal (specs 035 and 050)
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', `portal.tests.e2e_seed.${method}`], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')
const seed = () => {
  const [name, link] = bench('seed_quote_page').split('|')
  return { name, link }
}
async function logIn(page: Page) {
  await page.goto('/login')
  await page.context().addCookies([{ name: 'sid', value: bench('make_quote_session'), domain: new URL(page.url()).hostname, path: '/' }])
}

test.use({ viewport: { width: 414, height: 896 } })
test.setTimeout(120_000)
test.describe.configure({ mode: 'serial' })

test('a wrong key shows the one not-valid page', async ({ page }) => {
  await page.goto(seed().link.replace(/key=.*/, 'key=wrong'))
  await expect(page.getByTestId('quote-invalid')).toContainText('This link is not valid')
  await expect(page.getByTestId('quote-lines')).toHaveCount(0)
})

test('a guest adds an extra, sees Pre-pay and accepts to the checkout', async ({ page }) => {
  const { link } = seed()
  await page.goto(link)
  await expect(page.getByTestId('quote-total-mobile')).toHaveText(/^R6\s000,00$/)
  // A once-off job has no notice period (spec 052)
  await expect(page.getByTestId('quote-trust')).not.toContainText('notice')
  await page.locator('[data-testid^=quote-optional-]').first().click()
  await expect(page.getByTestId('quote-total-mobile')).toHaveText(/^R6\s200,00$/)
  await page.getByTestId('quote-accept-open-mobile').click()
  await expect(page.getByTestId('quote-pay-prepay')).toContainText(/R5\s890,00/)
  await expect(page.getByTestId('quote-prepay-warning')).toHaveText('The discount falls away if unpaid after 7 days.')
  await expect(page.getByTestId('quote-name')).toHaveValue('E2E Quote Customer')
  await page.getByTestId('quote-name').fill('')
  await page.getByTestId('quote-accept-button').click()
  await expect(page.getByTestId('quote-error')).toContainText('full name')
  await page.getByTestId('quote-name').fill('Thandi Mokoena')
  await page.getByTestId('quote-pay-prepay').click()
  await page.getByTestId('quote-accept-button').click()
  await page.waitForURL(/\/paystack-checkout\//)
  await page.goto(link)
  await expect(page.getByTestId('quote-accepted')).toContainText('within one working day')
  await expect(page.getByTestId('quote-pay-deposit')).toBeVisible()
})

// The checkout is held back (204 keeps the browser on the page), as a person sees it after pressing Back from it
async function expectAccepted(page: Page) {
  await expect(page.getByTestId('quote-accepted')).toBeVisible()
  await expect(page.getByTestId('quote-accepted-badge')).toBeVisible()
  // Extras that were not added are gone once it is answered (spec 052)
  await expect(page.getByTestId('quote-lines')).not.toContainText('Often bought together')
  for (const id of ['quote-accept-open', 'quote-accept-open-mobile', 'quote-decline-open', 'quote-decline-open-mobile']) await expect(page.getByTestId(id)).toHaveCount(0)
}

for (const [door, width] of [['link', 414], ['link', 1280], ['portal', 414], ['portal', 1280]] as const) {
  test(`right after accepting at ${width} px (${door}) the page is accepted, and stays so on a fresh load`, async ({ page }) => {
    const { name, link } = seed()
    await page.setViewportSize({ width, height: 896 })
    if (door === 'portal') await logIn(page)
    await page.route('**/paystack-checkout/**', (route) => route.fulfill({ status: 204 }))
    await page.goto(door === 'portal' ? `/portal/quotes/${name}` : link)
    await page.getByTestId(width < 768 ? 'quote-accept-open-mobile' : 'quote-accept-open').click()
    await page.getByTestId('quote-name').fill('Thandi Mokoena')
    await page.getByTestId('quote-accept-button').click()
    await expectAccepted(page)
    await page.reload()
    await expectAccepted(page)
    await expect(page.getByTestId('quote-pay-deposit')).toBeVisible()
  })
}

test('a guest declines with a reason and reopens', async ({ page }) => {
  await page.goto(seed().link)
  await page.getByTestId('quote-decline-open-mobile').click()
  await expect(page.getByTestId('quote-decline-confirm')).toBeDisabled()
  await page.getByRole('radio', { name: 'It costs too much' }).click()
  await page.getByTestId('quote-decline-confirm').click()
  await expect(page.getByTestId('quote-declined')).toBeVisible()
  await page.getByTestId('quote-reopen').click()
  await expect(page.getByTestId('quote-accept-open-mobile')).toBeVisible()
})

test('after the Pre-pay discount lapsed, the expired link and the portal take the full price', async ({ page }) => {
  const [name, link] = bench('seed_lapsed_quote').split('|')
  for (const width of [414, 1280]) {
    await page.setViewportSize({ width, height: 896 })
    await page.goto(link)
    await expect(page.getByTestId('quote-lapsed')).toBeVisible()
    await expect(page.getByTestId('quote-pay-balance')).toContainText(/R6\s000,00/)
    await expect(page.getByTestId('quote-accept-open')).toHaveCount(0)
  }
  await logIn(page)
  await page.goto(`/portal/quotes/${name}`)
  await page.getByTestId('quote-pay-balance').click()
  await page.waitForURL(/\/paystack-checkout\//)
  const checkout = page.url()
  await page.goto(link)
  await page.getByTestId('quote-pay-balance').click()
  await page.waitForURL(checkout)
})

test('the customer opens it from Home inside the portal, and the X removes the card', async ({ page }) => {
  const { name } = seed()
  await logIn(page)
  await page.goto('/portal')
  await page.getByTestId('open-quote-review').click()
  await expect(page).toHaveURL(new RegExp(`/portal/quotes/${name}$`))
  await expect(page.getByTestId('quote-lines')).toBeVisible()
  await page.goto('/portal')
  await page.getByTestId('open-quote-close').click()
  await expect(page.getByTestId('open-quote-card')).toHaveCount(0)
  await page.reload()
  await expect(page.getByRole('navigation').first()).toBeVisible()
  await expect(page.getByTestId('open-quote-card')).toHaveCount(0)
})
