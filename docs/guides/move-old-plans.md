---
title: Move older plans to one line
---
Plans made before one-line packages bill several rows a month. This tool turns each into one line at **the same price to the cent**, and changes nothing the customer pays. It is for the person who runs the server, with the owner choosing the package of the oldest plans. A deploy never runs it.

## 1. Choose the package of the oldest plans

A plan with an item such as `SRV-MAINT-WEEKLY`, `SRV-MAINT-ESTATE` or `SRV-MAINT-PROP...` says nothing about which package it is. For each one, confirm with the customer's records what they get, then:

1. Open the **Subscription** in Desk.
2. In **Move to package**, choose the Item it becomes: `PKG-YARD-...` for a home, `PKG-PROPERTY-...` for a business.
3. Save. Nothing changes yet.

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

## 5. Related pages

- [Give a customer their own price or a discount](hand-prices.md)
- [Raise prices from a date](raise-prices.md)
