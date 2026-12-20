import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'

// Spec 061 Phase 4: the link in the Area Opened message opens the offer at the price, with the person's own details and
// property filled in, and a used or wrong link says so. The token is made by the seed, as the staff Approve action does.
const site = process.env.E2E_SITE ?? 'evergro.local'
const getToken = (live: number) =>
  execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_seed.seed_resume_link', '--kwargs', `{'live': ${live}}`], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    encoding: 'utf8',
  })
    .trim()
    .split('\n')
    .at(-1)!
    .replace(/"/g, '')

test('the area-open link opens the plan with the price and the person already filled in', async ({ page }) => {
  const token = getToken(1)
  await page.goto('/offer/e2e-offer')
  await page.evaluate(() => sessionStorage.removeItem('evergro-offer-flow'))
  await page.goto(`/offer/e2e-offer?resume=${token}`)
  await expect(page).toHaveURL(/\/offer\/e2e-offer\/plan/)
  await expect(page.getByTestId('offer-plan')).toBeVisible()
  await expect(page.locator('body')).toContainText(/R\d/)
  expect(page.url()).not.toContain(token)
  const state = await page.evaluate(() => JSON.parse(sessionStorage.getItem('evergro-offer-flow')!))
  expect(state.details).toEqual({ name: 'Resume E2E', email: 'wait-resume-e2e@example.com', phone: '0825550177' })
  expect(state.street).toBe('Resume E2E Street')
})

test('a link used after sign-up, and a wrong one, say the link has ended and offer a fresh start', async ({ page }) => {
  for (const token of [getToken(0), 'not-a-real-token-at-all-0123456789']) {
    await page.goto(`/offer/e2e-offer?resume=${token}`)
    await expect(page.getByTestId('offer-resume-failed')).toContainText('expired or was already used')
    await expect(page.getByTestId('offer-resume-failed')).not.toContainText('Resume E2E')
  }
})
