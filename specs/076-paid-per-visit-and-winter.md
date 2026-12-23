# 076: Plans paid per visit, and every two weeks in winter

**Status:** built on `feat/070-phases-4-to-7`, not merged. Owner's answers of 2026-12-23.

## Problem

Two business sites pay for each visit: R1,900 a visit, every week in summer and every two weeks in winter. Their plan bills every week on a Subscription Plan called "Once off", staff change it by hand each season, and it cannot move to a package, because a package bills by the month.

## Goal

A business package can be billed per visit, and a plan ticked **Every two weeks in winter** changes by itself at the same price a visit.

## Decisions

| # | Question | Decision |
| :--- | :--- | :--- |
| 1 | Which package the oldest plans become | Standard for everyone: `PKG-YARD-STANDARD-...` for a home, `PKG-PROPERTY-STANDARD-...` for a business, weekly or biweekly as they are now (owner). `package_migration.choose_standard` fills **Move to package** where it is empty |
| 2 | How a visit is billed | Two more Subscription Plans for each business package, "..., paid per visit", billed every week or every two weeks. The customer's Item Price stays a month's price (4 or 2 visits), and each invoice bills one visit of it, so price increases, reports and budgets read one kind of price |
| 3 | When it changes | At the start of the first billing period in or after winter. No invoice covers a part of each |
| 4 | The price in winter | The price a visit stays the same. GreenCare inside a price is monthly and is not halved |
| 5 | The winter dates | **Winter starts on** and **Winter ends on** in Evergro Portal Settings, day and month only. 1 June to 21 September, read from what production billed in 2026: every two weeks from 2 June, weekly again from 22 September (assumed, the owner can change them) |
| 6 | Telling the customer | No message, it is what they agreed |

## Data

| Doctype | Field | Why no standard field works |
| :--- | :--- | :--- |
| `Subscription` | `custom_is_biweekly_in_winter` (Check) | ERPNext has no plan that changes with the season |
| `Evergro Portal Settings` | `winter_starts_on`, `winter_ends_on` (Date) | Configuration of the check above |

Records: six Subscription Plans, made by `offer_subscription.seed_visit_plans`.

## Phases

1. **Paid per visit.** Check automatically: `test_winter_plan.TestPaidPerVisit`, `TestChooseStandard`. By hand: `package_migration.run` on a copy of production shows no plan that waits or differs.
2. **Winter.** Check automatically: `test_winter_plan.TestSwitch`. By hand: tick the check on a plan on a dev site, set the winter around its next period, run `portal.services.winter_plan.switch_plans`, and read the next invoice.

## Out of scope

Homes paid per visit. A winter of its own for each customer.

## Open questions

1. Are 1 June and 21 September the right winter dates?

## Progress

- 2026-12-23: Both phases built. On the copy of production all 25 older plans move at the same price to the cent, and the two sites go to R1,900 every two weeks in June and back to every week on 22 September.
