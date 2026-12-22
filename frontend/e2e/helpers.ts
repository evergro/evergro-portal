import { type Page } from '@playwright/test'

// `name` is the person's name (the User's), which is not the customer's name
export type Account = { email: string; password: string; name?: string; customerName?: string }

// Credentials come from the environment so no password is stored in the repo.
export const customer: Account = {
  email: process.env.E2E_CUSTOMER_EMAIL ?? '',
  password: process.env.E2E_CUSTOMER_PASSWORD ?? '',
  name: process.env.E2E_CUSTOMER_NAME ?? '',
  customerName: process.env.E2E_CUSTOMER_CUSTOMER_NAME ?? '',
}
// A second customer with one visit, for the ownership checks (seeded by portal.tests.e2e_seed)
export const otherCustomer: Account = {
  email: process.env.E2E_OTHER_EMAIL ?? '',
  password: process.env.E2E_OTHER_PASSWORD ?? '',
}
export const staff: Account = {
  email: process.env.E2E_STAFF_EMAIL ?? '',
  password: process.env.E2E_STAFF_PASSWORD ?? '',
}

// One person (the User) who belongs to two customers. `firstCustomer` is active first (first by name), `secondCustomer` the other.
export const multiple = {
  email: process.env.E2E_MULTI_EMAIL ?? '',
  password: process.env.E2E_MULTI_PASSWORD ?? '',
  name: process.env.E2E_MULTI_NAME ?? '',
  firstCustomer: process.env.E2E_MULTI_FIRST_CUSTOMER ?? '',
  secondCustomer: process.env.E2E_MULTI_SECOND_CUSTOMER ?? '',
}

// Home shows one alert at a time, an unpaid invoice first (spec 073). This leaves only the one a test is about.
export async function showOnlyAlert(page: Page, kind: 'notice' | 'birthdayMonth') {
  await page.route('**/api/method/portal.api.portal.get_home', async (route) => {
    const response = await route.fetch()
    const body = await response.json()
    const kept = body.message[kind]
    await route.fulfill({ response, json: { message: { ...body.message, paymentAlert: null, isOnHold: false, notice: null, openQuote: null, cardPrompt: null, birthdayMonth: null, [kind]: kept } } })
  })
}

export async function login(page: Page, account: Account, path = '/login') {
  await page.goto(path)
  await page.locator('#usr').fill(account.email)
  await page.locator('#pwd').fill(account.password)
  await page.locator('#submitBtn').click()
  // Desk can take several seconds on its first load
  await page.waitForURL((url) => url.pathname !== '/login', { timeout: 30_000 })
}
