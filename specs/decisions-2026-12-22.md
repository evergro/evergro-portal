# Decisions of 2026-12-22 (MVP build)

The owner said "build everything until the MVP, test all edge cases and how people use the app, fix and merge locally only", then left and asked for educated decisions. This page lists them. "Owner" means the owner said it. "Made for you" means it was decided from the specs and can be changed.

| # | Decision | By | Reason |
| :-- | :-- | :-- | :-- |
| 1 | The MVP is section 2 of the MVP plan of 2026-12-22, plus specs 068 to 071 | Owner, scope read from the plan | The plan is the only written definition |
| 2 | Quote follow-ups on days 1, 3 and 7, by email and WhatsApp | Owner | |
| 3 | Visits are held while an invoice is overdue; the switch ships off | Owner; off is made for you | Old overdue invoices must be corrected with the EFT import first |
| 4 | No limit on how many invoices the daily job charges | Owner | |
| 5 | An unused pay link no longer blocks the saved card, unless it was opened in the last hour | Made for you | 8 unpaid invoices on production were stuck behind such links, and the owner wants accounts settled |
| 6 | Declined cards are still retried daily for up to 60 days | Unchanged | The owner asked for no limit. Card companies may limit retries: ask Paystack before the release |
| 7 | A first visit on the 29th to the 31st is billed at the end of the month | Owner, 2026-11-30 | The code was right; a test said otherwise and was corrected |
| 8 | Emails staff send by hand have no boxes or filled button | Made for you | The Desk editor breaks them; the staff signature brings the card and footer |
| 9 | Prices are per customer and property, phases 0 to 3 of spec 070 only | Owner | Phases 4 to 7 touch live subscriptions and wait for a go |
| 10 | Existing zones keep an empty visit window until staff fill it; new zones get 08:00 to 12:00 | Made for you | A window is a promise to the customer |
| 11 | Cancelling an unpaid sign-up after 3 days ships off | Made for you | It cancels customer records |
| 12 | New customer messages ship off, and nothing was sent | Standing rule | The owner reads a message before it goes out |
