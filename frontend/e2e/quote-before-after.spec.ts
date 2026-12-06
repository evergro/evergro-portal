import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { expect, type Page, test } from '@playwright/test'

// Before and after photos on the quotation page, and only there (spec 055)
const site = process.env.E2E_SITE ?? 'evergro.local'
const bench = (method: string) =>
  execFileSync('bench', ['--site', site, 'execute', method], { cwd: join(import.meta.dirname, '..', '..', '..', '..'), encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim().split('\n').pop()!.replace(/^"|"$/g, '')
const seed = () => {
  const [name, link] = bench('portal.tests.seed_before_after.seed_before_after_quote').split('|')
  return { name, link }
}
async function logIn(page: Page) {
  await page.goto('/login')
  await page.context().addCookies([{ name: 'sid', value: bench('portal.tests.e2e_seed.make_quote_session'), domain: new URL(page.url()).hostname, path: '/' }])
}

test.setTimeout(120_000)
test.describe.configure({ mode: 'serial' })

for (const [door, width] of [['link', 414], ['link', 1280], ['portal', 414], ['portal', 1280]] as const) {
  test(`the pair shows on the lines that have one at ${width} px (${door})`, async ({ page }) => {
    const { name, link } = seed()
    await page.setViewportSize({ width, height: 896 })
    if (door === 'portal') await logIn(page)
    await page.goto(door === 'portal' ? `/portal/quotes/${name}` : link)
    const blocks = page.getByTestId('quote-before-after')
    await expect(blocks).toHaveCount(2)
    await blocks.first().scrollIntoViewIfNeeded()
    // A guest sees the public photos: both images decode
    await expect.poll(() => blocks.first().locator('img').evaluateAll((images) => images.every((image) => (image as HTMLImageElement).naturalWidth > 0))).toBe(true)
    await expect(blocks.first().locator('img').first()).toHaveAttribute('loading', 'lazy')
    await expect(blocks.first()).toContainText('Before')
    await expect(blocks.first()).toContainText('After')
    const box = await blocks.first().boundingBox()
    expect(box!.x + box!.width).toBeLessThanOrEqual(width)
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
  })
}
