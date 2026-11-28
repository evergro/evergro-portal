import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { customer, login } from './helpers'

// The routes come from the router itself, so this list cannot drift from the app
const routerSource = readFileSync(join(import.meta.dirname, '..', 'src', 'router', 'index.ts'), 'utf8')
const routes = [...routerSource.matchAll(/\{ path: "([^"]+)"/g)]
  .map((match) => match[1])
  .filter((path) => !path.includes('(') && path !== '/')
  .map((path) => path.replace('/:campaign?', '').replace('/:id', '/x').replace('/:channel', '/email'))
const portalRoutes = routes.filter((path) => path.startsWith('/portal'))
const publicRoutes = routes.filter((path) => !path.startsWith('/portal') && !path.startsWith('/start/pricing'))

const needsCustomer = () => test.skip(!customer.email || !customer.name, 'E2E_CUSTOMER_EMAIL and E2E_CUSTOMER_NAME are not set')

test('the router declares the routes this spec checks', () => {
  expect(portalRoutes.length).toBeGreaterThan(15)
  expect(publicRoutes).toContain('/promo')
})

test('every portal route opens directly and survives a refresh, as a customer', async ({ page }) => {
  needsCustomer()
  await login(page, customer)
  for (const path of portalRoutes) {
    const response = await page.goto(path)
    expect(response?.status(), path).toBe(200)
    await expect(page.locator('#root'), path).not.toBeEmpty()
    await page.reload()
    await expect(page.locator('#root'), `${path} after refresh`).not.toBeEmpty()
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
  await expect(page).toHaveURL(/\/login\?redirect-to=\/portal/)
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
