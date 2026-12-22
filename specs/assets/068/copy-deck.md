# Copy deck: customer emails and WhatsApp messages (spec 068)

Written 2026-12-22. Words only. Quote follow-ups are on days 1, 3 and 7 (owner, latest decision; it replaces "3, 7 and 14" in the spec).

## How to read this deck

- **Blocks**: Paragraph, Summary box (label | value), Numbered steps, Panel (own heading, text, optional second button), Main button, Help line. Text between backticks or in a code block is exact.
- The header, the sender's card and the footer come from the shell. No sign-off is written here, and none must be added.
- Email text is plain ASCII: straight quotes, no dashes, no emoji (a test checks this).
- **Main button** is `get_button(label, url)`, once per email. **Second button** (inside a Panel) needs its own function, so the "one `get_button(` per email" test still holds. This deck calls it `get_secondary_button(label, url)`.
- A summary row whose value is empty is left out, label and all.
- `[NEW VARIABLE: ...]` marks a value no record can read today. Everything else exists: `frappe.db.get_value` and `get_single_value` work inside a Notification.
- **Preheader** is hidden preview text. It is a new part of the shell. Every one is under 90 characters when filled in.

First name, used as `{{ first }}` everywhere below:

| Record is about | Line at the top of the record |
| :--- | :--- |
| Notification Log | `{% set first = get_first_name(frappe.db.get_value("User", doc.for_user, "first_name")) %}` |
| Quotation | `{% set first = get_first_name(doc.customer_name or doc.party_name) %}` |
| Sales Order | `{% set first = get_first_name(doc.customer_name) %}` |
| Lead, User | `{% set first = get_first_name(doc.first_name) %}` |
| Send by hand, Quotation | `{% set first = get_first_name(customer_name or party_name) %}` |
| Send by hand, Sales Invoice | `{% set first = get_first_name(customer_name) %}` |
| Send by hand, Payment Entry | `{% set first = get_first_name(party_name) %}` |

---

# Part A: emails

## A1. Joining and logging in

### Portal Invite (Email Template)

- **Subject**: `Evergro Landscapers: your portal is ready`
- **Preheader**: `Choose a password and see your visits, invoices and details in one place.`
- **Headline**: `Your portal is ready`

1. Paragraph: `Hi {{ first_name }},`
2. Paragraph: `Your Evergro Landscapers portal is ready. In it you can see when the crew is coming and what they did, pay your invoices and keep your details up to date, without phoning us.`
3. Numbered steps:
   1. `Press the button and choose a password.`
   2. `Log in with this email address and your new password.`
   3. `Have a look around, and reply to this email if anything looks wrong.`
4. Main button: `Set my password` to `{{ link }}`
5. Help line: `If the button does not work, copy this link into your browser: {{ link }}`
6. Help line: `The link works for a limited time. If it has run out, reply to this email and we will send a new one.`

No card step, and `card_url` is no longer used. The invite says nothing about a card, because the login lock does not cover invited customers today (Part C item 1). If the lock is extended to them, step 3 can become `Your portal shows you if there is anything left to finish.`

### Welcome (Email Template)

- **Subject**: `Welcome to Evergro Landscapers` (keep it exactly, with no variables: `is_welcome_due` compares this stored subject with past emails, so any change would welcome people twice)
- **Preheader**: `Your first visit, your portal and how paying works.`
- **Headline**: `Welcome to Evergro Landscapers`

1. Paragraph: `Hi {{ first_name }},`
2. Paragraph: `Thank you for choosing us. We are glad to look after your {{ place }}. Here is everything you need to get going.`
3. Summary box, heading `Your plan at a glance`:

   | Label | Value |
   | :--- | :--- |
   | First visit | `{{ first_visit_date or "We will message you the date" }}` |
   | Billing day | `{% if billing_day != "billing day" %}The {{ billing_day }}{% endif %}` |
   | Paid with | `Your saved card` |

   `[NEW VARIABLE: first_visit_date, from the existing get_first_visit_date(customer) in welcome_email.py, which is None when no visit is booked]`. It replaces `first_visit` in the email, and the WhatsApp keeps using the sentence.
4. Paragraph: `Your portal shows your visits, your invoices and your details. No password needed: on the login page press "Send me a login link" and we email you a link that logs you in.`
5. Main button: `Log in to my portal` to `{{ login_url }}`
6. Help line: `Prefer a password? <a href="{{ link }}">Set my password</a>.`
7. Panel, heading `How paying works`: `You pay for your plan in advance{% if billing_day != "billing day" %}, on the {{ billing_day }}{% endif %}, from the card you saved. We send you an invoice each time, and you can change your card in your portal.`
8. Panel, heading `Tell a friend`. Shown only with `{% if place == "yard" and referral_percent %}`, because the reward is for homes, not businesses:
   - Text: `Your friend's first cut is free, unless their lawn needs a clean-up first. You get {{ referral_percent }}% off your standard visits for each friend who has a running plan and has paid an invoice, up to {{ referral_cap }}%. The discount stops while a friend has an overdue invoice and comes back when they pay. Add-ons are not discounted.`
   - Text: `Your link: {{ referral_link }}`
   - Second button: `Share on WhatsApp` to `https://wa.me/?text={{ ("I use Evergro Landscapers for my lawn. With my link your first cut is free, unless your lawn needs a clean-up first: " ~ referral_link) | urlencode }}`
   - `[NEW VARIABLE: referral_cap, from Evergro Portal Settings.referral_percent_cap as a whole number]`
9. Help line: `Need anything, or want to stop your plan? Reply to this email, or call or WhatsApp us{% if get_support_phone() %} on {{ get_support_phone() }}{% endif %}. We will take care of it.`

The security line is left out. A welcome reports no change, so "If this wasn't you" has nothing to point at.

**How it reads with no visit booked**: the first row says "We will message you the date". Nothing else changes.

### Reset your password (Email Template)

- **Subject**: `Evergro Landscapers: reset your portal password`
- **Preheader**: `Choose a new password. If you did not ask for this, ignore this email.`
- **Headline**: `Choose a new password`

1. Paragraph: `Hi {{ first_name }},`
2. Paragraph: `Someone asked to reset the password for your Evergro portal. If it was you, press the button and choose a new one.`
3. Main button: `Choose a new password` to `{{ link }}`
4. Help line: `The link works for a limited time.`
5. Help line: `If you did not ask, ignore this email. Your password stays the same.`

### Password Changed (Notification)

- **Subject**: `Evergro Landscapers: your portal password was changed, {{ get_date_text(frappe.utils.nowdate()) }}`
- **Preheader**: `If it was you, there is nothing to do.`
- **Headline**: `Your password was changed`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `The password for your Evergro portal was just changed. If it was you, there is nothing to do.`
3. Main button: `Open my portal` to `get_portal_link()`
4. Help line: `{{ get_security_line("sensitive") }}`

### New Login (Notification)

- **Subject**: `Evergro Landscapers: new login to your portal, {{ get_date_text(frappe.utils.nowdate()) }}`
- **Preheader**: `Was this you? If so, there is nothing to do.`
- **Headline**: `New login to your portal`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `Someone just logged in to your Evergro portal from a device we have not seen before.`
3. Summary box:

   | Label | Value |
   | :--- | :--- |
   | Device | `{{ doc.portal_device }}` |
   | Time | `{{ doc.portal_login_time }}` |
4. Paragraph: `If it was you, there is nothing to do. If it was not, reset your password now.`
5. Main button: `Reset my password` to `get_portal_link("/login?forgot=1")`
6. Help line: `{{ get_security_line("sensitive") }}`

### Security Line Sensitive (Email Template, wording fix)

Today it says "reset your password at" the portal address, which is not a reset page. New text:

`Wasn't you? <a href="{{ get_portal_link('/login?forgot=1') }}">Reset your password</a> now{% if support_phone %} and call us on {{ support_phone }}{% endif %} so we can secure your account.`

### Security Line Standard (Email Template, wording fix)

It also goes out when our own staff made the change (a new plan price, a new visit day), so it must read for both:

`If this wasn't you, or you did not expect it, change your password and contact us straight away.`

