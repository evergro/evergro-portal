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
| 13 | Item "067" of the MVP plan (no customer Cancel, Pause, Upgrade) is spec 065 as built, with its pause fee and one pause a year | Made for you | It is built, tested and passes in the browser. The plan's idea of a free pause twice a year is a new rule: say so if you want it |
| 14 | A price below the minimum visit charge needs a Sales Manager; a price set by hand is reviewed after 12 months | Made for you, spec 070 | It guards against typing errors and forgotten prices |
| 15 | A business customer with no saved card is never asked for one | Made for you | They pay by EFT |
| 16 | A pause taken back gives the same visits back | Made for you | They stayed Skipped, with new ones beside them |
| 17 | Visits to close shows the window and the crew, and is also the list for the morning | Made for you | The office had no single view of the day |
| 18 | A failed street photo keeps the address and the Maps key out of the Error Log | Standing rule | No personal data in logs |
| 19 | The measuring map opens after 6 seconds even when Google has not found the address | Made for you | A slow search kept a new customer from drawing |
| 20 | Old running plans keep their old lines and prices | Owner, spec 070 | Moving them is a later phase. The 34 running plans on the dev site bill the same before and after |
| 21 | A plan from before the packages bills the Item Price that names its customer first, then everyone's | Made for you, spec 070 | It is what ERPNext does and what production bills today |
| 22 | Every email shows the white logo, whatever the Email Account's **Brand Logo** is | Made for you, spec 068 | The header is always dark green |
| 23 | After the move, the oldest plans are **Custom**, so an increase reaches them only with **Also raise custom prices** ticked | Made for you, spec 070 | Their prices were agreed by hand. Nobody rises by surprise |
| 24 | Every email has the two-logo header (icon left, logo right) and one footer, whatever a template brings | Owner saw different ones, spec 068 | The invoices and quotes customers know already look like this |
| 25 | Standard is 70% of the way to Premium and never asks for garden beds | Owner, spec 060 | The percentage is in Evergro Portal Settings |
| 26 | The oldest plans become Standard, yard for a home and property for a business, at the frequency they have | Owner, spec 070 | |
| 27 | A site that is weekly in summer and every two weeks in winter has two plans, and staff change the plan by hand | Owner, spec 076 (2026-12-23) | No tick and no winter dates. Saving the change keeps the price of a visit |
