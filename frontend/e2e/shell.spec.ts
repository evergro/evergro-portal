import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { execFileSync } from 'node:child_process'
import { expect, test, type Page } from '@playwright/test'
import { customer, login } from './helpers'

// The routes come from the router itself, so this list cannot drift from the app
const routerSource = readFileSync(join(import.meta.dirname, '..', 'src', 'router', 'index.ts'), 'utf8')
const routes = [...routerSource.matchAll(/\{ path: "([^"]+)"/g)]
  .map((match) => match[1])
  .filter((path) => !path.includes('(') && path !== '/')
  .filter((path) => !path.startsWith('/promo') && !path.endsWith('/pricing'))
  .map((path) => path.replace('/:campaign', '/e2e-offer').replace('/:id', '/x').replace('/:channel', '/email'))
const portalRoutes = routes.filter((path) => path.startsWith('/portal'))
const publicRoutes = routes.filter((path) => !path.startsWith('/portal'))

// The public routes need a running offer, which the hero seed makes
test.beforeAll(() => {
  execFileSync('bench', ['--site', process.env.E2E_SITE ?? 'evergro.local', 'execute', 'portal.tests.e2e_seed.seed_hero_offer'], {
    cwd: join(import.meta.dirname, '..', '..', '..', '..'),
    stdio: 'ignore',
  })
})

const needsCustomer = () => test.skip(!customer.email || !customer.name, 'E2E_CUSTOMER_EMAIL and E2E_CUSTOMER_NAME are not set')

test('the router declares the routes this spec checks', () => {
  expect(portalRoutes.length).toBeGreaterThan(15)
  expect(publicRoutes).toContain('/offer/e2e-offer')
})

// A property page that is not the customer's says it cannot be found, so the routes use one the customer owns
async function getOwnPropertyId(page: Page) {
  await page.goto('/portal/account/properties')
  const href = await page.locator('a[href^="/portal/account/properties/"]').first().getAttribute('href')
  return href!.split('/').pop()!
}

test('every portal route opens directly and survives a refresh, as a customer', async ({ page }) => {
  test.setTimeout(120_000)
  needsCustomer()
  await login(page, customer)
  const propertyId = await getOwnPropertyId(page)
  for (const route of portalRoutes) {
    const path = route.replace('/properties/x', `/properties/${propertyId}`)
    const response = await page.goto(path)
    expect(response?.status(), path).toBe(200)
    await expect(page.locator('#root'), path).not.toBeEmpty()
    await page.reload()
    await expect(page.locator('#root'), `${path} after refresh`).not.toBeEmpty()
    // Pause, change and cancel need a running plan, which the demo property may not have: they then say so
    if (/\/properties\/[^/]+\/(pause|change|cancel)$/.test(path)) continue
    await expect(page.getByText("We can't find that page"), path).toHaveCount(0)
  }
})

test('the public routes open as a guest', async ({ page }) => {
  for (const path of publicRoutes) {
    const response = await page.goto(path)
    expect(response?.status(), path).toBe(200)
    await expect(page.locator('#root'), path).not.toBeEmpty()
  }
})

test('opening /portal makes one get_profile request', async ({ page }) => {
  needsCustomer()
  await login(page, customer)
  // The page the login lands on may still be loading its own profile
  await page.waitForLoadState('networkidle')
  const calls: string[] = []
  page.on('request', (request) => {
    if (request.url().includes('portal.api.portal.get_profile')) calls.push(request.url())
  })
  await page.goto('/portal')
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
  expect(calls).toHaveLength(1)
})

test('after logout the back button does not bring the portal back', async ({ page }) => {
  needsCustomer()
  await login(page, customer)
  await page.goto('/portal/account')
  await page.getByRole('button', { name: 'Account menu' }).click()
  await page.getByRole('menuitem', { name: 'Log out' }).click()
  await page.getByRole('button', { name: 'Log out' }).last().click()
  await expect(page).toHaveURL(/\/$/)
  await page.goBack()
  await page.goto('/portal')
  await expect(page).toHaveURL(/\/login\?redirect-to=(%2F|\/)portal/)
})

test('an unknown path under /portal shows Not found with a link home', async ({ page }) => {
  needsCustomer()
  await login(page, customer)
  await page.goto('/portal/does/not/exist')
  await expect(page.getByRole('heading', { name: "We can't find that page" })).toBeVisible()
  await page.getByRole('link', { name: 'Go to Home' }).click()
  await expect(page).toHaveURL(/\/portal$/)
})

test('Back on a screen opened directly goes up one level', async ({ page }) => {
  needsCustomer()
  await login(page, customer)
  await page.goto('/portal/account/payments')
  await page.getByRole('button', { name: 'Go back' }).first().click()
  await expect(page).toHaveURL(/\/portal\/account$/)
})

// Back on a phone: press it until the tab bar is back. It must end on the tab root and never bounce between two
// screens (owner, 2026-12-03, spec 041)
async function pressBackToTheTab(page: import('@playwright/test').Page) {
  const seen: string[] = []
  for (let press = 0; press < 6; press += 1) {
    const back = page.getByRole('button', { name: 'Go back' }).first()
    // The first screen may still be loading
    if (press === 0) await back.waitFor()
    if (!(await back.isVisible())) break
    const before = page.url()
    await back.click()
    await page.waitForURL((url) => url.href !== before)
    // Let the next screen mount, so the next press is on its own Back
    await page.waitForTimeout(500)
    seen.push(new URL(page.url()).pathname)
  }
  return seen
}

test.describe('Back from a deep link on a phone', () => {
  test.use({ viewport: { width: 414, height: 896 } })

  test('the card page opened fresh goes up to Payments, then Account, and stops', async ({ page }) => {
    needsCustomer()
    await login(page, customer)
    await page.goto('/portal/account/payments/card')
    expect(await pressBackToTheTab(page)).toEqual(['/portal/account/payments', '/portal/account'])
  })

  test('Payments, the card and Back again never loop', async ({ page }) => {
    needsCustomer()
    await login(page, customer)
    await page.goto('/portal/account/payments/card')
    await page.getByRole('button', { name: 'Go back' }).first().click()
    await page.getByRole('link', { name: /Active card/ }).click()
    await expect(page).toHaveURL(/\/payments\/card$/)
    expect(await pressBackToTheTab(page)).toEqual(['/portal/account/payments', '/portal/account'])
  })

  test('a property opened fresh goes up to My properties, then Account, and stops', async ({ page }) => {
    needsCustomer()
    await login(page, customer)
    await page.goto('/portal/account/properties')
    const href = await page.locator('a[href^="/portal/account/properties/"]').first().getAttribute('href')
    await page.goto(href!)
    expect(await pressBackToTheTab(page)).toEqual(['/portal/account/properties', '/portal/account'])
  })
})

for (const path of ['/login', '/portal/account/profile', '/offer/e2e-offer/address']) {
  test(`fields on ${path} are 16 px on a phone, so iOS does not zoom`, async ({ page }) => {
    await page.setViewportSize({ width: 414, height: 896 })
    if (path.startsWith('/portal')) {
      needsCustomer()
      await login(page, customer)
    }
    await page.goto(path)
    const field = page.locator('input:visible:not([type=checkbox]):not([type=radio]), textarea:visible, select:visible').first()
    await expect(field).toBeVisible()
    expect(await field.evaluate((element) => getComputedStyle(element).fontSize)).toBe('16px')
  })
}

const everyRoute = [...portalRoutes, ...publicRoutes]

for (const width of [390, 320]) {
  test(`nothing scrolls sideways at ${width} px wide`, async ({ page }) => {
    test.setTimeout(120_000)
    needsCustomer()
    await page.setViewportSize({ width, height: 800 })
    await login(page, customer)
    const propertyId = await getOwnPropertyId(page)
    const problems: string[] = []
    for (const route of everyRoute) {
      const path = route.replace('/properties/x', `/properties/${propertyId}`)
      await page.goto(path)
      // The old plan addresses redirect once the app has loaded
      await page.waitForLoadState('networkidle')
      await page.waitForTimeout(400)
      const measured = await page.evaluate(() => {
        window.scrollTo(120, 0)
        const main = document.querySelector('main')
        const wrapperWidth = main?.firstElementChild?.getBoundingClientRect().width ?? 0
        return {
          scrollWidth: document.documentElement.scrollWidth,
          clientWidth: document.documentElement.clientWidth,
          scrolledSideways: window.scrollX,
          widestWrapper: Math.round(wrapperWidth),
          mainWidth: Math.round(main?.getBoundingClientRect().width ?? 0),
        }
      })
      if (measured.scrollWidth > measured.clientWidth) problems.push(`${path} scrollWidth ${measured.scrollWidth} > ${measured.clientWidth}`)
      if (measured.scrolledSideways !== 0) problems.push(`${path} scrolled sideways`)
      // The wrapper must be as wide as the screen, or the page zooms out on a phone even where overflow is clipped
      if (measured.mainWidth > 0 && measured.widestWrapper > measured.mainWidth) problems.push(`${path} wrapper ${measured.widestWrapper} > ${measured.mainWidth}`)
    }
    expect(problems).toEqual([])
  })
}

test.describe('phone width', () => {
  test.use({ viewport: { width: 390, height: 800 } })

  test('shows the tab bar and not the side nav', async ({ page }) => {
    needsCustomer()
    await login(page, customer)
    await page.goto('/portal/schedule')
    await expect(page.locator('nav').filter({ hasText: 'Schedule' }).last()).toBeVisible()
    await expect(page.locator('aside')).toBeHidden()
    await expect(page.getByRole('link', { name: 'Schedule' }).last()).toHaveAttribute('aria-current', 'page')
  })

  test('hides the tab bar on a deeper screen', async ({ page }) => {
    needsCustomer()
    await login(page, customer)
    await page.goto('/portal/account/payments')
    await expect(page.locator('nav').filter({ hasText: 'Schedule' })).toBeHidden()
    await expect(page.getByRole('button', { name: 'Go back' }).first()).toBeVisible()
  })

  test('Home shows the customer under the greeting and an account button', async ({ page }) => {
    needsCustomer()
    await login(page, customer)
    await page.goto('/portal')
    await expect(page.getByTestId('customer-name')).toHaveText(customer.customerName!)
    await expect(page.getByRole('button', { name: 'Account menu' })).toBeVisible()
  })
})

test.describe('phone with touch', () => {
  test.use({ viewport: { width: 390, height: 800 }, isMobile: true, hasTouch: true })

  // Mobile emulation matters: a phone zooms out when a page is wider than the screen, which is what made the bar look unfixed
  test('the tab bar stays at the bottom of Schedule, also after scrolling', async ({ page }) => {
    needsCustomer()
    await login(page, customer)
    await page.goto('/portal/schedule')
    const bar = page.locator('nav.fixed.bottom-0')
    await expect(bar).toBeVisible()
    const position = async () => bar.evaluate((element) => {
      const box = element.getBoundingClientRect()
      return { bottom: Math.round(box.bottom), width: Math.round(box.width), viewportHeight: window.innerHeight, viewportWidth: window.innerWidth }
    })
    const before = await position()
    expect(before.viewportWidth).toBe(390)
    expect(before.bottom).toBe(before.viewportHeight)
    expect(before.width).toBe(390)
    await page.mouse.wheel(0, 600)
    await page.evaluate(() => window.scrollTo(150, 600))
    await page.waitForTimeout(300)
    expect(await position()).toEqual(before)
  })
})

test.describe('laptop width', () => {
  test.use({ viewport: { width: 1280, height: 800 } })

  test('shows the side nav and not the tab bar, and a visit keeps Schedule active', async ({ page }) => {
    needsCustomer()
    await login(page, customer)
    await page.goto('/portal/schedule/v1')
    await expect(page.locator('aside')).toBeVisible()
    await expect(page.locator('aside').getByRole('link', { name: 'Schedule' })).toHaveAttribute('aria-current', 'page')
    await expect(page.locator('nav.fixed.bottom-0')).toBeHidden()
  })

  test('the person and the customer are shown once on Home', async ({ page }) => {
    needsCustomer()
    await login(page, customer)
    await page.goto('/portal')
    await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
    // A hidden copy would still be in the page, so count only what the person can see
    await expect(page.getByText(customer.name!, { exact: true }).filter({ visible: true })).toHaveCount(1)
    await expect(page.getByText(customer.customerName!, { exact: true }).filter({ visible: true })).toHaveCount(1)
  })
})