## A2. Quotes

Shared by every quote email:

- Address row: `{% if doc.shipping_address_name %}{{ frappe.db.get_value("Address", doc.shipping_address_name, "address_line1") }}{% endif %}`
- Extras: `{% set has_extras = doc.get("items") | selectattr("custom_is_optional") | list %}`, so we only mention extras on a quote that has some.

### Quote Sent (Notification, PDF attached)

- **Subject**: `Evergro Landscapers: your quote {{ doc.name }} for your {{ get_place_word(doc.customer_group) }}`
- **Preheader**: `{{ get_money(doc.grand_total) }}. Look through it and accept it on your phone, no login needed.`
- **Headline**: `Your quote is ready`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `Thank you for asking us to quote for your {{ get_place_word(doc.customer_group) }}. Here is what it comes to. The full quote is attached as a PDF.`
3. Summary box, heading `Your quote`:

   | Label | Value |
   | :--- | :--- |
   | Quote number | `{{ doc.name }}` |
   | Address | the address row above |
   | Quote total | `{{ get_money(doc.grand_total) }}` |
   | Valid until | `{% if doc.valid_till %}{{ get_date_text(doc.valid_till) }}{% endif %}` |
4. Main button: `View my quote` to `get_quote_link(doc.name)`
5. Numbered steps, heading `What happens next`. `[NEW VARIABLE: get_quote_kind(doc), a Jinja method that returns "plan", "upgrade" or "once"; it can reuse offer_subscription.is_package and quote_link.is_upgrade]`:

   When `plan`:
   1. `Open your quote and look through it. You do not need to log in.`
   2. `{% if has_extras %}Tick any extras you want, then accept{% else %}Accept{% endif %} it. There is nothing to pay on that day.`
   3. `We book your visits. If you are new to our portal, we email you a link to it, and that is where you add your card.`

   When `upgrade`:
   1. `Open your quote and look through it. You do not need to log in.`
   2. `{% if has_extras %}Tick any extras you want, then accept{% else %}Accept{% endif %} it. There is nothing to pay on that day.`
   3. `Your new plan starts with your next bill. Until then nothing changes.`

   When `once`:
   1. `Open your quote and look through it. You do not need to log in.`
   2. `{% if has_extras %}Tick any extras you want, then accept{% else %}Accept{% endif %} it.`
   3. `Pay online. The quote shows whether that is a deposit or the full amount.`
   4. `We contact you to agree the date.`

   If the helper is not built, use only steps 1 and 2 without "There is nothing to pay on that day.", then `Your quote shows you what comes next.`
6. Help line: `Questions, or want a different size or day? Reply to this email{% if get_support_phone() %}, or call or WhatsApp us on {{ get_support_phone() }}{% endif %}.`

### Quote Ready (send by hand) (Email Template)

The same email as Quote Sent. Differences:

- Values are flat: `name`, `grand_total`, `valid_till`, `customer_group`, `shipping_address_name`, `items`.
- **Subject**: `Evergro Landscapers: your quote {{ name }} for your {{ get_place_word(customer_group) }}`
- Paragraph 2 leaves out the PDF, because this one attaches nothing by itself: `Thank you for asking us to quote for your {{ get_place_word(customer_group) }}. Here is what it comes to.`
- The kind is `get_quote_kind(frappe.get_doc("Quotation", name))`.

### Quote follow-ups: shared lines

Keep the lines at the top that set `sender`, `first`, `place`, `i`, `l`, `me` and `my`. The three emails then have an "I" version (a person is known) and a "we" version from one text. The sender's card shows the same person, so no name is written at the bottom.

### Quote Follow-up Day 1 (Notification)

- **Subject**: `Evergro Landscapers: checking in on quote {{ doc.name }} for your {{ get_place_word(doc.customer_group) }}`
- **Preheader**: `Did your quote arrive safely? Is there anything to adjust?`
- **Headline**: `Did your quote arrive?`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `It's {{ sender.name }}{% if sender.isPerson %} from Evergro Landscapers{% endif %}. {{ i }} wanted to check in on the quote {{ l }} sent you on {{ get_date_text(doc.transaction_date) }} for your {{ place }}, and make sure it reached you.`
3. Paragraph: `It comes to {{ get_money(doc.grand_total) }}. You can look through it on your phone and accept it there, without logging in.`
4. Main button: `View my quote` to `get_quote_link(doc.name)`
5. Paragraph: `Is there anything {{ l }} can explain or adjust, like the plan or the day? Just reply to this email.`

| | How paragraph 2 reads |
| :--- | :--- |
| I | It's Ntando from Evergro Landscapers. I wanted to check in on the quote I sent you on Tuesday 15 December for your yard, and make sure it reached you. |
| We | It's the Evergro team. We wanted to check in on the quote we sent you on Tuesday 15 December for your yard, and make sure it reached you. |

### Quote Follow-up Day 3 (Notification)

- **Subject**: `Evergro Landscapers: anything to change on quote {{ doc.name }}?`
- **Preheader**: `A different plan, size or day? Just say so.`
- **Headline**: `Is the quote right for you?`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `It's {{ sender.name }} again. A quote does not always get it right the first time, so {{ l }} wanted to ask: is there anything you would change?`
3. Summary box, heading `Your quote`: `Quote number | {{ doc.name }}`, `Quote total | {{ get_money(doc.grand_total) }}`, `Valid until | {% if doc.valid_till %}{{ get_date_text(doc.valid_till) }}{% endif %}`
4. Main button: `View my quote` to `get_quote_link(doc.name)`
5. Panel, heading `Easy things to change`: `The plan, how often we come, the size of the area, the day, or the extras. Tell {{ me }} what would suit you better and {{ l }} will look at it for you.`
6. Help line: `Reply to this email{% if get_support_phone() %}, or call or WhatsApp {{ me }} on {{ get_support_phone() }}{% endif %}. If you are happy with it as it is, you can accept it from the button above.`

| | How the panel ends |
| :--- | :--- |
| I | Tell me what would suit you better and I will look at it for you. |
| We | Tell us what would suit you better and we will look at it for you. |

### Quote Follow-up Day 7 (Notification)

- **Subject**: `Evergro Landscapers: one last note about quote {{ doc.name }}`
- **Preheader**: `No pressure. Your quote is there if you want it.`
- **Headline**: `One last note`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `This is {{ my }} last note about your quote for your {{ place }}. {{ i }} do not want to fill up your inbox.`
3. Summary box: `Quote number | {{ doc.name }}`, `Quote total | {{ get_money(doc.grand_total) }}`, `Stays open until | {% if doc.valid_till %}{{ get_date_text(doc.valid_till) }}{% endif %}`
4. Paragraph: `If you would like us to look after your {{ place }}, you can accept it below. If the time is not right, that is completely fine.`
5. Main button: `View my quote` to `get_quote_link(doc.name)`
6. Paragraph: `Thank you for giving us the chance to quote. If you ever need a hand with your {{ place }}, just reply to this email.`

| | How paragraph 2 reads |
| :--- | :--- |
| I | This is my last note about your quote for your yard. I do not want to fill up your inbox. |
| We | This is our last note about your quote for your yard. We do not want to fill up your inbox. |

### Quote Follow-up (send by hand) (Email Template)

- **Subject**: `Evergro Landscapers: your quote {{ name }} for your {{ get_place_word(customer_group) }}`
- **Preheader**: `Is there anything to adjust? Just reply.`
- **Headline**: `Checking in on your quote`

Set the same helper lines as the follow-ups, with `{% set sender = get_quote_sender({"owner": owner}) %}`.

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `It's {{ sender.name }}{% if sender.isPerson %} from Evergro Landscapers{% endif %}. {{ i }} wanted to check in on your quote for your {{ get_place_word(customer_group) }}.`
3. Summary box: `Quote number | {{ name }}`, `Quote total | {{ get_money(grand_total) }}`, `Valid until | {% if valid_till %}{{ get_date_text(valid_till) }}{% endif %}`
4. Main button: `View my quote` to `get_quote_link(name)`
5. Paragraph: `You can accept it on your phone, without logging in. Is there anything {{ l }} can adjust, like the plan or the day? Just reply to this email.`

