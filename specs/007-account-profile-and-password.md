# Account profile and password

Date: 2026-11-23
Status: **Done.** 2026-11-29.

## Problem

The Account screen and header show a customer from fake data. The profile and password screens need real data and saving.

## Goal

A customer sees their name, email, phone, birthday and "customer since", edits what they are allowed to edit, and changes their password.

## What the mockup has

`Customer` type: `name`, `email`, `phone`, `birthday`, `since`, `avatar`. Routes: `/portal/account`, `/portal/account/profile`, `/portal/account/password`. The Account menu also links to properties, payments, refer, notifications and logout.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Sources | The person is the `User` (spec 003 Phase 6): name (`full_name`, `first_name`), email, phone (`mobile_no`), birthday (`birth_date`) and picture (`user_image`). The customer only gives `customerName` and `since` (`customer_name`, `creation`). The `Contact` is not used |
| 2 | Editable | Phone and birthday, saved on the `User`. Email is the login, so it is read only. The name is read only. Both change through Support |
| 3 | Avatar | Initials when there is no picture. Picture upload is its own phase |
| 4 | Password | Check the old password, check strength with Frappe's own checker, then set the new one. The device that made the change stays logged in. Every other session of that login is logged out, always, whatever System Settings says (confirmed 2026-11-29) |
| 5 | Validation | On the server first, then on the screen. Plain English messages next to the field |

## Code

```python
# portal/api/portal.py
@frappe.whitelist()
def get_profile() -> dict:
	return profile.get_profile(get_customer_for_session())


@frappe.whitelist(methods=["POST"])
def update_profile(phone: str, birthday: str | None = None) -> dict:
	return profile.update_profile(get_customer_for_session(), phone, birthday)


@frappe.whitelist(methods=["POST"])
def update_password(old_password: str, new_password: str) -> None:
	profile.update_password(frappe.session.user, old_password, new_password)
```

```python
# portal/services/profile.py (password part)
import frappe
from frappe import _
from frappe.utils.password import check_password, update_password as set_password
from frappe.core.doctype.user.user import test_password_strength


def update_password(user: str, old_password: str, new_password: str) -> None:
	check_password(user, old_password)
	# This one sets the policy flag; frappe.utils.password_strength does not (Phase 0)
	strength = test_password_strength(new_password)
	if strength and not strength["feedback"]["password_policy_validation_passed"]:
		frappe.throw(_("Choose a stronger password."), frappe.ValidationError)
	set_password(user, new_password)
```

```ts
// frontend/src/data/useProfile.ts adds the writer
export function useUpdateProfile() {
  return createResource({ url: `${config.apiPath}.update_profile` });
}
// In ProfileView: updateProfile.submit({ phone, birthday }).then(() => profile.reload())
```

## Phases

### Phase 0: facts

- Read `ProfileView` and `PasswordView` and list the fields they show.
- The existing `update_profile` lets the client change `first_name` and `last_name`. Decision 2 makes the name read only, so Phase 2 removes those arguments.
- On a test customer, record which `Contact` is linked, which field holds the mobile number, and where the picture is stored.
- Check `check_password` and `test_password_strength` exist with these names in the installed Frappe.

### Phase 1: read the profile

- Implement `get_profile` (stub from spec 002 becomes real). Backend test for each field and for a customer with no birthday or phone.
- Playwright: `/portal/account` and `/portal/account/profile` show the test customer's real details.

### Phase 2: edit phone and birthday

- `update_profile` validates a South African mobile number format and a birthday that is a past date, and ignores any customer or contact id from the client.
- Backend tests: valid save, bad phone, birthday in the future, an attempt to edit another customer's contact. Playwright: edit the phone, save, refresh, the new value shows. Leaving with unsaved changes asks first.

### Phase 3: change password

- Implement `update_password` and bind `PasswordView`.
- Backend tests: wrong old password, weak new password, success, old password no longer works. Playwright: change the password, log out, log in with the new one.

### Phase 4: profile picture (optional)

- Upload through a whitelisted method that accepts an image up to a size limit and attaches it to the user's own record. Backend test refuses a non-image and a file that is too large.

