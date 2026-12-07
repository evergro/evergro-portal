<div align="center">

<h1>Evergro Portal</h1>

**Customers see when the crew comes and what was done, pay, and keep their details up to date**

</div>

Evergro Portal is the customer app for Evergro Landscapers, a lawn care company in Gauteng, South Africa. It runs on Frappe and ERPNext v15. Customers log in at `/portal` and see when the crew comes, what they did, manage their card and pay their invoices, and keep their details up to date, without phoning the office. Staff work in Frappe Desk: they draw Route Zones on a map, send quotes, add service visits and set up the messages customers get.

<picture>
  <source srcset="docs/images/guides/offer-plan-recommended-laptop-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="docs/images/guides/offer-plan-recommended-laptop-light.webp" alt="The plan page of an offer on a laptop: a dark green card saying We recommend Standard for a weekly plan, a Weekly and Biweekly switch, three pills (Essential, Standard marked Recommended, and Premium) priced per month from the lawn the visitor drew, the Standard panel with what it adds to Essential, and a Your plan summary with the monthly price and a Continue button">
</picture>

> **Note:** This is a private, company-specific app, published for reference. It follows Evergro's way of working (prices, plans, visit rules, South African payments with Paystack) and may not suit your business. Use it to learn from, not as a ready-made product.

## What it does

- **Home and Schedule.** Four tabs: Home, Schedule, Support and Account. Home shows the next and last visit. Schedule lists visits or shows them on a calendar with their status.
- **What the crew did.** Each completed visit shows arrival and finish times, before and after photos, and the tasks done. Customers can skip or ask to move a visit, and staff accept the change in Desk.
- **Pay and manage the card.** Customers see and download invoices, pay with Paystack, update their saved card and choose a billing date. Card payments are handled by `frappe_paystack`.
- **Notifications.** A bell with an inbox, email and web push for visit reminders, failed payments, overdue invoices, referrals and offers. Customers choose which messages they get.
- **Quotes and offers.** A guest opens a quote from its emailed link, ticks extras, accepts it and pays a deposit. Public offer pages (`/offer/<campaign>`) ask a few questions, measure the lawn on a map and price a plan.
- **Staff tools in Desk.** A Route Zone map of every zone and property, visits made from subscriptions, quote follow-up, a **Copy quote link** button on Quotation and a setup guide for a new site.

<picture>
  <source srcset="docs/images/guides/zone-map-desk-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="docs/images/guides/zone-map-desk-light.webp" alt="The Route Zone Map in Desk: a satellite map with two outlined zones, Demo Tuesday zone and Demo Thursday zone, dots for properties in a zone, without a zone and waiting, and a search box above the map">
</picture>

<img src="docs/images/guides/schedule-visit-laptop-light.webp" alt="The Schedule tab on a laptop: a November calendar with coloured dots for completed, upcoming, skipped and rescheduled visits, and a completed visit with arrival and finish times, before and after photos and a What we did list">

<img src="docs/images/guides/quote-portal-laptop-light.webp" alt="A quote page: a dark green card saying the quote is ready, the included service, two optional extras with Add buttons, and a summary with the total, a 50% deposit note, Download PDF and an Accept quote button">

<picture>
  <source srcset="docs/images/guides/checkout-late-fee-laptop-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="docs/images/guides/checkout-late-fee-laptop-light.webp" alt="The Secure payment page on a laptop: an invoice with a monthly lawn care line and an R80 late fee, a total due of R880, a saved Visa card selected, an Add a new card option and a Pay R880.00 button">
</picture>

<img src="docs/images/guides/quote-copy-link-desk-light.webp" alt="A Quotation in Desk with the Evergro menu open and its Copy quote link action">

More screens, with steps for each, are in [`docs/`](docs/index.md).

## Installation