### Quote Accepted (Notification, PDF attached)

Only sent for a once-off quote (`quote_accept.make_sales_order`). It goes out at the moment of accepting, so the customer may not have paid yet.

- **Subject**: `Evergro Landscapers: quote {{ doc.name }} is accepted, thank you`
- **Preheader**: `Thank you. Here is what happens next.`
- **Headline**: `Thank you, your quote is accepted`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `Thank you for choosing Evergro Landscapers. We have your acceptance, and the quote is attached as a PDF for you to keep.`
3. Summary box: `Quote number | {{ doc.name }}`, `Address |` the address row, `Total you accepted | {{ get_money(order_total) }}`
   - Add at the top: `{% set order = frappe.db.get_value("Sales Order Item", {"prevdoc_docname": doc.name, "docstatus": 1}, "parent") %}` and `{% set order_total = frappe.db.get_value("Sales Order", order, "grand_total") if order else doc.grand_total %}`. This counts the extras they ticked and any Pre-pay discount. `doc.grand_total` does not.
4. Numbered steps, heading `What happens next`:
   1. `If you have not paid yet, open your quote and finish your payment there.`
   2. `We contact you to agree the date.`
   3. `The crew comes and does the work.`
5. Main button: `View my quote` to `get_quote_link(doc.name)`
6. Help line: `Is there a day that does not work for you? Reply to this email and tell us.`

### Pre-pay Discount Lapsed (Notification)

`{% set quote = doc.get('items')[0].prevdoc_docname %}`

- **Subject**: `Evergro Landscapers: your Pre-pay discount on quote {{ doc.get('items')[0].prevdoc_docname }} has lapsed`
- **Preheader**: `Your quote still stands. You can pay the full price.`
- **Headline**: `Your Pre-pay discount has lapsed`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `We have not received your Pre-pay payment, so the discount has come off. Your quote still stands, and you can pay the full price.`
3. Summary box: `Quote number | {{ quote }}`, `Full price | {{ get_money(doc.grand_total) }}`
4. Main button: `Pay the full price` to `get_quote_link(quote)`
5. Help line: `If you have already paid, thank you. Reply to this email and we will sort it out.`

## A3. Visits

### Visit Done (Notification)

`{% set day = get_date_text(frappe.db.get_value("Service Visit", doc.document_name, "scheduled_date")) %}`

- **Subject**: `Evergro Landscapers: your visit on {{ get_date_text(frappe.db.get_value("Service Visit", doc.document_name, "scheduled_date")) }} is done`
- **Preheader**: `See what the crew did.`
- **Headline**: `Your visit is done`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Main button: `See my visit` to `get_portal_link(doc.link)`
4. Panel, only when a review may be asked for, heading `Happy with the work?`: `A short Google review helps other people near you find us.` Second button: the one `get_review_ask(doc.for_user, doc.document_type, doc.document_name)` returns, `Rate us on Google`. It returns nothing when we may not ask, so store it first with `{% set review = ... %}` and show the panel only `{% if review %}`. Call it once only.
5. Help line: `Something not right? Reply to this email and tell us.`

### Visit Moved (Notification)

This record also carries "we moved it as you asked" and "sorry, we could not move it". So the headline and subject must fit all three. `doc.subject` is `Visit moved` or `Move request declined`.

- **Subject**: `Evergro Landscapers: about your visit on {{ get_date_text(frappe.db.get_value("Service Visit", doc.document_name, "scheduled_date")) }}`
- **Preheader**: `Please check the date of your visit.`
- **Headline**: `{{ doc.subject }}`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Summary box: `Your visit is on | {{ get_date_text(frappe.db.get_value("Service Visit", doc.document_name, "scheduled_date")) }}`
4. Main button: `See my visit` to `get_portal_link(doc.link)`
5. Help line: `Does the date not suit you? Reply to this email and we will help.`

### Visit Day Changed (Notification)

- **Subject**: `Evergro Landscapers: your visit day is changing, {{ get_date_text(doc.creation) }}`
- **Preheader**: `The crew comes on a new day of the week.`
- **Headline**: `Your visit day is changing`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `We are changing the crew's route, so your visits move to another day of the week.`
3. Paragraph: `{{ doc.email_content }}`
4. Paragraph: `Your visits up to then stay as they are.`
5. Main button: `See my visits` to `get_portal_link(doc.link)`
6. Help line: `Does the new day not work for you? Reply to this email and we will talk about it.`
7. Help line: `{{ get_security_line("standard") }}`

### Visit day change (Email Template)

Sent only while the Notification above is off.

- **Subject**: `Evergro Landscapers: your visit day is changing from {{ start_date }}`
- **Preheader**: `From {{ start_date }} the crew comes on {{ new_weekday }}s.`
- **Headline**: `Your visit day is changing`

1. Paragraph: `Hi {{ get_first_name(customer_name) }},`
2. Paragraph: `We are changing the crew's route, so your visits move to another day of the week.`
3. Summary box: `Address | {{ property }}`, `Now | {{ old_weekday }}s`, `New day | {{ new_weekday }}s`, `Starting | {{ start_date }}`
4. Paragraph: `Your visits up to then stay as they are.`
5. Main button: `See my visits` to `get_portal_link("/portal/schedule")`
6. Help line: `Does the new day not work for you? Reply to this email and we will talk about it.`

## A4. The plan

### Plan Changed (Notification)

- **Subject**: `Evergro Landscapers: your plan has changed, {{ get_date_text(doc.creation) }}`
- **Preheader**: `Your new plan and price. There is nothing you need to do.`
- **Headline**: `Your plan has changed`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Paragraph: `There is nothing you need to do.`
4. Main button: `See my plan` to `get_portal_link(doc.link)`
5. Help line: `Questions about the price? Reply to this email.`
6. Help line: `{{ get_security_line("standard") }}`

### Plan Paused (Notification)

At the top: `{% set plan = frappe.db.get_value("Subscription", doc.document_name, ["custom_paused_from", "custom_paused_until", "custom_service_address"], as_dict=True) or {} %}` and `{% set fee = frappe.db.get_single_value("Evergro Portal Settings", "pause_fee_per_month") %}`

- **Subject**: `Evergro Landscapers: your plan is paused, {{ get_date_text(doc.creation) }}`
- **Preheader**: `The dates of your pause and what you pay while it lasts.`
- **Headline**: `Your pause is booked`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `We have paused your plan as you asked. Here are the details.`
3. Summary box, heading `Your pause`:

   | Label | Value |
   | :--- | :--- |
   | Address | `{{ frappe.db.get_value("Address", plan.custom_service_address, "address_line1") }}` |
   | Paused from | `{{ get_date_text(plan.custom_paused_from) }}` |
   | Plan starts again | `{{ get_date_text(plan.custom_paused_until) }}` |
   | While it is paused | `{% if fee %}{{ get_money(fee) }} a month{% endif %}` |
4. Paragraph: `{% if fee %}The pause fee comes off on your usual billing day. {% endif %}We do not visit during the pause, and your visits start again by themselves.`
5. Main button: `See my plan` to `get_portal_link(doc.link)`
6. Help line: `{{ get_security_line("standard") }}`

If the box values cannot be read, use `{{ doc.email_content }}` in place of blocks 2 to 4. It holds the same facts.

### Plan Resume Reminder (Notification)

- **Subject**: `Evergro Landscapers: your plan restarts soon, {{ get_date_text(doc.creation) }}`
- **Preheader**: `Please check the date your visits start again.`
- **Headline**: `Your plan restarts soon`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Main button: `Confirm the date` to `get_portal_link(doc.link)`
4. Help line: `If we do not hear from you, your plan restarts on that date. Need another date? Reply to this email.`

### Plan Resumed (Notification)

- **Subject**: `Evergro Landscapers: your plan is running again, {{ get_date_text(doc.creation) }}`
- **Preheader**: `Your visits are back on.`
- **Headline**: `Your plan is running again`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Paragraph: `There is nothing you need to do.`
4. Main button: `See my plan` to `get_portal_link(doc.link)`
5. Help line: `{{ get_security_line("standard") }}`