### Phase 5: docs

- Light and dark screenshots of Account, Profile and Password in `docs/`.

## Tests

- Backend: `portal/tests/test_profile.py`.
- Vitest: phone validation.
- Playwright: `e2e/profile.spec.ts`.

## Out of scope

- Changing name or email in the portal.
- Account deletion.

## Open questions

None. The name is read only (Decision 2), confirmed 2026-11-27. Other sessions log out on a password change (Decision 4), confirmed 2026-11-29.

## Progress

- [x] Phase 0 (2026-11-29)
  - `ProfileView` shows four inputs, all editable: Full name (`name`), Email (`email`), Phone (`phone`, `tel`), Birthday (`birthday`, `date`), and a Save changes button with a toast. It still reads and writes through `getCustomer` and `updateCustomer` from `services/api` (the mock), which breaks the app rule. Phase 2 binds it and makes name and email read only.
  - `PasswordView` shows Current password, New password and Confirm new password (`minlength="6"`). Save only compares the two new fields on the screen and shows a toast. Nothing is sent.
  - `AccountView` and the header already read `useProfile()` (spec 003 Phase 6). `get_profile` is already real and tested in `portal/tests/test_profile.py` (each field, no photo gives initials, private photo URL, type keys, switching, refused without a customer and as guest). So Phase 1 only adds what is missing: the no-phone and no-birthday case and the Playwright check.
  - Changed from the plan: `update_profile(phone, birthday)` already takes no `first_name` or `last_name` (spec 003 removed them, a test proves it). It does no validation yet: any text is saved as the phone, and a future birthday is accepted. Phase 2 adds that.
  - Site data: 4 users have the `Customer` role. One has two linked `Contact`s, each with `mobile_no` and `phone`, but the profile reads the `User`, which has `mobile_no` and `birth_date` and a private `user_image` under `/private/files/` (served by `get_private_image`). The other three have no contact, phone, birthday or picture, so the empty case is real.
  - Frappe 15.124.0 has `frappe.utils.password.check_password(user, pwd, ...)`, `frappe.utils.password.update_password(user, pwd, ..., logout_all_sessions=False)` and `frappe.utils.password_strength.test_password_strength(password, user_inputs=None)`.
  - Changed from the plan: the sketch in **Code** is wrong about strength. `frappe.utils.password_strength.test_password_strength` returns only the zxcvbn score and feedback and never sets `password_policy_validation_passed`, so the sketch would raise `KeyError`. The flag is set by `frappe.core.doctype.user.user.test_password_strength(new_password)`, which compares the score with System Settings `minimum_password_score` (2 on the site, policy enabled) and returns `{}` when the policy is off. Phase 3 uses that one and passes the user's own name, email and birthday so they count against the password. It also checks Frappe's `MAX_PASSWORD_SIZE`.
  - System Settings `logout_on_password_reset` is 1. Asked whether other sessions log out; answer 2026-11-29: yes, always, and only this device stays logged in (Decision 4).
- [x] Phase 1 (2026-11-29)
  - `ProfileView` reads `useProfile()` (the shared resource the header and Account use) instead of the mock. Name and email are read only, with "To change your name or email, contact us" linking to Support. Phone and birthday are shown read only until Phase 2 adds saving.
  - Backend: `test_no_phone_or_birthday_gives_empty_text` in `test_profile.py` (17 tests pass).
  - Added (not in the plan): `seed_profile` in `portal/tests/e2e_seed.py` makes `E2E Profile Customer` with the login `e2e-profile@example.com` (`E2E_PROFILE_*` in `~/.config/evergro/e2e.env`). The profile and password tests change its phone and password, so they get a login of their own. Running the seed puts back the phone, birthday and password.
  - Found: `User.mobile_no` is a **unique** column. Two logins cannot share a phone number. The seed first reused the phone of a backend test and broke it, so the seed now has its own number. Phase 2 must turn a taken number into a plain message.
  - Playwright `e2e/profile.spec.ts`: Account shows the real name and "customer since"; Profile shows the real name, email, phone and birthday, and name and email are not editable. 2 passed.
