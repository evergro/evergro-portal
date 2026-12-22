# Customer walkthrough, 22 December 2026

Walked on `evergro.local` as customers named "QA Walk", an unpaid sign-up and a visitor. Severity: high stops the customer, medium misleads, low is cosmetic. The agent that walked it stopped at a usage limit before it wrote its own report, so this table is made from its commits. The security step was done afterwards with direct requests.

| Step | What happened | Severity | Fixed in |
| :--- | :--- | :--- | :--- |
| Offer: long street and customer name | The sign-up failed because the address name was too long | High | 501bb1b |
| Pause taken back | The visits stayed Skipped, with new ones beside them | High | 7dfe481 |
| Login with no name | Home and Account broke | High | 9807af1 |
| Offer: sign up with an error | The error showed below the screen, so the button looked dead | Medium | 2487d60 |
| Offer: success without payment | It promised a visit before payment | Medium | 6e0abf1 |
| Finish your sign-up | No help and no way to log out | Medium | f87dd99 |
| Business customer who pays by EFT | Payments and the Home guide asked for a card | Medium | 2814a2b |
| Login not linked to a customer | No way to contact the office | Medium | bfa7d03 |
| Two properties | The visits in the list looked the same | Medium | c9b1b75 |
| Calendar, team on site | The day looked completed | Low | 0209934 |
| Schedule on a phone | The service name broke inside a word | Low | c10ee35 |
| Login, not found and removed pages | They said garden | Low | 4d06521 |

## Security

As customer A: another customer's visit (read, skip, move), invoice (PDF, pay), property, gate notes, quote and account; the standard REST records and lists of visits, invoices, prices, payment logs and saved cards; staff methods; `/app`. All refused (403 or 404). As a guest: the customer API is refused, `/portal` redirects, and a quote with a wrong key gives no quote.

## Not checked

Real Paystack, email and WhatsApp delivery. Which screens the agent opened without finding a fault is not recorded.