### Billing Day Changed (Notification)

- **Subject**: `Evergro Landscapers: your billing day has changed, {{ get_date_text(doc.creation) }}`
- **Preheader**: `Your new billing day. There is nothing you need to do.`
- **Headline**: `Your billing day has changed`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Paragraph: `There is nothing you need to do.`
4. Main button: `See my billing day` to `get_portal_link(doc.link)`
5. Help line: `{{ get_security_line("standard") }}`

## A5. Money and cards

### Invoice Ready (send by hand) (Email Template)

- **Subject**: `Evergro Landscapers: invoice {{ name }} for your {{ get_place_word(customer_group) }}`
- **Preheader**: `{{ get_money(outstanding_amount) }}, due {{ get_date_text(due_date) }}.`
- **Headline**: `Your invoice is ready`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `Here is your invoice from Evergro Landscapers.`
3. Summary box: `Invoice number | {{ name }}`, `Amount to pay | {{ get_money(outstanding_amount) }}`, `Please pay by | {{ get_date_text(due_date) }}`
4. Main button: `Pay now` to `get_portal_link('/portal/account/payments/checkout?invoice=' ~ name)`
5. Help line: `If you have already paid, thank you, and please ignore this email.`
6. Help line: `Something on the invoice does not look right? Reply to this email.`

`outstanding_amount` replaces `grand_total`: it is what they still owe.

### Payment Received (send by hand) (Email Template)

- **Subject**: `Evergro Landscapers: we have your payment, receipt {{ name }}`
- **Preheader**: `Thank you. Your payment of {{ get_money(paid_amount) }} is in.`
- **Headline**: `Thank you, we have your payment`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `We have your payment. There is nothing more you need to do.`
3. Summary box, heading `Your receipt`:

   | Label | Value |
   | :--- | :--- |
   | Receipt number | `{{ name }}` |
   | Date | `{{ get_date_text(posting_date) }}` |
   | Paid for | `{{ references | selectattr("reference_doctype", "equalto", "Sales Invoice") | map(attribute="reference_name") | join(", ") }}` |
   | Amount received | `{{ get_money(paid_amount) }}` |
4. Main button: `See my payments` to `get_portal_link('/portal/account/payments/transactions')`
5. Help line: `Questions about this payment? Reply to this email.`

### Payment Failed (Notification)

`{% set invoice = frappe.db.get_value("Paystack Payment Log", doc.document_name, "linked_docname") %}`

- **Subject**: `Evergro Landscapers: card payment for invoice {{ frappe.db.get_value("Paystack Payment Log", doc.document_name, "linked_docname") or get_date_text(doc.creation) }} did not go through`
- **Preheader**: `You can pay now or add another card.`
- **Headline**: `Your card payment did not go through`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Main button: `Pay now` to `get_portal_link(doc.link)`
4. Panel, heading `Why this can happen`: `The card may have expired, or your bank may have stopped the payment. Paying with another card saves that card for next time.`
5. Help line: `If you have already paid, thank you, and please ignore this. If you need help, reply to this email.`

### Payment Failed (send by hand) (Email Template)

- **Subject**: `Evergro Landscapers: your card payment for invoice {{ name }} did not go through`
- **Preheader**: `You can pay now or add another card.`
- **Headline**: `Your card payment did not go through`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `We tried to charge your card and it was declined. Please pay now or add another card.`
3. Summary box: `Invoice number | {{ name }}`, `Amount to pay | {{ get_money(outstanding_amount) }}`
4. Main button: `Pay now` to `get_portal_link('/portal/account/payments/checkout?invoice=' ~ name)`
5. Panel: the same `Why this can happen` panel as above.
6. Help line: `If you have already paid, thank you, and please ignore this. If you need help, reply to this email.`

### Service Paused (Notification)

- **Subject**: `Evergro Landscapers: your visits are on hold, {{ get_date_text(doc.creation) }}`
- **Preheader**: `An invoice is overdue. Pay it and we put you back on the schedule.`
- **Headline**: `Your visits are on hold`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Paragraph: `Once it is paid, we put you back on the schedule.`
4. Main button: `Pay now` to `get_portal_link(doc.link)`
5. Help line: `If you have already paid, thank you, and please ignore this. If something is making it hard to pay, reply to this email and we will talk about it.`

### Service Paused (send by hand) (Email Template)

- **Subject**: `Evergro Landscapers: your visits are on hold, invoice {{ name }}`
- **Preheader**: `Pay invoice {{ name }} and we put you back on the schedule.`
- **Headline**: `Your visits are on hold`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `An invoice is overdue, so your visits are on hold until it is paid. Once it is paid, we put you back on the schedule.`
3. Summary box: `Invoice number | {{ name }}`, `Amount to pay | {{ get_money(outstanding_amount) }}`, `Was due on | {{ get_date_text(due_date) }}`
4. Main button: `Pay now` to `get_portal_link('/portal/account/payments/checkout?invoice=' ~ name)` (today it opens the list of past payments, which has no way to pay)
5. Help line: `If you have already paid, thank you, and please ignore this. If something is making it hard to pay, reply to this email and we will talk about it.`

### Card Saved (Notification)

- **Subject**: `Evergro Landscapers: your card is saved, {{ get_date_text(doc.creation) }}`
- **Preheader**: `You can change your card in your portal.`
- **Headline**: `Your card is saved`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Paragraph: `If you have a plan with us, this card pays it on your billing day. You can change the card any time in your portal.`
4. Main button: `See my card` to `get_portal_link(doc.link)`
5. Help line: `{{ get_security_line("sensitive") }}`

### Card Expiring (Notification)

- **Subject**: `Evergro Landscapers: your card is about to expire, {{ get_date_text(doc.creation) }}`
- **Preheader**: `Add a new card so your next payment goes through.`
- **Headline**: `Your card is about to expire`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Paragraph: `It takes about a minute. We make a small card check to save the new card, and it comes off your next invoice.`
4. Main button: `Update my card` to `get_portal_link(doc.link)`
5. Help line: `Already added a new card? Thank you, there is nothing to do.`

## A6. Referrals

### Referral Reward Earned (Notification)

- **Subject**: `Evergro Landscapers: your referral reward on invoice {{ doc.document_name or get_date_text(doc.creation) }}`
- **Preheader**: `Thank you for telling a friend about us.`
- **Headline**: `Your referral reward`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Paragraph: `Thank you for telling a friend about us. The discount is already on your invoice, so there is nothing to do.`
4. Main button: `See my referrals` to `get_portal_link(doc.link)`
5. Help line: `Know someone else who needs a hand with their yard? You can share your link from the same page.`

### Friend Started Paying (Notification)

- **Subject**: `Evergro Landscapers: your friend started paying, {{ get_date_text(doc.creation) }}`
- **Preheader**: `Your discount has been updated.`
- **Headline**: `Your friend is on board`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `{{ doc.email_content }}`
3. Paragraph: `Thank you for telling a friend about us. The discount is for your standard visits, and it stays while your friend keeps paying.`
4. Main button: `See my referrals` to `get_portal_link(doc.link)`

## A7. People who are not customers yet

### Enquiry Received (Notification)

- **Subject**: `Evergro Landscapers: we have your request, {{ get_date_text(frappe.utils.nowdate()) }}`
- **Preheader**: `Thank you. There is nothing you need to do now.`
- **Headline**: `We have your request`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `Thank you for getting in touch with Evergro Landscapers. Your request is with our team, and there is nothing you need to do now.`
3. Main button: `See our services` to `get_portal_link("/services")`
4. Help line: `Forgot something? Reply to this email and tell us.{% if get_support_phone() %} If it cannot wait, call us on {{ get_support_phone() }}.{% endif %}`

### Waitlist Joined (Notification)

- **Subject**: `Evergro Landscapers: you are on our waitlist, {{ get_date_text(frappe.utils.nowdate()) }}`
- **Preheader**: `We will tell you when we start in your area.`
- **Headline**: `You are on our waitlist`

