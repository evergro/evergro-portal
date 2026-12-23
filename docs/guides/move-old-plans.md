---
title: Move older plans to one line
---
Plans made before one-line packages bill several rows a month. This tool turns each into one line at **the same price to the cent**, and changes nothing the customer pays. It is for the person who runs the server, with the owner choosing the package of the oldest plans. A deploy never runs it.

## 1. Choose the package of the oldest plans

A plan with an item such as `SRV-MAINT-WEEKLY`, `SRV-MAINT-ESTATE` or `SRV-MAINT-PROP...` says nothing about which package it is. For each one, confirm with the customer's records what they get, then:

1. Open the **Subscription** in Desk.
2. In **Move to package**, choose the Item it becomes: `PKG-YARD-...` for a home, `PKG-PROPERTY-...` for a business.
3. Save. Nothing changes yet.

Everyone is on **Standard** unless you choose otherwise (owner, 2026-12-23). This fills every empty **Move to package** with it: the yard for a home, the property for a business, weekly or biweekly as the plan is now. Without `--kwargs` it only prints.

```
bench --site <site> execute portal.services.package_migration.choose_standard --kwargs "{'is_dry_run': 0}"
```

The new package must have the same visits a month. The crew's task list becomes the package's.

## 2. Look first

Make a backup, then run:

```
bench --site <site> execute portal.services.package_migration.run
```

It writes nothing. Each plan gets one of these:

| Result | Meaning |
| :--- | :--- |
| Move | Its next invoice, referral discount, visit revenue and visits a month stay exactly the same |
| Wait | Left as it is, with the reason: no package chosen, a plan change waiting, a first-invoice discount not used yet, no Service Address, other visits a month, or a birthday month next (run it again after that invoice) |
| Differs | A figure would change. Nothing is written for any plan until this is solved |

## 3. Move them

```
bench --site <site> execute portal.services.package_migration.run --kwargs "{'is_dry_run': 0}"
```

Run the first command again afterwards: only the plans that wait are listed. Customers get no message.

## 4. What a moved plan looks like

- One package row, plus its add-ons as they were.
- An **Item Price** of the customer and property. It is **Rate card** when it equals today's rate card, else **Custom** with the reason "Price at migration". The oldest plans are always Custom, so a price increase leaves them alone unless you tick **Also raise custom prices**.
- Finished visits and old invoices do not change.

## 5. A business that pays per visit

A plan billed every week or every two weeks moves to the package's plan "..., paid per visit". Its **Item Price** is a month's price (4 visits weekly, 2 biweekly), and each invoice bills one visit: R7,600 a month is R1,900 a visit.

If the site gets a visit every two weeks in winter, tick **Every two weeks in winter** on the **Subscription** after the move. The plan changes by itself at the start of the first billing period in winter, and back after it, at the same price a visit. The dates are **Winter starts on** and **Winter ends on** in **Evergro Portal Settings** (1 June and 21 September; the year does not matter). A plan with a change waiting is left alone until that change is done.

## 6. Related pages

- [Give a customer their own price or a discount](hand-prices.md)
- [Raise prices from a date](raise-prices.md)
