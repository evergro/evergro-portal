# 076: Plans paid per visit

**Status:** built on `feat/070-phases-4-to-7`, not merged. Owner's answers of 2026-12-23.

## Problem

Two business sites pay for each visit: R1,900 a visit, every week in summer and every two weeks in winter. Their plan bills every week on a Subscription Plan called "Once off", and it cannot move to a package, because a package bills by the month.

## Goal

A business package can be billed per visit, with one plan for every week and one for every two weeks. Staff change the plan, and the price of a visit stays.

## Decisions

| # | Question | Decision |
| :--- | :--- | :--- |
| 1 | Which package the oldest plans become | Standard for everyone: `PKG-YARD-STANDARD-...` for a home, `PKG-PROPERTY-STANDARD-...` for a business, weekly or biweekly as they are now (owner). `package_migration.choose_standard` fills **Move to package** where it is empty |
| 2 | How a visit is billed | Two more Subscription Plans for each business package, "..., paid per visit", billed every week or every two weeks. The customer's Item Price stays a month's price (4 or 2 visits), and each invoice bills one visit of it, so price increases, reports and budgets read one kind of price |
| 3 | Summer and winter | Staff change the plan on the Subscription's row by hand (owner). A tick that did it by itself was built and removed the same day |
| 4 | What saving that change does | `visit_plan_swap.follow_swap` writes the customer's price for the other frequency, so a visit costs the same, and sets the length of the next period. Invoices already made do not change. GreenCare inside a price is monthly and is not halved |
| 5 | Telling the customer | No message, it is what they agreed |

## Data

No new field. Six Subscription Plans, made by `offer_subscription.seed_visit_plans`.

## Phases

1. **Paid per visit.** Check automatically: `test_paid_per_visit.TestPaidPerVisit`, `TestChooseStandard`. By hand: `package_migration.run` on a copy of production shows no plan that waits or differs.
2. **Change the plan.** Check automatically: `test_paid_per_visit.TestSwap`. By hand: change the plan on a Subscription in Desk, save, and read **Current Invoice End Date** and the next invoice.

## Out of scope

Homes paid per visit. Moving visits already in the schedule: neither site uses it.

## Progress

- 2026-12-23: Both phases built. On the copy of production all 25 older plans move at the same price to the cent.
- 2026-12-23: The tick **Every two weeks in winter**, its two dates in the settings and the daily job are gone (owner: two plans, and change the plan).