1. Paragraph: `Hi {{ first }},`
2. Paragraph: `We do not cut lawns in {{ progress.suburb or "your area" }} yet, so we have put you on our waitlist. We will tell you when we start there.`
3. Summary box: `Your area | {{ progress.suburb }}`, `Neighbours so far | {{ progress.count }} of {{ progress.needed }}`
4. Paragraph: `When {{ progress.needed }} neighbours have joined, we look at opening the area. Do you know someone near you who would like us to come too?`
5. Main button: `Share with a neighbour` to `"https://wa.me/?text=" ~ (("I have asked Evergro Landscapers to come to our area. If you join the list too, it helps: " ~ get_referral_offer_link()) | urlencode)`
6. Help line: `Or copy this link and send it any way you like: {{ get_referral_offer_link() }}`

Today the button opens the offer page for the customer themselves. It shares nothing. The WhatsApp address above does the sharing.

### Area Opened (Email Template)

- **Subject**: `Evergro Landscapers: we now cut lawns in {{ suburb }}`
- **Preheader**: `You asked us to tell you. See your price in a minute.`
- **Headline**: `We now cut lawns in {{ suburb }}`

1. Paragraph: `Hi {{ first_name }},`
2. Paragraph: `Good news. You joined our waitlist, and we have now started in {{ suburb }}.`
3. Numbered steps:
   1. `Press the button to see your price. Your details are already filled in.`
   2. `Choose weekly or every two weeks.`
   3. `Sign up online when you are ready.`
4. Main button: `Get my price` to `{{ link }}`
5. Help line: `Do not want these emails? Reply "stop" and we will not send you offers again.`

### Evergro Campaign Offer (Email Template, design stays)

Only these words change:

| Where | Now | New |
| :--- | :--- | :--- |
| Subject | Evergro Landscapers: your first cut is on us | keep |
| Body | Sign up for weekly or every-two-weeks lawn care before 31 December and we cut your lawn the first time for free. | `Sign up for lawn care, weekly or every two weeks, before 31 December and we cut your lawn the first time for free, unless it needs a clean-up first.` |
| Everything else | | keep |

The clean-up exception is in the offer's terms and was missing here. The date is typed in by hand: change it or stop the campaign after 31 December. This design has its own header and footer, so check the shell does not add a second set. Its header is text, not the wordmark image the shell looks for.

---

# Part B: WhatsApp

## B0. Rules for all templates

- **Variables**: `{{1}}` is the first name (`custom_whatsapp_first_name`) and `{{2}}` is one ready sentence (`custom_whatsapp_text`). There is no `{{3}}` in the body any more.
- **URL button**: Meta takes a fixed address plus one value at the end. Set `https://<site>/{{1}}`, where the value is the link without the site and without the first slash. `[NEW VARIABLE: custom_whatsapp_button_path on Notification Log, made from custom_whatsapp_link]`. "Static" means the address never changes.
- **Standard footer**: `From your friendly neighbourhood landscapers`
- **Line breaks** are in the fixed text only.
- `{{2}}` keeps one sentence per kind. B2 lists each sentence and the few that must change.

## B1. The templates

### Welcome

- Template: `welcome`, category UTILITY
- Header (TEXT): `Welcome to Evergro Landscapers`
- Body:

```text
Hi {{1}},

Thank you for choosing us. We are glad to have you.

{{2}}

You can see your visits and invoices in your portal. No password needed: we email you a link to log in.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `Log in to my portal`, value: the path of `get_login_url(user.email)`

The owner also wants "tell a friend" in the welcome. It is in the email. In this WhatsApp it would turn the message into MARKETING, which costs more and which a customer can switch off, so it is left out until the owner decides. If the owner wants it: category MARKETING, footer `Reply STOP to stop these messages`, and a second URL button `Tell a friend` to `/portal/account/refer`.

### Quote Sent

- Template: `quote_sent`, category UTILITY
- Header (DOCUMENT): the quote PDF, file name `Quote <number>.pdf`
- Body:

```text
Hi {{1}},

Here is your quote from Evergro Landscapers.

{{2}}

You can look through it and accept it on your phone. You do not need to log in.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `View my quote`, value: the path of `get_quote_link(name)` with its key. Not `/portal/quotes/...`, which asks for a login.

### Visit Tomorrow

- Template: `visit_tomorrow`, category UTILITY
- Header (TEXT): `Your visit is tomorrow`
- Body:

```text
Hi {{1}},

This is a reminder from Evergro Landscapers.

{{2}}

Need to skip this one? You can do it from the button below.

See you then.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `See or skip my visit`

### Visit Done

- Template: `visit_done`, category UTILITY
- Header (TEXT): `Your visit is done`
- Body:

```text
Hi {{1}},

The crew has been.

{{2}}

If something is not right, reply here and tell us. Thank you.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `See my visit`

### Visit Done, with the review question

Today the Google link is glued onto `{{2}}`. A link belongs in a button, and a template cannot have a button that is only sometimes there. So this is a second template, used only when `get_review_link` returns a link.

- Template: `visit_done_review`, category MARKETING
- Header (TEXT): `Your visit is done`
- Body:

```text
Hi {{1}},

The crew has been.

{{2}}

Happy with the work? A short Google review helps other people near you find us. Thank you.
```

- Footer: `Reply STOP to stop these messages`
- Button: URL `See my visit`
- Button: URL `Rate us on Google` (Static, the review address)

### Visit Moved

It also carries "we could not move your visit", so the fixed words stay neutral.

- Template: `visit_moved`, category UTILITY
- Header (TEXT): `About your visit`
- Body:

```text
Hi {{1}},

A quick note about your visit.

{{2}}

If the date does not suit you, reply here and we will help. Thank you.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `See my visit`

### Visit Skipped

It also carries "your plan has ended, so we have skipped your visits", so the intro cannot say "a visit".

- Template: `visit_skipped`, category UTILITY
- Header (TEXT): `About your visits`
- Body:

```text
Hi {{1}},

A quick note about your visits.

{{2}}

You can see what is coming up in your portal. Thank you.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `Open my portal`

### Invoice Issued

- Template: `payment_link`, category UTILITY
- Header (TEXT): `Your invoice is ready`
- Body:

```text
Hi {{1}},

Here is your latest invoice.

{{2}}

If you have already paid, thank you, and please ignore this.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `View or pay invoice`

### Payment Received

- Template: `payment_received`, category UTILITY
- Header (TEXT): `We have your payment`
- Body:

```text
Hi {{1}},

A quick note to say your payment is in.

{{2}}

There is nothing more you need to do.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `See my payments`

### Payment Failed

- Template: `payment_failed`, category UTILITY
- Header (TEXT): `Your card payment did not go through`
- Body:

```text
Hi {{1}},

We tried to charge your saved card.

{{2}}

If you have already paid, thank you, and please ignore this. If you need help, reply here.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `Pay now`

### Card Expiring

- Template: `card_expiring`, category UTILITY
- Header (TEXT): `Your card is about to expire`
- Body:

```text
Hi {{1}},

This is a reminder about your saved card.

{{2}}

It takes about a minute. Thank you.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `Update my card`

### Plan Changed

- Template: `plan_changed`, category UTILITY
- Header (TEXT): `Your plan has changed`
- Body:

```text
Hi {{1}},

Here is the change to your plan.

{{2}}

There is nothing you need to do. If you did not expect this, reply here and we will help.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `See my plan`

### Plan Paused

- Template: `plan_paused`, category UTILITY
- Header (TEXT): `Your pause is booked`
- Body:

```text
Hi {{1}},

Here are the details of your pause.

{{2}}

There is nothing you need to do. If you did not ask for this, reply here and we will help.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `See my plan`

### Plan Resume Reminder

- Template: `plan_resume_reminder`, category UTILITY
- Header (TEXT): `Your plan restarts soon`
- Body:

```text
Hi {{1}},

Your pause is almost over.

{{2}}

If we do not hear from you, your plan restarts on that date.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `Confirm the date`

### Waitlist Joined

The sentence asks the reader to tell a neighbour. That is promotion, so this moves from UTILITY to MARKETING.

- Template: `waitlist_joined`, category MARKETING
- Header (TEXT): `You are on our waitlist`
- Body:

```text
Hi {{1}},

Thank you for joining our waitlist.

{{2}}

