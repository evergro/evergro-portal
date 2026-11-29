import { expect, test, type Page } from '@playwright/test'
import { login, type Account } from './helpers'

// Needs the demo login: bench --site evergro.local execute portal.tests.e2e_seed.seed_profile
// It has a login of its own because these tests change its phone and password.
const person: Account = {
  email: process.env.E2E_PROFILE_EMAIL ?? '',
  password: process.env.E2E_PROFILE_PASSWORD ?? '',
  name: process.env.E2E_PROFILE_NAME ?? '',
}
test.skip(!person.email || !person.password, 'E2E_PROFILE_* is not set')
// The tests share one login and change it, so they run in order
test.describe.configure({ mode: 'serial' })

test('Account shows the real name and customer since', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(person.name!)
  await expect(page.getByText(/Evergro customer since [A-Z][a-z]+ \d{4}/)).toBeVisible()
})

test('Profile shows the real details, and name and email are text, not fields', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account/profile')
  await expect(page.getByTestId('profile-name')).toHaveText(person.name!)
  await expect(page.getByTestId('profile-email')).toHaveText(person.email)
  // Only phone is a text field; the name and email cannot be focused or selected as fields
  await expect(page.locator('form input:not([type="file"])')).toHaveCount(1)
  await expect(page.getByLabel('Phone')).toHaveValue('0825550177')
  await expect(page.getByRole('button', { name: 'Birthday' })).toHaveText('4 May 1990')
})

test('the birthday is picked from a calendar in the Evergro colours', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account/profile')
  await page.getByRole('button', { name: 'Birthday' }).click()
  const calendar = page.getByRole('grid', { name: 'Calendar dates' })
  await expect(calendar).toBeVisible()
  // The chosen day is the brand green, not frappe-ui's near-black
  const primary = await page.evaluate(() => {
    const probe = document.createElement('div')
    // frappe-ui paints through color-mix, which the browser reports as color(srgb …), so the probe does too
    probe.style.color = 'color-mix(in srgb, var(--color-primary) 100%, transparent)'
    document.body.append(probe)
    const colour = getComputedStyle(probe).color
    probe.remove()
    return colour
  })
  const chosen = calendar.locator('[aria-selected="true"], [data-value="1990-05-04"]').first()
  await expect(chosen).toHaveCSS('background-color', primary)
  await calendar.locator('[data-value="1990-05-11"]').click()
  await expect(page.getByRole('button', { name: 'Birthday' })).toHaveText('11 May 1990')
  await expect(page.getByRole('button', { name: 'Save changes' })).toBeEnabled()
})

async function savePhone(page: Page, phone: string) {
  await page.getByLabel('Phone').fill(phone)
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.getByText('Profile saved')).toBeVisible()
}

test('a new phone number is saved and shows after a refresh', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account/profile')
  await savePhone(page, '+27 82 555 0178')
  await page.reload()
  // The server keeps one form of the number
  await expect(page.getByLabel('Phone')).toHaveValue('0825550178')
  await savePhone(page, '0825550177')
})

test('a wrong number is explained next to the field and not saved', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account/profile')
  await page.getByLabel('Phone').fill('011 555 0188')
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.locator('#phone-error')).toHaveText('Enter a South African mobile number, like 082 123 4567.')
  await expect(page.getByLabel('Phone')).toHaveAttribute('aria-invalid', 'true')
  await page.reload()
  await expect(page.getByLabel('Phone')).toHaveValue('0825550177')
})

test('leaving with unsaved changes asks first', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account/profile')
  await page.getByLabel('Phone').fill('0825550199')
  await page.getByRole('link', { name: 'contact us' }).click()
  const dialog = page.getByRole('dialog', { name: 'Leave without saving?' })
  await expect(dialog).toBeVisible()
  await dialog.getByRole('button', { name: 'Keep editing' }).click()
  await expect(page).toHaveURL(/\/portal\/account\/profile$/)
  await expect(page.getByLabel('Phone')).toHaveValue('0825550199')
  await page.getByRole('link', { name: 'contact us' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Leave' }).click()
  await expect(page).toHaveURL(/\/portal\/support$/)
})

async function changePassword(page: Page, current: string, next: string) {
  await page.goto('/portal/account/password')
  await page.getByLabel('Current password').fill(current)
  await page.getByLabel('New password', { exact: true }).fill(next)
  await page.getByLabel('Confirm new password').fill(next)
  await page.getByRole('button', { name: 'Save password' }).click()
}

test('a wrong current password is explained and changes nothing', async ({ page }) => {
  await login(page, person)
  await changePassword(page, 'Not-My-Password-1', `${person.password}-New7`)
  await expect(page.locator('#current-error')).toHaveText('Your current password is not right.')
})

test('a weak new password is explained under the new password', async ({ page }) => {
  await login(page, person)
  await changePassword(page, person.password, 'password')
  await expect(page.locator('#password-error')).toContainText('Choose a stronger password.')
})

test('after a change only this device stays logged in and the new password works', async ({ page, browser }) => {
  const newPassword = `${person.password}-New7`
  const otherDevice = await browser.newPage()
  await login(otherDevice, person)
  await login(page, person)
  // Both are logged in before the change, so the logout below is the change's doing
  await otherDevice.goto('/portal/account')
  await expect(otherDevice.getByRole('heading', { level: 1 })).toHaveText(person.name!)

  await changePassword(page, person.password, newPassword)
  await expect(page.getByText('Password changed. Other devices are logged out')).toBeVisible()
  // This device still works
  await page.goto('/portal/account')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(person.name!)
  // The other device is sent to the login page
  await otherDevice.goto('/portal/account')
  await otherDevice.waitForURL(/\/login/)

  await page.request.get('/api/method/logout')
  await login(page, { ...person, password: newPassword })
  await changePassword(page, newPassword, person.password) // put it back for the next run
  await expect(page.getByText('Password changed. Other devices are logged out')).toBeVisible()
  await otherDevice.close()
})

function makePng(): Buffer {
  // An 8 x 8 PNG in rgb(20, 120, 60). Checked with Pillow's verify(): a broken test file would be stored as a blank picture
  return Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAgAAAAICAIAAABLbSncAAAAFElEQVR4nGMUqbBhwAaYsIoOWgkAoZAA2C2K1osAAAAASUVORK5CYII=', 'base64')
}

test('a photo is uploaded and shows in place of the initials', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account/profile')
  await page.locator('input[type="file"]').setInputFiles({ name: 'me.png', mimeType: 'image/png', buffer: makePng() })
  await expect(page.getByText('Photo saved')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Change photo' })).toBeVisible()
  const picture = page.locator('img[src*="get_private_image"]').first()
  await expect(picture).toBeVisible()
  // The picture really loads for its owner, and shows the green that was uploaded, not a blank square
  await expect.poll(() => picture.evaluate((image: HTMLImageElement) => image.complete && image.naturalWidth)).toBeGreaterThan(0)
  const pixel = await picture.evaluate((image: HTMLImageElement) => {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = 1
    const context = canvas.getContext('2d')!
    context.drawImage(image, 0, 0, 1, 1)
    return Array.from(context.getImageData(0, 0, 1, 1).data)
  })
  expect(pixel).toEqual([20, 120, 60, 255])
})

test('a file that only pretends to be a picture is refused by the server', async ({ page }) => {
  await login(page, person)
  await page.goto('/portal/account/profile')
  await page.locator('input[type="file"]').setInputFiles({ name: 'me.png', mimeType: 'image/png', buffer: Buffer.from('not a picture') })
  await expect(page.locator('#picture-error')).toHaveText('Choose a JPEG, PNG or WebP picture.')
})