- [x] Phase 2 (2026-11-29)
  - `portal/services/profile.py` `update_profile(phone, birthday)` saves only the logged in `User`'s `mobile_no` and `birth_date`. The API method keeps the `get_customer_for_session()` guard and passes no customer, because the person is the User. Frappe drops arguments a method does not declare, so a `customer`, `contact` or `user` from the client never arrives (tested through `frappe.call`).
  - Phone: 0, 27 or +27, then 6, 7 or 8, then eight digits. Spaces, dashes and brackets are allowed. It is saved in one form, `0821234567`, so the unique check compares like with like. Because `User.mobile_no` is unique, a number on another login is refused with "This number is on another account. Contact us and we will sort it out." The phone is required (the screen has no way to clear it).
  - Birthday: `YYYY-MM-DD`, before today. Empty clears it. Changed from the plan: it is parsed with `datetime.date.fromisoformat`, not `getdate`, because `getdate` adds its own second message on bad text.
  - Each field has its own error type (`InvalidPhone`, `InvalidBirthday`). The screen reads `exc_type` and puts the server's message under the right field. The screen checks the same phone rule first (`features/account/profile/phone.ts`) and sets the date input's `max` to yesterday.
  - `ProfileView` saves through `useUpdateProfile()` (`src/data/useProfile.ts`), then reloads the shared profile, so the header and Account update too. Save is off until something changed. Leaving with unsaved changes opens a "Leave without saving?" dialog. A refresh or a closed tab gets the browser's own prompt. `ConfirmDialog` takes optional title, message and button labels; its defaults are still the log out wording.
  - Tests: backend 8 new in `TestUpdateProfile` (forms of a number, bad phones save nothing, a taken number, saving your own number again, birthday today or later, not a date, empty birthday clears, client ids ignored). Full suite 147 passed. Mutation check: without the taken-number check or the past-date check, those tests fail. Vitest `phone.test.ts` (14 cases) and `ProfileView.test.ts` (server errors land under the right field; only phone and birthday are sent), 17 pass. Playwright: save, refresh, the new value shows, then put back; a wrong number is explained and not saved; leaving asks, Keep editing stays, Leave goes. 5 passed.
- [x] Phase 3 (2026-11-29)
  - `update_password(old_password, new_password)` in `portal.api.portal` (POST, needs a customer like every portal method), served by a new `portal/services/password.py`. Changed from the plan: its own file, not `profile.py`, so each file holds one job.
  - Order: the new password is not empty and not over Frappe's `MAX_PASSWORD_SIZE` (checked first, so a huge text is never hashed); the current password is right; the new one passes the site's password policy (`frappe.core.doctype.user.user.test_password_strength`, see Phase 0); then `frappe.utils.password.update_password(..., logout_all_sessions=True)`, which keeps this session and force-logs-out every other one. `last_password_reset_date` is set as Frappe's own reset does.
  - Added (not in the plan): a wrong current password counts as a failed login on Frappe's `LoginAttemptTracker`, with the site's own limits (System Settings `allow_consecutive_login_attempts` 10, `allow_login_after_fail` 60 s). Past the limit even the right password is refused for that time with "Too many wrong passwords. Wait a few minutes and try again." Without it, a stolen session could guess the current password without end. Frappe's `rate_limit` was not used: it counts every request per IP, and a household shares one IP. The lock is asked for with `raise_locked_exception=False`, because Frappe's own `SecurityException` would reach the screen as a server error.
  - The weak password message is "Choose a stronger password." plus Frappe's own hint (its warning or first suggestion). Its checker also counts the person's name, email and birthday against the password.
  - Errors have their own types: `WrongPassword` and `TooManyTries` show under Current password, `WeakPassword` under New password. The screen checks that both new fields match before it sends. It says before saving that other devices will be logged out, and after saving clears the form and shows "Password changed. Other devices are logged out".
  - Tests: backend `test_password.py` 9 (new works and old does not, wrong current, weak, the hint, empty or huge, this session stays and two others go, the lock, guest, no customer). Full suite 156 passed. Mutation check: with `logout_all_sessions=False`, or without the lock check, those tests fail. Vitest `PasswordView.test.ts` 5. Playwright 3 more (wrong current, weak, and a full change: both devices logged in first, then this one stays, the other is sent to `/login`, log out, log in with the new password, put the old one back). 8 passed.