Do you know a neighbour who would like us to come too? Send them this message or the link in the button.

We will message you when we start in your area.
```

- Footer: `Reply STOP to stop these messages`
- Button: URL `Open the link`

### Area Opened

- Template: `area_opened`, category MARKETING
- Header (TEXT): `Good news from Evergro Landscapers`
- Body:

```text
Hi {{1}},

You asked us to tell you when we start in your area.

{{2}}

Your details are already filled in, so it only takes a minute.
```

- Footer: `Reply STOP to stop these messages`
- Button: URL `Get my price`

### New Login

- Template: `security_new_device`, category UTILITY
- Header (TEXT): `New login to your portal`
- Body:

```text
Hi {{1}},

Someone just logged in to your Evergro portal from a new device.

{{2}}

If it was you, there is nothing to do.

If it was not, reset your password now and then call us.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `Reset my password` (Static, `/login?forgot=1`)

### Password Changed

- Template: `security_password_changed`, category UTILITY
- Header (TEXT): `Your password was changed`
- Body:

```text
Hi {{1}},

The password for your Evergro portal was just changed.

{{2}}

If it was you, there is nothing to do.

If it was not, reset your password now and then call us.
```

- Footer: `From your friendly neighbourhood landscapers`
- Button: URL `Reset my password` (Static, `/login?forgot=1`)

## B2. What `{{1}}` and `{{2}}` hold

`{{1}}` is always the first name, or `there`. Example: Thandi.

| Template | `{{2}}` today | `{{2}}` to use | Change? |
| :--- | :--- | :--- | :--- |
| `welcome` | {first visit}. Your plan is billed on the {billing day}. | `Your first visit is on Monday 4 January. Your plan is billed on the 15th.` | Leave the second sentence out when there is no billing day, else it says "billed on the billing day" |
| `quote_sent` | Quote {number} is ready. Accept it to start your plan. (or "to book the work") | the same | No |
| `visit_tomorrow` | Your visit is tomorrow, 07:00-12:00, at {address}. Please make sure the crew can get in. | `Your visit is tomorrow, between 07:00 and 12:00, at 14 Protea Road, Heidelberg. Please make sure the crew can get in.` | Optional, reads better in a sentence |
| `visit_done` and `visit_done_review` | {crew} finished at {time}. See the before and after photos. How did we do? Rate us on Google: {link} | `Sipho and Zanele finished at 09:10. See the before and after photos.` | Yes: drop the Google sentence and link |
| `visit_moved` | Sorry, we had to move your visit on {date} to {date}. Reason: {reason}. | `Sorry, we had to move your visit on Tuesday 22 December to Wednesday 23 December. Reason: rain.` | Reason in lower case, and leave it out when it is "Other" |
| `visit_moved` (as asked) | We have moved your visit as you asked. Your new date is {date}. | the same | No |
| `visit_moved` (declined) | Sorry, we could not move your visit. It stays on {date}. {reason} | the same | No |
| `visit_skipped` | Done. We have skipped your {date} visit. Your price does not change. | `We have skipped your Wednesday 23 December visit, as you asked. Your price does not change.` | Yes for WhatsApp, "Done." reads oddly after "Hi" |
| `visit_skipped` (plan ended) | Your plan at {address} has ended, so we have skipped your {n} visits from {date}. | the same | No |
| `payment_link`, no card | Invoice {number} for {amount} is ready. Please pay by {date}. | the same | No |
| `payment_link`, saved card | the same sentence as above | `Invoice IN-0042 for R1 267,40 is ready. We charge your saved card on Friday 1 January, so there is nothing to do.` | Yes, a new sentence. Use it when `customer_emails.is_collected_by_saved_card(invoice)` is true |
| `payment_received` | Thank you. We have your payment of {amount} for invoice {number}. | the same | No |
| `payment_failed` | Your card was declined for invoice {number} ({amount}). Please pay now or add another card. | the same | No |
| `card_expiring` | Your {card} expires at the end of {month}. Add a new card to avoid a failed payment. | the same | No |
| `plan_changed` | Your plan at {address} changes on {date}. It will be {price} a month, with {n} visits a month. (or: is now {price} a month, from your next invoice.) | the same | No |
| `plan_paused` | Your plan at {address} is paused from {date} until {date}. You pay {fee} a month while it is paused, on your usual billing day. Visits start again on {date}. | the same | No |
| `plan_resume_reminder` | Your plan at {address} restarts on {date}. Please confirm the date, or tell us if you need to change it. | the same | No |
| `waitlist_joined` | You are on our waiting list for {area}. {n} of {m} neighbours have joined. Tell a neighbour: we visit when {m} are on the list. | `We do not cut lawns in Auckland Park yet. So far 2 of 8 neighbours have joined, and when 8 have we look at opening the area.` | Yes. The old one promises that we come at 8, and nothing in the system does that |
| `area_opened` | Good news: we now visit {area}. Your price is ready. | `We now cut lawns in Auckland Park, and your price is ready.` | Yes, the header already says "good news" |
| `security_new_device` | A new device logged in to your account. Wasn't you? Reset your password now at {link} and call us on {phone}... | `It was on iPhone, Safari, on Tuesday 22 December, 09:12.` | Yes, it said everything twice and held a link. Values: `portal_device` and `portal_login_time` |
| `security_password_changed` | Your password was changed. Wasn't you? Reset your password now at {link}... | `This was on Tuesday 22 December, 09:12.` | Yes, same reason. Value: `get_time_text()` |

The address in the examples is made up.

## B3. Quote follow-ups, days 1, 3 and 7

Category MARKETING for all six. Meta treats a nudge to accept a price as marketing, whatever we call it. So they carry the stop line and go only to a number that has not switched promotions off. Each day has two templates, because the fixed words differ: one signed by a person ("I"), one by the team ("we"). Use the person version when `get_quote_sender(...).isPerson` is true.

The buttons are the same on all six:

| Order | Type | Label | What it does |
| :--- | :--- | :--- | :--- |
| 1 | QUICK_REPLY | `Change something` | Starts B4 |
| 2 | QUICK_REPLY | `Not now` | Starts B5 |
| 3 | URL | `View my quote` | `get_quote_link(name)`, path with key |

Meta wants quick replies next to each other, so the URL is last (or first), never between them.

### Day 1, from a person

- Template: `quote_follow_up_day_1`, category MARKETING
- Body:

```text
Hi {{1}}, it's {{2}} from Evergro Landscapers.

I just want to make sure the quote I sent on {{3}} for your {{4}} reached you.

Is there anything I can explain or change?
```

- Footer: `Reply STOP to stop these messages`
- Button: QUICK_REPLY `Change something`
- Button: QUICK_REPLY `Not now`
- Button: URL `View my quote`

| Variable | Is | Example |
| :--- | :--- | :--- |
| `{{1}}` | Customer's first name | Thandi |
| `{{2}}` | Sender's first name | Ntando |
| `{{3}}` | Day the quote was sent, `get_date_text(transaction_date)` | Tuesday 15 December |
| `{{4}}` | Place word, `get_place_word(customer_group)` | yard |

### Day 1, from the team

- Template: `quote_follow_up_day_1_team`, category MARKETING
- Body:

```text
Hi {{1}}, it's the Evergro Landscapers team.

We just want to make sure the quote we sent on {{2}} for your {{3}} reached you.

Is there anything we can explain or change?
```

- Footer: `Reply STOP to stop these messages`
- Button: QUICK_REPLY `Change something`
- Button: QUICK_REPLY `Not now`
- Button: URL `View my quote`

| Variable | Is | Example |
| :--- | :--- | :--- |
| `{{1}}` | Customer's first name | Thandi |
| `{{2}}` | Day the quote was sent | Tuesday 15 December |
| `{{3}}` | Place word | yard |

### Day 3, from a person

- Template: `quote_follow_up_day_3`, category MARKETING
- Body:

```text
Hi {{1}}, it's {{2}} from Evergro again.

Is your quote for *{{3}}* right for you? If you would like another plan, size or day, tell me and I will look at it.

If you are happy with it, you can accept it on your phone.
```

