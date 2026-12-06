import { expect, test } from '@playwright/test'

// Spec 058: every public page has what a search engine needs, shows no stock text and fits a phone.
const INDEXED = ['/', '/about', '/services', '/projects', '/contact', '/blog', '/privacy', '/terms-and-conditions', '/site-map', '/login', '/offer/standard']
// The login page and the offer have their own layout, so they have no site header or footer
const OWN_LAYOUT = ['/login', '/offer/standard']
const NOT_INDEXED = ['/offer/standard/questions']
const PLACEHOLDERS = [/Some Introduction/i, /Powered By/i, /lorem ipsum/i, /Nothing to show/i, /TODO/, /undefined/, /\{\{/]
const VIEWPORTS = [
  { name: 'phone', width: 414, height: 900 },
  { name: 'laptop', width: 1280, height: 900 },
]

for (const viewport of VIEWPORTS) {
  test.describe(`public pages at ${viewport.name}`, () => {
    test.use({ viewport })

    for (const path of [...INDEXED, ...NOT_INDEXED]) {
      test(`${path} is complete`, async ({ page, request }) => {
        const response = await page.goto(path)
        expect(response?.status(), path).toBe(200)
        await page.waitForLoadState('networkidle')
        const isIndexed = INDEXED.includes(path)

        const title = (await page.title()).trim()
        expect(title.length, 'title is 30 to 60 characters').toBeGreaterThanOrEqual(30)
        expect(title.length, 'title is 30 to 60 characters').toBeLessThanOrEqual(60)
        await expect(page.locator('h1')).toHaveCount(1)
        if (isIndexed) {
          const description = await page.locator('meta[name="description"]').getAttribute('content')
          expect((description ?? '').length, 'description is 120 to 160 characters').toBeGreaterThanOrEqual(120)
          expect((description ?? '').length, 'description is 120 to 160 characters').toBeLessThanOrEqual(160)
          const canonical = await page.locator('link[rel="canonical"]').getAttribute('href')
          expect(new URL(canonical ?? '').pathname).toBe(path)
          expect(await page.locator('script[type="application/ld+json"]').count()).toBeGreaterThan(0)
          if (!OWN_LAYOUT.includes(path)) {
            await expect(page.locator('header.site-header nav a[href="/blog"]').first()).toHaveCount(1)
            await expect(page.locator('footer.footer')).toHaveCount(1)
          }
        } else {
          expect(response?.headers()['x-robots-tag'], 'noindex header').toContain('noindex')
        }

        const text = await page.locator('body').innerText()
        for (const placeholder of PLACEHOLDERS) expect(text, String(placeholder)).not.toMatch(placeholder)

        const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
        expect(overflow, 'horizontal overflow').toBeLessThanOrEqual(0)

        const pictures = await page.locator('img[src^="http"]').evaluateAll((images) =>
          images.map((image) => (image as HTMLImageElement).src).filter((source) => !source.includes('googleusercontent')),
        )
        expect(pictures, 'pictures from another site').toEqual([])

        if (isIndexed && viewport.name === 'laptop') {
          const links = await page.locator('a[href^="/"]').evaluateAll((anchors) =>
            [...new Set(anchors.map((anchor) => anchor.getAttribute('href') as string))],
          )
          for (const link of links.filter((link) => !link.startsWith('/portal'))) {
            const result = await request.get(link, { maxRedirects: 0 })
            expect([200, 301, 302], link).toContain(result.status())
          }
        }
      })
    }
  })
}

test('removed pages answer gone and the sitemap lists none of them', async ({ request }) => {
  for (const path of ['/shop', '/cart', '/checkout', '/my-account', '/welcome', '/estimate']) {
    expect((await request.get(path)).status(), path).toBe(410)
  }
  const sitemap = await (await request.get('/sitemap.xml')).text()
  for (const path of ['shop', 'cart', 'checkout', 'my-account', 'welcome', 'estimate']) {
    expect(sitemap).not.toContain(`/${path}<`)
  }
  expect(await (await request.get('/robots.txt')).text()).toContain('Sitemap:')
})

test('the contact form sends a message and shows thanks', async ({ page }) => {
  await page.goto('/contact')
  await page.getByLabel('Your name').fill('Playwright Visitor')
  await page.getByLabel('Mobile number').fill('082 555 0101')
  await page.getByLabel('Email', { exact: true }).fill('playwright-contact@example.com')
  await page.getByLabel('Message', { exact: true }).fill('A test message from the website crawl.')
  await page.getByLabel(/I agree/).check()
  await page.getByRole('button', { name: 'Send message' }).click()
  await expect(page.locator('#contact-message')).toContainText('Thank you')
})