- [x] Phase 4 (2026-11-29)
  - Decided 2026-11-29: the limit lives in a new single `Evergro Portal Settings` (planned in `data-model.md` for spec 010, made now with one field, `max_profile_picture_mb`, default 5, System Manager only). Frappe's own `max_file_size` is 25 MB on the site, too big for a picture. JPEG, PNG and WebP are allowed, judged by the file's real content. HEIC is not, because browsers cannot show it.
  - `upload_profile_picture()` in `portal.api.portal` (POST, needs a customer, takes no name: it always works on the logged in User) reads the `file` part of the request. `portal/services/profile_picture.py` reads at most one byte past the limit, so a huge upload is never read whole, then opens it with Pillow. A file Pillow cannot open, or a format outside the three, is refused with "Choose a JPEG, PNG or WebP picture."
  - Added (not in the plan): the picture is turned upright, shrunk to at most 512 px a side and saved again. Saving again drops the camera's metadata, so the GPS location in a phone photo of the customer's home is not kept.
  - It is stored as a private `File` attached to the User (`attached_to_field` `user_image`), and `User.user_image` points to it. The old picture's File is deleted. Found while writing it: Frappe reuses the stored file when the same picture is uploaded again, so the new File has the old URL. The delete therefore skips the new File by name, and a test covers it.
  - Changed: the private image URL now ends in `&v=` and 10 characters of a hash of the file URL. Otherwise the URL never changes and a browser keeps showing the old picture. No name is in the URL, as before. `get_private_image` ignores the extra argument.
  - Frontend: `ProfilePicture.vue` at the top of the Profile card uses frappe-ui's `FileUploader` (it sends the CSRF token and gives progress and the server's error) posting to the new method. Avatar plus **Add a photo** or **Change photo**, progress while uploading, the error under the button, "Photo saved" after. It reloads the shared profile, so the header and Account show the new picture too. Not mocked: with `VITE_USE_MOCK_API` the upload still goes to the server.
  - Fixed while building: a profile reload (after a photo upload) used to reset the phone and birthday inputs and wipe what the customer was typing. A field now follows the server only while it holds the last saved value, and a save copies back what the server stored.
  - Tests: backend `test_profile_picture.py` 9 (stored privately on your own User, PNG and WebP keep their format, not an image, GIF, empty, over the limit in settings, a 2000 px photo becomes 512 px and loses its location, a new picture deletes the old one, the same picture twice keeps it) and 1 more in `test_profile.py` (a new picture gets a new URL). Full suite 166 passed. Mutation check: without shrinking, or without skipping the new File, those tests fail. Vitest: typing survives a reload. Playwright 2 more (a PNG uploads and its image really loads; a text file named `.png` is refused by the server). 10 passed.
