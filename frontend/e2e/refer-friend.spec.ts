import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'

const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = join(import.meta.dirname, '..', '..', '..', '..')
const friendEmail = 'e2e-referred-friend@example.com'

function run(code: string): string {
  return execFileSync('bench', ['--site', site, 'execute', 'portal.tests.e2e_seed.run_refer_friend_check', '--args', JSON.stringify([code])], { cwd: bench }).toString().trim().split('\n').pop() ?? ''
}

// A guest, so no login: the page is public by design
test('A friend opens the shared link, sees the first name only and sends their details', async ({ page }) => {
  const code = run('prepare')
  await page.goto(`/refer/${code}`)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('E2E invited you to Evergro Landscapers')
  await expect(page.getByText('Your first cut is free')).toBeVisible()
  await expect(page.locator('body')).not.toContainText('Schedule Customer')
  await page.getByLabel('Your name').fill('E2E Referred Friend')
  await page.getByLabel('Cell phone number').fill('082 555 0177')
  await page.getByLabel('Email').fill(friendEmail)
  await page.getByLabel('Street address').fill('5 Oak Street')
  await page.getByLabel('Suburb').fill('Parkhurst')
  await page.getByRole('button', { name: 'Claim my free first cut' }).click()
  await expect(page.getByText("We'll be in touch soon.")).toBeVisible()
  expect(run('check')).toBe('lead and pending referral found')
})

test('An unknown code shows the offer with no name and no error', async ({ page }) => {
  await page.goto('/refer/NOBODY999')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('You are invited to Evergro Landscapers')
  await expect(page.getByText('Your first cut is free')).toBeVisible()
})
