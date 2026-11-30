# Notification settings

Date: 2026-11-23
Status: **Done (2026-11-30).** Creates `Customer Notification Setting`.

## Problem

Customers should choose which messages they get, by email and by WhatsApp. Nothing stores the choice, and nothing that sends messages reads it.

## Goal

Account > Notifications lists Email and WhatsApp. Each opens a screen with five switches. The choice is saved, and the code that sends messages can ask whether a message is allowed.

## What the mockup has

`NotificationSettings { reminders, completed, invoices, promotions, referrals }`, routes `/portal/account/notifications` and `/portal/account/notifications/:channel`.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Storage | `Customer Notification Setting`, one row for each customer and channel, created the first time it is read |
| 2 | Defaults | Reminders, completed visits, invoices and referrals on. Promotions off |
| 3 | Channels | `Email` and `WhatsApp`. The `:channel` route value is `email` or `whatsapp` |
| 4 | Save | One Save button for the screen. Unsaved changes ask before leaving. The mockup saved on every switch, so this changes it |
| 5 | Who reads it | A helper `is_message_allowed(customer, channel, kind)` in `portal/services/notifications.py`. The sender (Frappe or n8n) calls it. The sender's own spec adds the call |

## Code

```python
# portal/api/portal.py
@frappe.whitelist()
def get_notification_settings(channel: str) -> dict:
	return notifications.get_settings(get_customer_for_session(), channel)


@frappe.whitelist(methods=["POST"])
def save_notification_settings(channel: str, settings: dict) -> dict:
	return notifications.save_settings(get_customer_for_session(), channel, settings)
```

```ts
export const useNotificationSettings = (channel: () => string) =>
  createResource<NotificationSettings>({
    url: `${config.apiPath}.get_notification_settings`,
    method: "GET",
    makeParams: () => ({ channel: channel() }),
    auto: true,
  });
export const useSaveNotificationSettings = () =>
  createResource({ url: `${config.apiPath}.save_notification_settings` });
```

## Phases

### Phase 0: facts

- Read `NotificationsView` and `ChannelView`. Check how WhatsApp and email messages are sent today (Frappe notifications, `frappe_whatsapp`, n8n) and write down where each would call `is_message_allowed`.

### Phase 1: doctype

- Create `Customer Notification Setting` with the name `{customer}-{channel}`. Backend tests: defaults, one row for each pair, a second row for the same pair is refused.

### Phase 2: read

- `get_settings` creates the row with defaults when missing. Backend tests: first read creates it, an unknown channel gives a clear error, another customer's row never returned. Playwright: both channels show.

### Phase 3: save

- `save_settings` accepts only the five known keys as booleans. Backend tests: a valid save, an unknown key is refused, a non-boolean is refused. Playwright: change a switch, save, refresh, it stays.

### Phase 4: the helper

- `is_message_allowed` with a test for each kind and channel, and for a customer with no row (defaults apply).

### Phase 5: docs

- Screenshots in `docs/`. Document where the sender calls the helper.

## Tests

- Backend: `portal/tests/test_notifications.py`.
- Playwright: `e2e/notifications.spec.ts`.

## Out of scope

- Changing the sender to use the helper.
- Push notifications and SMS.

## Open questions

None.

## Progress

- [x] Phase 0 (2026-11-30)
- [x] Phase 1 (2026-11-30)
- [x] Phase 2 (2026-11-30)
- [x] Phase 3 (2026-11-30)
- [x] Phase 4 (2026-11-30)
- [x] Phase 5 (2026-11-30)

### Phase 0 facts

Checked on `evergro.local` on 2026-11-30.

| Thing | Found |
| :--- | :--- |
| Views | `NotificationsView` lists Emails and WhatsApp. `ChannelView` got the channel from the router (`Email`, `WhatsApp`) but ignored it and used the mock, saving on every switch |
| Email today | Three standard Notifications exist. Only `Payment Received - Thank You` (frappe_paystack spec 001) is a customer message. It would ask for kind `invoices` on channel `Email` |
| WhatsApp today | `frappe_whatsapp` is installed. No customer message uses it. n8n is not referenced in any app |
| Doctype | Listed in `specs/data-model.md`. No doctype of that name existed |

### Notes

- The API takes `channel` in any case, so the router's `Email` and the doctype's `Email` both work. The frontend sends lower case.
- Frappe checks the `dict` annotation of `settings`, so a JSON body works and a text value is refused before our code. `test_api_guard` now passes `{}` for a dict argument.
- A save sends only the keys it names, so a partial save keeps the other switches.
- Playwright seeds a clean customer with `portal.tests.e2e_seed.clear_notification_settings`.
- Item 2 of the Home checklist (decision 5 of spec 005) reads this doctype: any row means a contact method was chosen. A row is also made by merely opening a channel, so spec 005 Phase 4 decides whether "saved" needs a `modified` check.
