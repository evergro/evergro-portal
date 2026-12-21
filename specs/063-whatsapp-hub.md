# WhatsApp Hub: chats, agents and the chatbot inside ERPNext (master spec)

Date: 2026-12-20
Status: **Draft.** Agreed with the owner in a grill-me session on 2026-12-20. Nothing is built. Building waits for the owner's go-ahead. The code lives in a new app, `evergro_whatsapp`; its phase specs are in `apps/evergro_whatsapp/specs/`. This file holds the decisions and the edge cases; the phase specs hold the build and check steps.

## Problem

WhatsApp is how Gauteng customers reach a lawn care company, but in our system a WhatsApp message is only a row in the `WhatsApp Message` list. Nobody is told a message arrived, nobody owns the reply, a new person does not become a Lead, the 24-hour rule of Meta is invisible, and the only chat screen we have is inside Frappe CRM, which the owner has retired from the customer journey (spec 062).

Phone numbers are stored in mixed formats (`27…`, `0…`, `+27…`), so FreePBX cannot always dial a number taken from ERPNext, and a WhatsApp number cannot always be matched to its Contact.

## Goal

1. Every WhatsApp conversation lives in ERPNext. Staff see it on a **WhatsApp** tab next to Calls on any record that has a mobile number (Lead, Customer, Contact, Supplier, Employee, Quotation, Sales Order, Sales Invoice and the others), and in a Helpdesk-style agent inbox at `/whatsapp`.
2. A new number becomes an ERPNext Lead at its first message. A chatbot asks three questions and sends the measuring link, the waitlist or a person. Existing customers get their next visit, pay link and plan links from the bot.
3. When a person is needed the chat enters a queue. An agent claims it, can transfer it, and ends it; the customer then gets a closing message with a rating, and the bot takes over again.
4. The screen always says whether free text is allowed (inside Meta's 24-hour window, with a countdown) or only templates.
5. Managers see everything and who did what; agents see only the chats they handled. SLA targets, alerts and an agent report keep replies fast.
6. Agents can work from their phones in an installable app that behaves like WhatsApp: one notification per chat, badge, ticks, typing, photos and voice notes.
7. Every phone number is stored as `+27…`, so FreePBX and WhatsApp match the same person.
8. Nothing new reads or writes Frappe CRM.

## Decisions

Owner decisions of 2026-12-20 unless marked **assumed**.

### Apps and boundaries

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where the code lives | A new app and repo `evergro_whatsapp`, private and proprietary licence, local only for now (GitHub later). It installs alone on top of `frappe`, `erpnext`, `frappe_whatsapp` and `frappe_whatsapp_chatbot`. It does not need `portal`, `freepbx` or `crm`; when `portal` is installed it uses portal links (pay, schedule, plan, offer) through one adapter |
| 2 | Upstream apps | `frappe_whatsapp` (installed, 1.0.12) and `frappe_whatsapp_chatbot` (shridarpatil, pinned to commit `e98a655`, 2026-03-30) are installed **unmodified**. No fork. Generic fixes go upstream as pull requests. `whatsapp_chat` (the pop-up) is not installed for now |
| 3 | CRM | CRM stays installed and `freepbx` keeps its CRM code for now (a later spec). The new app never imports, reads or writes CRM doctypes. CRM's `WhatsApp Message` hooks still run while CRM is installed (`crm.api.whatsapp.validate` rewrites `reference_doctype`/`reference_name` to a matching CRM Lead, Deal or Contact), so **the new app never relies on `reference_doctype` or `reference_name`**; it links a message to its chat with its own field |
| 4 | Spec layout | This master spec in `portal/specs`; one spec per phase in `evergro_whatsapp/specs/`, numbered from 001 |
| 5 | UI | A Frappe UI (Vue 3, `frappe-ui`) app at `/whatsapp`, Helpdesk-style, plus the same chat component in a Desk form tab. Every UI phase loads the `frappe-ui` and `frontend-design` skills first. Links go both ways (open the Customer in Desk, open the chat from the Customer), through Frappe's route helpers, never a hard-coded `/app` |

### Numbers

| # | Decision | Choice |
| :--- | :--- | :--- |
| 6 | Stored format | E.164 with the plus: `+27821234567`, on Contact phone rows, Lead `mobile_no`/`phone`/`whatsapp_no`, Customer `mobile_no`, Supplier and Employee mobile fields. One normaliser function; a validate hook on those doctypes; a patch converts existing rows, run first as a dry run whose list the owner reads |
| 7 | WhatsApp Message format | `frappe_whatsapp` stores Meta's digits without a plus (`27821234567`). We do not change that. Matching compares normalised numbers on both sides |
| 8 | FreePBX | A safety-net outbound rule that dials `+27…` as `0…`. Proposed in the phase spec with the exact change; **made only after the owner approves it**, because the PBX is production equipment |

### Chats, agents and the queue

| # | Decision | Choice |
| :--- | :--- | :--- |
| 9 | One chat | New doctype **WhatsApp Chat**: one stretch of conversation with one number on one WhatsApp Account, from the first message until it is closed. States: `Bot`, `Queued`, `With agent`, `Closed`. The next message after Closed starts a new chat. Named so it is not confused with the chatbot's own `WhatsApp Chatbot Session` (bot flow state) |
| 10 | Message link | Custom field `custom_whatsapp_chat` (Link) on `WhatsApp Message`, set for incoming and outgoing messages, including those sent by WhatsApp Notification, bulk messages and the bot |
| 11 | Bot on and off | The chatbot's own **WhatsApp Agent Transfer**: queued or with an agent = an Active transfer (the bot is silent); closed = Resumed |
| 12 | Agents and managers | New doctype **WhatsApp Agent** (one per user): Type `Agent` or `Manager`, Active/Away, chat limit, hide previews. Backed by two roles, `WhatsApp Agent` and `WhatsApp Manager` |
| 13 | Who sees what | Managers: every chat and message ever. Agents: only chats they were assigned at some point, including the bot's messages in those chats, never the same person's older chats. Enforced on the server (`permission_query_conditions` and `has_permission` on WhatsApp Chat and WhatsApp Message), not only hidden in the UI |
| 14 | Queue | A pull queue. Any active agent claims a queued chat. Claim, transfer to another agent and back to queue are standard Frappe assignments (ToDo, Assign To), so Desk's own "assigned to me" filters work. Unclaimed 5 minutes in office hours: managers alerted. A claimed chat with no agent reply for 15 minutes goes back to the queue |
| 15 | Reuse | Labels are standard Tags, internal notes are Comments with @mentions, history is the Version log plus the chat's event table, bell alerts are Notification Log. Only the chat state, the 24-hour timer, quick replies and the agent doctype are ours |
| 16 | Event log | Child table on the chat: bot started, lead made, queued (why), claimed, transferred (from, to), note added, template sent, retry, label changed, closing message, rating, closed (by whom or by idle). Each row has the time and the user. The tab draws these between the messages |
| 17 | Suppliers and staff | A number that matches a Supplier or Employee gets no bot reply, no Lead and no queue. Their numbers are kept in the chatbot's own **Excluded Numbers** table (synced on save). Their messages show on the record's tab and in a managers-only "Suppliers and staff" view with an unread count |
| 18 | Office hours | One owner: the ERPNext Service Level Agreement's working hours and Holiday List (decision 31). Monday to Friday 08:00 to 17:00 and Saturday 09:00 to 14:00 (owner, 2026-12-20). The chatbot's own business-hours switch stays off, so the bot answers at any hour |

### The bot

| # | Decision | Choice |
| :--- | :--- | :--- |
| 19 | Language | English only. A message the bot cannot match, a voice note, a sticker or a non-English message goes to the queue ("Let me get a team member"), or, out of hours, the bot says when the team will reply |
| 20 | New number | An ERPNext Lead at the first message: source `WhatsApp`, first name from the WhatsApp profile name, tag `Unqualified` until name and suburb are given. Reuses the portal's Lead finder when `portal` is installed, else ERPNext's own duplicate rules |
| 21 | New enquiry script | Three questions: name, suburb or street, service (weekly lawn care, once-off clean-up, something else). Open zone: the `/offer` link to measure and see the price. Not open: the waitlist (spec 061). Something else: the queue |
| 22 | Prices | The bot never says a price. It sends the measuring link. Agents may quote by hand |
| 23 | Not offered | Tree felling, pruning, irrigation, pest control, paving, fencing, design, vegetable gardens: a polite decline, what we do instead, and the offer of a person. Tag `Out of scope` so demand can be counted |
| 24 | Commercial | Business, estate, complex, church, school, body corporate: no offer link (the SOP needs a site walk). Collect name, site address and contact person, tag `Commercial`, queue to managers only |
| 25 | Existing customers | The bot gives, from the customer's own records only: next visit date, pay link or latest invoice, skip or reschedule link, pause, change plan or cancel link. It never changes anything itself. Cancel words also alert a manager |
| 26 | Escalation | Straight to the front of the queue and an alert to managers, with a tag and Issue Priority `Urgent`: damage, injury or complaint (managers only, per SOP); missed visit; cancel or leaving; payment dispute ("I already paid", where the bot sends no pay link) |
| 27 | Privacy | An unknown number that claims an existing account gets nothing about that account. It is treated as a new enquiry and queued so a person verifies it; the agent can then add the number to the Contact |
| 28 | Accepting | "YES" to a quote or offer is never an acceptance. The bot sends the `/quote` link and tells the agent |
| 29 | Spam | A manager can mark a chat Spam: it closes, the Lead is set to Do Not Contact and the number joins the bot's Excluded Numbers |

### Ending, SLA, alerts

| # | Decision | Choice |
| :--- | :--- | :--- |
| 30 | End chat | The agent presses End chat: a thank-you with the agent's first name, then three buttons (Great, OK, Poor). The score is saved on the chat; Poor alerts managers. The bot resumes. A chat with no customer message for 24 hours closes itself and sends the closing text without buttons while the window is still open |
| 31 | SLA | ERPNext's **Service Level Agreement** on WhatsApp Chat (document type WhatsApp Chat, priorities from Issue Priority, working hours, Holiday List, pause on status). Start values: first reply 5 minutes, resolve 4 hours, clock inside office hours only. ERPNext adds its SLA fields to WhatsApp Chat and the app ships them as fixtures (owner, 2026-12-21). We set `first_responded_on` on the first agent message (ERPNext does it from email for Issues only) and add a warning at 80% of a target, because ERPNext's breach job is too coarse for 5 minutes |
| 32 | Alerts | Live updates and an optional sound in `/whatsapp`; Web Push when the app is closed; the Desk bell and a daily email summary for managers; an escalation that repeats every 10 minutes to every manager until the chat is claimed |
| 33 | Accountability | Every action is stamped with its user in the chat's event log. Managers get an **Agent Activity** report: chats handled, first-reply and resolution times, SLA met or missed, ratings, by agent and by day |

### Inbox and chat page

| # | Decision | Choice |
| :--- | :--- | :--- |
| 34 | Inbox views | Helpdesk-style list with tabs (Mine, Queue, All, Urgent, Suppliers and staff, Closed), filters, sort, group by, search and saved views per person; a board by state (drag to claim or transfer; managers to anyone); coloured labels. Teams and assignment rules are out of scope |
| 35 | Agent tools | Quick replies typed with `/` that fill variables (`{first_name}`, `{next_visit}`, `{pay_link}`); internal notes with @mentions; a customer sidebar (party, plan, next visit, open invoices and quotes, each opening its record); actions (send pay link, create quotation, site-visit ToDo, make or link a Lead, add this number to a Contact, reschedule a visit through the portal's own services when `portal` is installed) |
| 36 | 24-hour window | The header shows **Free chat open, 17h 42m left** (amber under 2 hours) or **Templates only**. Outside the window the text box is replaced by a template picker. Only the customer's messages open the window; our template and notification messages show in the thread but do not |
| 37 | Tab rule | The tab shows when the record has at least one mobile number not marked **Not on WhatsApp**. A number gets that mark when a send fails with Meta error 131026 and loses it when that person messages us; a manager can also set it. A number with no history shows "Start chat with a template" |
| 38 | Switcher | One chat thread per number. A record that links several people (a Customer's Contacts) or a person with two numbers shows a switcher at the top: each person and number, last message time and unread count. Starts on the newest. A number shared by two records shows the same chat on both |
| 39 | WhatsApp feel | Bubbles, sent/delivered/read ticks, day dividers, unread divider, reply-to quoting, emoji; typing indicator for fellow agents; the customer's message marked read on Meta when the agent opens it; send photos and documents; record and send voice notes (the server converts to OGG/Opus with `ffmpeg`, a new package in the Docker image) |
| 40 | Failed send | Red **Failed: reason** under the message, the agent is told, a **Retry** button next to it. Never retried automatically. Retry outside the window asks for a template |

### Phone app

| # | Decision | Choice |
| :--- | :--- | :--- |
| 41 | Installable | The same `/whatsapp` page is responsive (checked at 414 px in WebKit) and installable, with its own manifest, icon and service worker scoped to `/whatsapp` |
| 42 | Push | Our own Web Push with **its own VAPID key pair** in a Password field of WhatsApp Hub Settings, made once by a patch, and its own subscription doctype. It does not use the portal's keys, so it works without `portal` |
| 43 | Notifications | One notification per chat, replaced as messages arrive; tap opens the chat at the first unread; app-icon badge with the unread count; Claim and Open buttons (Android and desktop; iPhone opens the chat); different sounds for queued, reply, mention and breach. Content: name and a short preview; each agent can hide previews, and managers can force them off for everyone |
| 44 | Devices | A device list per agent (in Hub Settings and on their profile); a manager can revoke one or all, which removes the push subscription and ends that session. 30-day session for the app. Deactivating the WhatsApp Agent removes access at once |

### Opt-out, retention, settings

| # | Decision | Choice |
| :--- | :--- | :--- |
| 45 | STOP | STOP, unsubscribe or "no more messages" turns off **promotion** WhatsApps for that number: Marketing-category templates and bulk messages are blocked. Visit, invoice and payment messages still go, and the reply says so. START turns promotions back on. When `portal` is installed, its notification settings are updated too |
| 46 | Retention | Message text 3 years, media 12 months (then a "media removed" line). Photos attached to a Lead or quote stay on that record. A daily job; logs counts only |
| 47 | Settings | One single doctype **WhatsApp Hub Settings** with tabs owns every value (queue timers, SLA link, retention, push keys, quick-reply defaults, closing text, keywords for escalation). A managers-only Settings area in `/whatsapp` edits the same record and links to the chatbot flows, templates, accounts, SLA and agents in Desk |
| 48 | Defaults (**assumed**) | Webhooks are de-duplicated on Meta's message id; the bot replies at most 5 times a minute to one number (stops loops with other bots); new template names drafted (`chat_closing`, `chat_rating`, `agent_will_reply`), not submitted to Meta |

## Edge cases

Each row says what happens. The phase spec that builds it is in brackets.

| Situation | What happens |
| :--- | :--- |
| Two messages from a new number arrive in the same second | One chat and one Lead: the chat is found or made under a row lock on the number (004, 006) |
| Meta sends the same webhook twice | The second is ignored by message id (004) |
| A number matches a Customer and a Lead | Customer wins; the Lead is shown in the sidebar (006) |
| A number matches two Customers (a landlord, a spouse on two accounts) | The bot asks which property with list buttons (at most 3, else a person) before giving any account detail (006) |
| A number matches a Supplier and a Customer | Treated as the Customer (a supplier can also be a customer); managers see a "Also a supplier" note (006) |
| An Employee writes from a personal number | Silent bot, managers-only view (006) |
| The customer writes while the chat is Queued out of hours | Messages are saved; the bot does not repeat its out-of-hours reply more than once per chat (006) |
| An agent goes Away or logs out with open chats | Their chats go back to the queue after 15 minutes without a reply; managers can move them at once (005) |
| An agent is deactivated | Their open chats return to the queue at once, their push subscriptions are deleted (005, 009) |
| Two agents press Claim at the same moment | One wins (row lock); the other sees "Already claimed by Thandi" (005) |
| A manager reads a chat an agent owns | Allowed and logged; the manager can reply, which is stamped with the manager (005) |
| The 24-hour window closes while the agent is typing | Send is refused on the server with "Window closed, choose a template"; the typed text stays in the box (004) |
| A template is rejected or paused by Meta | The picker hides it; a send fails red with Meta's reason (004, 010) |
| The customer sends a location pin | Saved and shown as a map link; at the suburb question it is accepted as the address (006) |
| The customer sends a garden photo before a quote | Attached to the Lead; kept past the 12-month media rule because it is on the Lead (006, 011) |
| A voice note in a Bot chat | Queued to a person; agents can play it (004, 006) |
| A sticker, reaction or emoji only | Saved; a reaction shows on the message it reacts to; no bot reply (004) |
| "Will you come in the rain?" | A keyword reply: staff reschedule when weather stops work and the customer gets the new date and why (spec 061); the bot does not promise a date (006) |
| "Gate code changed", "dog is out" | Queued with tag `Access`; the agent updates the property's access notes; the bot never writes to a property (006) |
| "You didn't come today" | Escalated (decision 26); the agent sees the last Service Visit in the sidebar (006, 010) |
| "I already paid" | Escalated, tag `Billing`, no pay link (006) |
| "Cancel" or "I'm switching to another company" | Bot sends the plan link and escalates with tag `Retention` (006) |
| Damage, injury, a dog bite, "you killed my plants" | Escalated to managers only, tag `Complaint`, priority Urgent (006) |
| Tree felling, irrigation, paving | Decline politely, tag `Out of scope` (006) |
| An estate manager or a school | Tag `Commercial`, managers only, no offer link (006) |
| "YES" after a quote | Quote link only, agent told (006) |
| A salesperson or wrong number | Stays an `Unqualified` Lead; a manager marks Spam (006, 007) |
| The customer replies STOP to a promotion | Promotions off for that number; service messages still go; START undoes it (011) |
| A customer changes number | The agent adds the new number to the Contact after verifying; the old number's chats stay on the Contact (010) |
| The number is not on WhatsApp | Send fails with 131026, the number is marked Not on WhatsApp, the tab hides if no other number remains (004) |
| The customer writes after the chat closed | A new chat starts with the bot (007) |
| A chat idles 24 hours with an agent | Closes itself; closing text without buttons while the window is open (007) |
| Our portal sends "visit tomorrow" while an agent is chatting | It appears in the same thread, marked as an automatic message; it does not open the window (004) |
| The chatbot app is uninstalled or disabled | Chats, queue and tabs still work; new numbers still become Leads; nothing answers automatically (005, 006) |
| Meta API is down | Sends fail red with the reason; nothing is retried by itself (004) |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `WhatsApp Message`, `WhatsApp Templates`, `WhatsApp Account`, `WhatsApp Notification` | `frappe_whatsapp` | Messages, templates, accounts, automatic messages | Custom field `custom_whatsapp_chat` (Link WhatsApp Chat): `reference_doctype`/`reference_name` are already used by notifications and rewritten by CRM |
| `WhatsApp Chatbot`, `WhatsApp Chatbot Flow`, `WhatsApp Keyword Reply`, `WhatsApp Agent Transfer`, `WhatsApp Excluded Number` | `frappe_whatsapp_chatbot` | Bot flows, keyword answers, bot on and off, silent numbers | Flows and keyword replies shipped as fixtures; dotted-path scripts call our answers |
| `WhatsApp Chat` | Ours | One conversation stretch | New: no standard doctype holds a conversation's state, owner and 24-hour window. `Issue` was considered: it is built for email, needs subject and raiser fields we do not have, and mixing WhatsApp chats into Issues would change the support module for other uses |
| `WhatsApp Chat Event` | Ours (child) | The event log | New: the Version log records field changes, not "claimed" or "transferred" in words |
| `WhatsApp Agent` | Ours | Agent or manager, status, limits, preferences | New: roles alone cannot hold Away, a chat limit or preview settings |
| `WhatsApp Quick Reply` | Ours | `/` replies with variables | New: `Email Template` was considered; it is HTML and subject-based and would show in the email composer |
| `WhatsApp Hub Settings` | Ours (single, tabs) | Every setting | New |
| `WhatsApp Push Subscription` | Ours | One row per agent browser | New: the portal's subscription doctype belongs to the portal and would make this app need it |
| `WhatsApp Number Status` | Ours | Per number: Not on WhatsApp, promotions off, last inbound | New: a number is not always on one Contact, and these facts belong to the number |
| `Lead`, `Contact`, `Customer`, `Supplier`, `Employee` | Standard | Parties matched by number | Validate hook for `+27`; no new field |
| `Service Level Agreement`, `Issue Priority`, `Holiday List` | Standard (ERPNext) | SLA, priority, office hours | One SLA record and the `Urgent`/`Normal` priorities shipped as fixtures |
| `ToDo`, `Tag`, `Comment`, `Notification Log` | Standard | Assignment, labels, notes, bell | None |
| `CRM Lead` and every CRM doctype | Frappe CRM | Not used | Never read or written |

## Data

Listed in full, with field types, in `evergro_whatsapp/specs/data-model.md` (draft). Patches: the phone number conversion (dry run first), the VAPID keys, the backfill that groups existing WhatsApp Messages into closed chats by number and a 24-hour gap. All patches are safe to run twice.

## Phases

Each phase is one spec in `apps/evergro_whatsapp/specs/`, a thin slice through doctype, API, UI and tests, checked on `evergro.local`. Build one at a time and stop after each, as the global rules say.

| Phase | Spec | What you can see at the end |
| :--- | :--- | :--- |
| 0 | `001-app-and-checks.md` | The empty app and the chatbot installed on dev; every assumption above checked; a list of today's phone formats |
| 1 | `002-phone-numbers-plus-27.md` | Every number stored as `+27…`; a dry-run list read by the owner; the FreePBX rule proposed |
| 2 | `003-chat-and-tab.md` | Tracer bullet: an incoming message makes a WhatsApp Chat; the tab on Contact, Customer and Lead shows the thread, the switcher and the 24-hour banner; an agent sends text or a template from Desk |
| 3 | `004-agent-inbox.md` | `/whatsapp` inbox and chat page in Frappe UI with ticks, failed sends and Retry, live updates |
| 4 | `005-agents-and-queue.md` | Agents and managers, claim, transfer, back to queue, permissions, notes, tags, board, event log |
| 5 | `006-bot-and-leads.md` | Lead at the first message, the three-question script, customer answers, escalation, suppliers silent |
| 6 | `007-ending-and-idle.md` | End chat, closing message and rating, 24-hour idle close, spam |
| 7 | `008-sla-alerts-and-report.md` | ERPNext SLA on chats, 80% warnings, manager escalation, bell and digest, Agent Activity report |
| 8 | `009-phone-app-and-push.md` | Installable app, own VAPID keys, one notification per chat, badge, actions, sounds, devices, 30-day session |
| 9 | `010-agent-tools.md` | Quick replies, sidebar, actions from the chat, photos and documents, voice notes, typing and read receipts |
| 10 | `011-opt-out-retention-settings.md` | STOP and START, retention job, the Settings area, backfill of old messages |

## Tests

- Unit and integration tests in `evergro_whatsapp` (`IntegrationTestCase`), one test file per service. Incoming messages are simulated by inserting `WhatsApp Message` rows of type Incoming and by posting a recorded webhook payload, because the dev site receives no Meta webhooks.
- Permission tests: an agent cannot read another agent's chat through `/api/resource`, `frappe.client` or the app's own API.
- Playwright: the inbox, claim and transfer, the tab and switcher, the template picker outside the window, the phone layout at 414 px in WebKit.
- One real round trip on the Meta test number per phase that sends, by hand, with the owner's phone.

## Out of scope

- The pop-up chat window (`whatsapp_chat`).
- Teams and assignment rules.
- AI answers from the chatbot (its AI switch stays off).
- Languages other than English.
- Uninstalling CRM and removing `freepbx`'s CRM code (a later spec, after the owner checks the CRM Lead count on production).
- Registering the business number with Meta and submitting templates (owner, order item 17e).
- WhatsApp voice calls (the roadmap keeps calls on FreePBX).

## Open questions

1. Which staff users are the first agents and managers? (Needed in phase 4.)
2. Answered 2026-12-20: Saturday 09:00 to 14:00 counts as office hours.
3. CRM's own `WhatsApp Message` hooks also send CRM notifications to users assigned to a CRM Lead. Leave them, or switch CRM's WhatsApp off in its settings while CRM stays installed? Phase 0 checks what switching it off does.
4. The exact wording of the bot's messages and the closing text: drafted in phase 5 and 6 for the owner to edit in Desk.

## Progress

- 2026-12-20: Grill-me session with the owner; spec written. The chatbot's code was read at commit `e98a655`: it answers synchronously in `WhatsApp Message.after_insert`, skips numbers in its Excluded Numbers and numbers with an Active Agent Transfer, ignores media, and runs keyword scripts as Server Scripts or dotted paths. ERPNext's Service Level Agreement works on any non-core doctype with a `status` field and adds its own fields to it.