- Footer: `Reply STOP to stop these messages`
- Button: QUICK_REPLY `Change something`
- Button: QUICK_REPLY `Not now`
- Button: URL `View my quote`

| Variable | Is | Example |
| :--- | :--- | :--- |
| `{{1}}` | Customer's first name | Thandi |
| `{{2}}` | Sender's first name | Ntando |
| `{{3}}` | Quote total, `get_money(grand_total)` | R1 267,40 |

### Day 3, from the team

- Template: `quote_follow_up_day_3_team`, category MARKETING
- Body:

```text
Hi {{1}}, it's the Evergro team again.

Is your quote for *{{2}}* right for you? If you would like another plan, size or day, tell us and we will look at it.

If you are happy with it, you can accept it on your phone.
```

- Footer: `Reply STOP to stop these messages`
- Button: QUICK_REPLY `Change something`
- Button: QUICK_REPLY `Not now`
- Button: URL `View my quote`

| Variable | Is | Example |
| :--- | :--- | :--- |
| `{{1}}` | Customer's first name | Thandi |
| `{{2}}` | Quote total | R1 267,40 |

### Day 7, from a person

- Template: `quote_follow_up_day_7`, category MARKETING
- Body:

```text
Hi {{1}}, it's {{2}} from Evergro. This is my last message about your quote.

Quote {{3}} for your {{4}} stays open until {{5}}. If the time is not right, that is completely fine.

Thank you for giving us the chance.
```

- Footer: `Reply STOP to stop these messages`
- Button: QUICK_REPLY `Change something`
- Button: QUICK_REPLY `Not now`
- Button: URL `View my quote`

| Variable | Is | Example |
| :--- | :--- | :--- |
| `{{1}}` | Customer's first name | Thandi |
| `{{2}}` | Sender's first name | Ntando |
| `{{3}}` | Quote number | SAL-QTN-2026-00065 |
| `{{4}}` | Place word | yard |
| `{{5}}` | Valid until, `get_date_text(valid_till)`. With no date, send `you decide` | Thursday 14 January 2027 |

### Day 7, from the team

- Template: `quote_follow_up_day_7_team`, category MARKETING
- Body:

```text
Hi {{1}}, it's the Evergro team. This is our last message about your quote.

Quote {{2}} for your {{3}} stays open until {{4}}. If the time is not right, that is completely fine.

Thank you for giving us the chance.
```

- Footer: `Reply STOP to stop these messages`
- Button: QUICK_REPLY `Change something`
- Button: QUICK_REPLY `Not now`
- Button: URL `View my quote`

| Variable | Is | Example |
| :--- | :--- | :--- |
| `{{1}}` | Customer's first name | Thandi |
| `{{2}}` | Quote number | SAL-QTN-2026-00065 |
| `{{3}}` | Place word | yard |
| `{{4}}` | Valid until, or `you decide` | Thursday 14 January 2027 |

## B4. After "Change something"

These are normal messages inside the 24 hours after the customer's tap, so they need no Meta approval and variables may be anywhere. `{first}`, `{quote}` and so on are filled in by our code.

### 1. The message that opens the form

| | Text |
| :--- | :--- |
| I | `Of course, {first}. Tell me what you would like to change on quote {quote} and I will look at it.` |
| We | `Of course, {first}. Tell us what you would like to change on quote {quote} and we will look at it.` |

Footer: `It takes less than a minute`. Flow button: `Open the form`

### 2. The form (WhatsApp Flow, one screen)

- Flow name `quote_change_request`, category OTHER. Screen id `CHANGE_QUOTE`. Screen title: `Change my quote`
- The form is one Flow for everybody, so its words name neither "I" nor "we".

| Order | Field type | Field name | Text | Required |
| :--- | :--- | :--- | :--- | :--- |
| 1 | TextHeading | | `What would you like to change?` | |
| 2 | CheckboxGroup | `changes` | Label `Tick all that apply` | Yes, at least one |
| 3 | TextArea | `note` | Label `In your own words`. Helper text `For example: every two weeks instead of weekly.` At most 500 characters | No |
| 4 | RadioButtonsGroup | `contact` | Label `Best way to reach you` | Yes |
| 5 | Footer | | `Send my request` | |

Options of `changes`:

| id | Title | Description |
| :--- | :--- | :--- |
| `plan` | `The plan` | `Essential, Standard or Premium` |
| `frequency` | `How often we come` | `Weekly or every two weeks` |
| `size` | `The size` | `The area we quoted for` |
| `day` | `The day` | `The day of the week that suits you` |
| `extras` | `The extras` | `Add something or take it out` |
| `other` | `Something else` | `Tell us in your own words below` |

Options of `contact`:

| id | Title | Said back as `{contact way}` |
| :--- | :--- | :--- |
| `whatsapp` | `WhatsApp` | here on WhatsApp |
| `phone` | `Phone call` | by phone |
| `email` | `Email` | by email |

### 3. The thank-you

`{changes}` is the ticked titles in lower case, for example "the plan, the day".

| | Text |
| :--- | :--- |
| I | `Thank you, {first}. I have your request to change {changes} on quote {quote}. I will look at it and come back to you {contact way}.` |
| We | `Thank you, {first}. We have your request to change {changes} on quote {quote}. We will look at it and come back to you {contact way}.` |

When only "Something else" is ticked, leave out "to change {changes}": `Thank you, {first}. I have your request about quote {quote}. ...`

### 4. When the form cannot be used

| | Question |
| :--- | :--- |
| I | `Of course, {first}. What would you like to change on quote {quote}? For example the plan, how often we come, the size, the day or the extras. Type it here in one message and I will look at it.` |
| We | `Of course, {first}. What would you like to change on quote {quote}? For example the plan, how often we come, the size, the day or the extras. Type it here in one message and we will look at it.` |

| | Reply to their answer |
| :--- | :--- |
| I | `Thank you, {first}. I have your message about quote {quote}. I will look at it and come back to you here.` |
| We | `Thank you, {first}. We have your message about quote {quote}. We will look at it and come back to you here.` |

## B5. After "Not now"

### 1. The list message

| | Body |
| :--- | :--- |
| I | `No problem, {first}, and thank you for telling me. What is the main reason? It helps me quote better next time.` |
| We | `No problem, {first}, and thank you for telling us. What is the main reason? It helps us quote better next time.` |

List button: `Choose a reason`. Section title: `Main reason`

| Row title (stored, do not change) | Description |
| :--- | :--- |
| `Too expensive` | `It costs more than I want to spend` |
| `Found someone else` | `I have chosen another company` |
| `Not needed now` | `Maybe later` |
| `Wrong scope` | `The work on the quote is not what I need` |
| `Something else` | `None of these` |

Picking a reason declines the quote with that reason, which the system does today through `quote_decline.decline`. Until they pick one the quote stays open, but no more follow-ups go out.

### 2. The reply for each reason

| Reason | I | We |
| :--- | :--- | :--- |
| Too expensive | `Thank you for being honest, {first}. I have closed quote {quote} for now. A smaller plan, or a visit every two weeks, may suit you better. Would you like me to look at it?` | `Thank you for being honest, {first}. We have closed quote {quote} for now. A smaller plan, or a visit every two weeks, may suit you better. Would you like us to look at it?` |
| Found someone else | `Thank you for telling me, {first}. I have closed quote {quote}. I hope it goes well, and you are welcome to message me if you ever need us.` | `Thank you for telling us, {first}. We have closed quote {quote}. We hope it goes well, and you are welcome to message us if you ever need us.` |
| Not needed now | `That is fine, {first}. I have closed quote {quote}. When you are ready, send me a message here and I will help you.` | `That is fine, {first}. We have closed quote {quote}. When you are ready, send us a message here and we will help you.` |
| Wrong scope | `Sorry I did not get it right, {first}. I have closed quote {quote} for now. Would you like to tell me what you need, so that I can change it?` | `Sorry we did not get it right, {first}. We have closed quote {quote} for now. Would you like to tell us what you need, so that we can change it?` |
| Something else | `Thank you, {first}. I have closed quote {quote}. If you would like to tell me more, just type it here. I will read it.` | `Thank you, {first}. We have closed quote {quote}. If you would like to tell us more, just type it here. We will read it.` |

