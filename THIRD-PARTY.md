# Third-party components

The Evergro Portal is proprietary (see `LICENSE`). The components below keep their own licences. This is not legal advice. This file is written by `scripts/generate_third_party.py`; do not edit it by hand.

## Frappe apps the portal runs on

| Package | Licence | Used for |
| :--- | :--- | :--- |
| Frappe Framework | MIT | The framework the portal is an app of |
| ERPNext | GPL-3.0 | The portal imports ERPNext Python code (sales, subscriptions, payments) |
| Frappe CRM | AGPL-3.0 | Read and written as data (leads and notes); no code is imported |
| Raven | AGPL-3.0 | Called through its API for the staff chat; no code is imported |
| Print Designer | AGPL-3.0 | Runs beside the portal for print formats; no code is imported |
| Wiki | MIT | Runs beside the portal; no code is imported |
| Frappe Payments | MIT | Runs beside the portal; no code is imported |

The licences of these apps are those in each app's repository. Check them again when an app is upgraded.

## Python packages

| Package | Licence | Kind |
| :--- | :--- | :--- |
| pywebpush | MPL-2.0 | runtime |

## Frontend packages (frontend/package.json)

| Package | Licence | Kind |
| :--- | :--- | :--- |
| frappe-ui | MIT | runtime |
| reka-ui | MIT | runtime |
| socket.io-client | MIT | runtime |
| vue | MIT | runtime |
| vue-router | MIT | runtime |
| vue-sonner | MIT | runtime |
| @playwright/test | Apache-2.0 | build and test |
| @types/node | MIT | build and test |
| @vitejs/plugin-vue | MIT | build and test |
| @vue/test-utils | MIT | build and test |
| autoprefixer | MIT | build and test |
| jsdom | MIT | build and test |
| oxfmt | MIT | build and test |
| postcss | MIT | build and test |
| tailwindcss | MIT | build and test |
| typescript | Apache-2.0 | build and test |
| vite | MIT | build and test |
| vitest | MIT | build and test |
| vue-tsc | MIT | build and test |