- [x] Phase 5 (2026-11-29)
  - Changed from the plan: light screenshots only. `DOCS.md` says so while the portal has no dark mode, and the app's own file wins. `account-*-light.webp` already existed and Account did not change, so they stay. New: `profile-phone`, `profile-laptop`, `profile-phone-error` and `password-phone`, taken by `frontend/e2e/docs-screenshots-profile.spec.ts` with the demo profile login (nothing is saved). Headless Chromium shows a date input month first whatever the locale, so the alt text spells the birthday out.
  - New guides `docs/guides/update-your-profile.md` and `docs/guides/change-your-password.md`, with every message a customer can see and why. Reference: `update_profile`, `update_password` and `upload_profile_picture` in `docs/reference/api.md`, and `Evergro Portal Settings` in `docs/reference/doctypes.md`. `docs/index.md` and the sample-data note in `find-your-way-around.md` updated. Each statement was checked on `evergro.local` (for example the login page's **Forgot password?** link).
  - Bug found by looking at the screenshots: the demo login's avatar was blank. The Playwright test had uploaded a corrupt PNG, and the server had accepted it. Cause: Frappe's `File` module sets `ImageFile.LOAD_TRUNCATED_IMAGES = True` for the whole process, so Pillow's `load()` fills a broken image in instead of failing. Fixed with `verify()` before `load()`. A backend test with a PNG cut in half failed before the fix and passes after. Not covered: `verify()` checks nothing for JPEG, and Pillow has no switch per call, so a cut-off JPEG is still stored, partly grey. Checking for the JPEG end marker would refuse real phone photos that carry data after it, such as motion photos. Nothing harmful gets through, because the stored file is always encoded again. The Playwright test now uploads a valid picture and checks that the avatar really shows its colour.
  - Final run: backend 167, Vitest 73, Playwright 64 passed (21 skipped: the screenshot scripts, and the `E2E_MULTI_*` tests whose logins are not in this machine's `e2e.env`). `ruff` and the Frappe semgrep rules are clean on the changed files.
- [x] Review changes (2026-11-29, asked for after the phases)
  - Name and email are text under the photo, not read-only fields, because a field invites a customer to select it and try to type. Only Phone is a text field now (a Playwright test counts the inputs).
  - The photo is centred, with a small round pen button on its bottom-right corner as the only way to change it (`aria-label` **Add a photo** or **Change photo**). The button that sat beside it is gone.
  - Changed from Phase 2: the birthday uses frappe-ui's `DatePicker` instead of the browser's date input, with our own field as its trigger (it shows "4 May 1990"). `min` is 1900-01-01 and `max` yesterday, so today and later cannot be picked. The calendar popup is themed in `src/index.css`: frappe-ui's colours are CSS variables, so pointing `--surface-gray-*` and `--ink-gray-*` at the brand variables recolours it, only inside a popup that holds the calendar (`[data-slot='content']:has(...)`), so other frappe-ui popups keep their look. The Schedule calendar was not used: it is a month grid for visits with no fast way across decades. A Playwright test checks that the chosen day is the brand green; it fails without the theme. Not done: the date can no longer be cleared, because the trigger has no clear button. Nobody asked for it, and an empty birthday was never required.
  - Found while matching the birthday field to the phone field, and fixed app-wide (decided 2026-11-29): about 190 uses of 50 brand-colour opacity classes (`text-primary/45`, `border-primary/12`, `bg-primary/90` and so on) were never built by Tailwind. The brand colours were bare `var()`, to which Tailwind cannot add opacity, and 6, 7, 8, 12, 35, 45, 55 and 65 are not on Tailwind 3's opacity scale. Those elements fell back to default colours on every screen since the mockup was ported: grey field borders, card borders and muted text not as the mockup meant. `tailwind.config.js` now mixes each brand variable with `color-mix` and adds those steps. `src/brandOpacity.test.ts` compiles every such class the screens use and fails, naming them, if one is not built. It fails without the fix.
  - Every docs screenshot was taken again, because the fix changes every screen. The `E2E_MULTI_*` and no-customer logins were missing from this machine, so the Account, menu, login and Desk shots could not be taken before. `seed_accounts` in `portal/tests/e2e_seed.py` now makes Alex Demo with Demo Estate and Demo Gardens, and a login with no customer. The switching tests ran for the first time on this machine. Fixed an alt text that named a **Switch customer** row the menu does not have. Added `profile-birthday-phone-light.webp`.
  - Seen while testing: the dev server restarts when a Python file changes, and a Playwright run right then fails at `/login` with `ERR_EMPTY_RESPONSE`. Wait a few seconds and run again.
  - Found when the whole suite ran in parallel: 7 tests failed and all passed one at a time. Cause: every demo login allows 2 sessions at once (`User.simultaneous_sessions`), and 8 spec files log in as the same demo customer at the same time, so a third login logged out the oldest session in the middle of another test. It was there before; the switching tests that now run made it show. The seeds set `simultaneous_sessions` to 50 on every demo login (`prepare_demo_login`). Two full parallel runs then passed: 71 tests.