This app is built for Evergro. It needs Frappe v15 and these apps on the same site: ERPNext v15, [`frappe_paystack`](https://github.com/evergro/frappe_paystack) (payments and saved cards) and [Frappe CRM](https://github.com/frappe/crm) (the app uses its **CRM Lead** doctype for people who sign up from an offer). Raven is optional: when it is installed, skip and reschedule requests are also posted to a Raven channel. `pyproject.toml` adds one Python package, `pywebpush`. `hooks.py` declares no `required_apps`, so install the others yourself first.

```bash
cd ~/frappe-bench
bench get-app https://github.com/frappe/erpnext --branch version-15
bench get-app https://github.com/frappe/crm
bench get-app https://github.com/evergro/frappe_paystack --branch version-15
bench get-app git@github.com:evergro/evergro-portal.git
bench --site your-site.local install-app erpnext crm frappe_paystack portal
bench --site your-site.local migrate
bench build --app portal
bench --site your-site.local clear-cache
```

The repository is private, so use the access you have. `bench build` also builds the Vue frontend in `frontend/`, so you need Node and npm. Then open `/portal` for the customer app and `/app` for Desk.

**Site config.** Add this key to `site_config.json`. Never commit it.

| Key | Why |
| :--- | :--- |
| `google_maps_api_key` | The Google Maps browser key for drawing and verifying a lawn and for the Route Zone map. Without it those screens show a plain message. Cap what it can cost, see [Cap what Google Maps can cost](docs/guides/cap-google-maps-spending.md) |

**Scheduler.** Turn it on with `bench --site your-site.local enable-scheduler`. Daily jobs create visits from subscriptions, assign quote follow-ups, invoice due once-off orders, sync referral discounts, warn about expiring cards and refresh the setup guide. A job at 17:00 sends tomorrow's visit reminders.

**Settings.** Open **Evergro Portal Settings** (`/app/evergro-portal-settings`). Every field has a default, but these need your own values.

| Setting | What to set |
| :--- | :--- |
| **Standard visit item group** | The items that count as the standard visit, for referral discounts |
| **Quote follow-up agent** | The fallback user for quote follow-up ToDos |
| **Rates by size**, **Weekly minimum per visit** | How a lawn's price is worked out |
| **Card check amount** | What a new card is charged to prove it, default 1 |
| **Quote deposit percent**, **Pre-pay discount percent** | Quote page terms, defaults 50 and 5 |
| **Reschedule cut-off (hours)**, **Skip cut-off (hours)** | How late a customer may change a visit, defaults 48 and 0 |

The web push keys are made once by a patch on migrate. Do not change them, or every phone stops getting pushes. The **Set up Evergro** guide in the Evergro workspace lists every step for a new site, see [Set up a new site](docs/guides/set-up-a-new-site.md).

## Documentation

- [`docs/index.md`](docs/index.md) has a guide for each screen, a reference for API methods and doctypes, and development pages. [Run it locally](docs/development/run-locally.md) starts the Vue dev server.
- [`ARCHITECTURE.md`](ARCHITECTURE.md) explains how the app is built, and [`specs/`](specs/README.md) holds one spec for every feature.
- [`AGENTS.md`](AGENTS.md) and [`DOCS.md`](DOCS.md) are the rules for working in the repo and writing its docs.

## Contributing

Specs come first: write `specs/NNN-name.md` and commit it before the code, then work on a branch in thin phases. Add or update tests, and run these before you commit.

| Task | Command |
| :--- | :--- |
| Lint and format | `ruff check .` and `ruff format --check .` |
| Backend tests | `bench --site your-site.local run-tests --app portal` |
| Frontend tests and types | `npm test` and `npm run typecheck` in `frontend/` |
| End-to-end tests | `npm run test:e2e` in `frontend/` |

## License

The portal is proprietary software: Copyright (c) 2026 Evergro Landscapers, all rights reserved. [`LICENSE`](LICENSE) says no one may use, copy, change, share or host it without written permission. Third-party packages keep their own licences, listed in [`THIRD-PARTY.md`](THIRD-PARTY.md), which `scripts/generate_third_party.py` writes. This is not legal advice.
