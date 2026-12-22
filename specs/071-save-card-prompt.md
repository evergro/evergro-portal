# Save your card prompt on Home

Date: 2026-12-22
Status: **Built 2026-12-22, not deployed.** Owner approved the prompt on 2026-12-22.

## Problem

The invite email no longer asks invited customers to save a card, so their plan payment waits for them to remember it.

## Goal

A customer with a running plan and no saved card sees a calm **Save your card** card on Home. It locks nothing.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Who | The server decides: a running plan that is not ending, on a company whose gateway has **Auto Charge Subscriptions** on, a customer group that is not commercial (frappe_paystack's `is_commercial`), no active saved card, not locked by spec 064 |
| 2 | Not twice | Hidden while the setup guide shows, because it already has **Add your payment card** |
| 3 | Words | frappe_paystack collects a subscription invoice on its due date from a card with consent. The due date is the billing day only when one is chosen, so without one the text says "when it is due". The card check asks for consent and is booked as an advance that the next invoice takes (spec 009) |
| 4 | Not now | Hidden on that device for 14 days |
| 5 | Button | Opens `/portal/account/payments/card` |

## Doctypes

None new. `Subscription`, `Paystack Gateway Setting`, `Paystack Customer Authorization`, `Customer` are read.

## Data

`HomeData.cardPrompt`.

## Phases

1. Server rule, Home card, tests, docs. Check: `portal.tests.test_card_prompt`, `cardPrompt.test.ts`.

## Tests

As above.

## Out of scope

Email or push reminders, a card without consent (it counts as a saved card).

## Open questions

1. Most invited customers have the setup guide open, so they see the guide's card step, not this prompt, until they close the guide. Default: keep.

## Progress

- 2026-12-22: spec written.
- 2026-12-22: built. Screenshots in `specs/assets/071/`, backend calls stubbed. To check on the live gateway: **Auto Charge Subscriptions** is on, else nobody is asked.
