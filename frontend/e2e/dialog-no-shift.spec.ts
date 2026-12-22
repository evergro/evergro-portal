import { expect, test, type Page } from '@playwright/test'
import { customer, login } from './helpers'

// Headless Chromium hides scrollbars by default, which hides this bug. Keep them, so the desktop run has a real 15 px scrollbar.
test.use({ launchOptions: { ignoreDefaultArgs: ['--hide-scrollbars'] } })

const needsCustomer = () => test.skip(!customer.email, 'E2E_CUSTOMER_EMAIL is not set')

// The page content and the first fixed bar (side nav on desktop, bottom tab bar on a phone): neither may move
async function contentBox(page: Page) {
  return page.evaluate(() => {
    const box = (selector: string) => {
      const element = [...document.querySelectorAll(selector)].find((node) => (node as HTMLElement).offsetParent !== null || getComputedStyle(node).position === 'fixed')
      const rect = element?.getBoundingClientRect()
      return rect && rect.width ? { x: rect.x, width: rect.width } : null
    }
    return { content: box('#main-content'), tabBar: box('nav.fixed') }
  })
}

// A page long enough to scroll, so the browser shows a scrollbar the lock could take away
// On a phone the account menu is the avatar on Home; on desktop it is in the side nav on every page.
async function openLongPage(page: Page, path: string) {
  await page.goto(path)
  await page.locator('#main-content').waitFor()
  await page.getByRole('button', { name: 'Account menu' }).first().waitFor()
  await page.evaluate(() => document.querySelector('#main-content')?.setAttribute('style', 'min-height: 200vh'))
}

for (const viewport of [
  { name: 'desktop', width: 1280, height: 800, path: '/portal/schedule' },
  { name: 'phone', width: 414, height: 896, path: '/portal' },
]) {
  test(`the page stays still when a menu or dialog opens (${viewport.name})`, async ({ browser }) => {
    needsCustomer()
    // A phone is a touch screen with overlay scrollbars, like the owner's iPhone; desktop has a mouse and a classic scrollbar
    const isPhone = viewport.name === 'phone'
    const context = await browser.newContext({ viewport: { width: viewport.width, height: viewport.height }, isMobile: isPhone, hasTouch: isPhone })
    const page = await context.newPage()
    await login(page, customer)
    await openLongPage(page, viewport.path)
    if (viewport.name === 'desktop') {
      const scrollbar = await page.evaluate(() => window.innerWidth - document.documentElement.clientWidth)
      expect(scrollbar, 'the test needs a classic scrollbar on desktop').toBeGreaterThan(0)
    }
    const before = await contentBox(page)

    await page.getByRole('button', { name: 'Account menu' }).first().click()
    await expect(page.getByRole('menu')).toBeVisible()
    expect(await contentBox(page)).toEqual(before)
    await page.keyboard.press('Escape')

    await page.getByRole('button', { name: 'Account menu' }).first().click()
    await page.getByRole('menuitem', { name: 'Log out' }).click()
    await expect(page.getByRole('dialog', { name: 'Log out?' })).toBeVisible()
    expect(await contentBox(page)).toEqual(before)
    await context.close()
  })
}