"Every two weeks" in the "Too expensive" reply is only for a plan quote. For a once-off quote use: `Leaving something out, or doing it in parts, may suit you better.`

**Buttons on "Too expensive" and "Wrong scope"** (quick replies): `Change my quote` and `No, thank you`

- `Change my quote` reopens the quote (`quote_decline.reopen`) and then starts B4 from message 1.
- `No, thank you` gets: I `Thank you for your time, {first}. You are welcome to message me any time.` We `Thank you for your time, {first}. You are welcome to message us any time.`

**On the other three**, add this sentence at the end when the quote is still valid: `If you change your mind, you can open it again from your quote link until {valid until}.`

### 3. Two cases that will happen

| When | I | We |
| :--- | :--- | :--- |
| They tap a button on a quote that is accepted or closed | `Hi {first}, quote {quote} is already accepted or closed. If you need something, just type it here and I will help.` | `Hi {first}, quote {quote} is already accepted or closed. If you need something, just type it here and we will help.` |
| They want a change but the quote has expired | `Quote {quote} has run out, {first}, but that is easy to fix. Tell me here what you need and I will make you a new one.` | `Quote {quote} has run out, {first}, but that is easy to fix. Tell us here what you need and we will make you a new one.` |

In the second case make the "change" ToDo too, or the promise is empty.

## B6. The ToDo staff see

The "I" text goes to the person who made the quote. The "we" text goes to the Quote follow-up agent when nobody made it.

**A change request** (always make one):

| | Text |
| :--- | :--- |
| I | `{customer} answered your WhatsApp and wants to change quote {quote}. To change: {changes}. In their words: "{note}". Reach them: {contact}. Change the quote, send it again and let them know. We told them you would come back to them.` |
| We | `{customer} answered our WhatsApp and wants to change quote {quote}. To change: {changes}. In their words: "{note}". Reach them: {contact}. This quote has no maker, so please take it. Change the quote, send it again and let them know. We told them we would come back to them.` |

Leave out `In their words` when the note is empty. When they typed instead of using the form, use `To change: see their message.` and `Reach them: on WhatsApp.`

**A decline with a reason** (information only, as a comment on the quote): `{customer} said not now to quote {quote} on WhatsApp. Reason: {reason}.`

**When they type more after "Something else"** (a ToDo, because we said we would read it):

| | Text |
| :--- | :--- |
| I | `{customer} said more about why your quote {quote} is not for them: "{note}". Please read it and answer if it needs an answer.` |
| We | `{customer} said more about why quote {quote} is not for them: "{note}". Please read it and answer if it needs an answer.` |

Do not start any of these with "Phone ": `get_assignee` skips every ToDo that begins with that word. Close the open "Phone ... about quote" ToDos of the same quote when the customer answers.

---

# Part C: what is wrong or untrue in the current texts

Paths are under `portal/` in the 068 worktree. "Records" is `records/notification.json` or `records/email_template.json`.

**Needs a decision or a code change**

1. **The login lock does not cover invited customers.** `services/sign_up_lock.py:3` says "Invited and existing customers never get it". Only an online sign-up is locked. After the card step leaves the invite, an invited customer is not asked for a card. The portal only offers it on the Payments page.
2. **"Visits on hold" is not automatic.** `services/billing_events.py:187` tells the customer that visits are on hold. The system only puts a tag on the Customer (`frappe_paystack/utils/service_pause.py:5` says no app reads it yet). The visits stay on the schedule until staff act. The same goes for "we put you back on the schedule": the tag comes off at the next daily run.
3. **"Please pay by" goes to people whose card we charge.** `services/notification_events.py:103` says it to everyone. With a saved card and automatic charging on, we charge the card on the due date ourselves, so a customer could pay twice. The sentence in B2 fixes it.
4. **The WhatsApp quote link asks for a login.** `services/billing_events.py:43` links to `/portal/quotes/...`, while the template says "You do not need to log in" (`services/message_whatsapp.py:43`).
5. **The second message of a kind is never sent on WhatsApp.** `services/message_whatsapp.py:206` allows one per kind and record for ever. A customer who pauses again next year, or changes plan twice, gets the email but no WhatsApp, because the record is the same Subscription.
6. **The security WhatsApps say "reset your password here" but open the portal.** `services/login_security.py:140` sends `get_portal_link()`. It must be `/login?forgot=1`. The text also says the same thing twice and holds a second link (lines 133 and 163).
7. **The waitlist promises a number.** "We visit when 8 are on the list" (`services/lead_messages.py:52`) and "We open a new area when 8 neighbours join" (Records, Waitlist Joined). The number is only shown, and opening an area is a decision by staff.
8. **"Your first visit within one working day" and "We will contact you to agree the date"** (`frontend/src/features/quote/QuoteOutcome.vue:22` and Records, Quote Accepted). I found no reminder or ToDo in the accept code (`services/quote_accept.py:123`) that makes anybody do it.

**Wrong or misleading words, fixed in this deck**

9. **Welcome says "You pay monthly"** (Records, Welcome). A customer can also Pre-pay for a year.
10. **Welcome's reward rules are incomplete** (Records, Welcome). The discount is only for standard visits, has a maximum, starts after the friend's first paid invoice, and is not for businesses (`services/referrals.py:175`). Also, `services/welcome_email.py:54` reads the percent from the settings, but a friend who joins through a running referral Campaign gets that Campaign's percent.
11. **"First cut free" depends on a running referral Campaign.** Without one, the link opens the standard page (`services/referral_signup.py:100`). Check that the Campaign is running before the welcome goes out.
12. **"We send you a reminder the evening before"** (Records, Welcome). There is no reminder email, and the WhatsApp is off, so today it is only in the portal. Left out of the new welcome.
13. **"on the billing day"** (`services/welcome_email.py:71` with line 132): a customer with no billing day reads "Your plan is billed on the billing day". The new email leaves the day out in that case.
14. **The "visit moved" words also go out when we say no** (`services/visit_changes.py:285` with `services/message_whatsapp.py:58`): "there is a change to your visit" when nothing changed.
15. **"We have skipped a visit for you" also goes out when a plan ends** (`services/plan_end.py`, `send_plan_ended`, uses the kind Visit Skipped).
16. **"Reason: Other."** A visit moved with that reason tells the customer nothing (`services/visit_changes.py:38` and `:239`).
17. **"Today's visit is done"** (`services/message_whatsapp.py:53`) is wrong when the crew closes the visit the next day.
18. **"If this wasn't you"** goes out when our own staff changed the plan or the day (Records, Security Line Standard).
19. **The sensitive security line sends people to the portal, not to a reset page** (Records, Security Line Sensitive).
20. **Service Paused (send by hand): "Pay now" opens the list of past payments** (Records), where you cannot pay.
21. **"Tick any extras"** is on every quote email, also for a quote with no extras (Records, Quote Sent, Quote Follow-up Day 1, and both quote templates sent by hand).
22. **Quote Accepted shows the wrong total** when the customer ticked extras or chose Pre-pay (Records, Quote Accepted, uses `doc.grand_total` of the quote).
23. **"Share Evergro with a neighbour" shares nothing** (Records, Waitlist Joined). It opens the offer page for the reader.
24. **The Campaign Offer leaves out the clean-up exception** and has a typed end date, 31 December (Records).
25. **The visit day email writes "5 January 2027"** (`services/zone_change.py:130`), not "Tuesday 5 January". Use `get_visit_date_text`.
26. **The rendered sample the owner reviewed is not the real text in two places.** The waitlist WhatsApp and "We charge your saved card on 1 January" are not sentences the code sends.

**For the developers**

- Tests to update with this wording: `tests/test_customer_messages.py` expects "Evergro Landscapers" inside every email body (it was in the sign-off), and `tests/test_voice.py` accepts only certain words as the subject's reference (`REFERENCES` needs `doc.document_name` and `linked_docname`).
- STOP is handled by `evergro_whatsapp` only (`chats/optout.py`). The portal has nothing for it, so without that app the stop line is an empty promise. The follow-ups must not be switched on without it, or the portal must learn STOP.
