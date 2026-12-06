# SEO titles, indexing policy, site map and a proprietary licence

Date: 2026-12-06
Status: **In progress.**

## Problem

The live crawl of `landscapers.evergro.co.za` found titles of 85 to 132 characters (Google shows about 60), because Frappe puts the Website Settings title prefix in front of ours. A blog category description is 64 characters. The offer pages (`/offer/<campaign>`) are a single page app that sends one fixed title, "Evergro Portal", and no description. The indexing rules are spread over a prefix list, `robots.txt` text and per-page flags, and the sitemap is built from a flag on each template. The repo also carries two different GPL and AGPL licence texts although the owner wants the portal proprietary. This is not legal advice.

## Goal

Every public page has a unique title of at most 60 characters and a unique description of 120 to 160 characters, built from real content. Everything public can rank, except employee pages and private customer pages. One table in code says which is which. `sitemap.xml` and a human `/site-map` page list every indexable page. The portal's licence is proprietary, all rights reserved. The owner has a step-by-step guide for Cloudflare and Search Console.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Title rule | `<specific title> | Evergro Landscapers`. When the whole passes 60 characters the suffix is dropped. When the specific title alone passes 60 it is cut at a word, never mid-word, with no ellipsis. Blog posts use the suffix `| Evergro Blog` and the same rule. Frappe's `title_prefix` is never added to ours |
| 2 | Description rule | 120 to 160 characters. Long text is cut at a word and ends with an ellipsis. Short text (a post intro, a category, a campaign) is extended with short fixed sentences about the business until it reaches 120. Static pages are written inside the range by hand, and a test checks them |
| 3 | Editing in Desk | A Blog Post's `meta_title` and `meta_description` win when an editor changed them. Frappe fills them with `title[:60]` and `intro[:140]` on save, so a value equal to that cut is treated as not edited and the full builder runs. Campaign headline and offer text feed the offer title and description. No new field |
| 4 | Indexing table | One table, `RULES` in `portal/website/indexing.py`. The longest matching rule wins. Unlisted paths rank, so a new Web Page made in Desk ranks without a code change. Every error response is noindex |
| 5 | noindex mechanism | An `X-Robots-Tag` header (covers the single page app and files) and a robots meta tag where we render the head |
| 6 | `robots.txt` | Only `Disallow: /api/` (pure endpoints, nothing to show), and the `Sitemap:` line. A URL blocked in `robots.txt` cannot show its `noindex`, so `/app`, `/portal`, `/quote` and the rest are not blocked there. Stale Cloudflare AI bot text is injected by Cloudflare, not by the site: the guide shows where to turn it off |
| 7 | Offers | `/offer/<slug>` of a running, non-members-only Campaign (and `standard`) is indexable: title, description, canonical, Open Graph, `Service` data with an `Offer`, and a short heading and text, all rendered on the server into the page that carries the app, so a crawler sees them without JavaScript. The step pages `/offer/<slug>/*` are noindex and their canonical is the landing page. A members-only offer, and an offer that is not running, are noindex |
| 8 | Sitemap dates | An offer uses the Campaign's `modified`, a post its `modified`, the blog list the newest post. Fixed pages use `PAGES` in `portal/website/indexing.py`, a date per page changed in the same commit as its text (as `POLICY_LAST_UPDATED` does), because the file times on a built image are all the build day |
| 9 | Site map page | `/site-map`, indexable, linked from the footer, lists the same pages as `sitemap.xml` and the latest posts |
| 10 | Licence | Proprietary, all rights reserved (owner, 2026-12-06). One `LICENSE` text; `license.txt` is deleted (it is the AGPL text); `THIRD-PARTY.md` lists the dependencies and their licences. `app_license` is `Proprietary` |
| 11 | `/login` | Indexable (owner), with its own title and description |
| 12 | Canonical of noindex pages | Offer step pages canonicalise to the landing page, as the owner asked. Google reads noindex first and the canonical is a hint, so the two do not fight; noted as a question |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Blog Post` | Standard | `meta_title`, `meta_description`, `meta_image` | None |
| `Blog Category` | Standard | Title and description of a category page | None |
| `Campaign` | Standard with `custom_` fields | Offer headline, text, end date, slug | None |
| `Web Page` | Standard | Editable `meta_title` and `meta_description` where a page is one | None |

No new doctype or field.

## Data

No data model change. Code: `portal/website/titles.py` (builders), `portal/website/indexing.py` (policy table and the sitemap page list), `portal/website/offer_page.py` (offer meta). Nothing to migrate.

## Phases

### Phase 1: titles and descriptions

- Build: `titles.py` builders, every page's title and description, `seo.get_title` and `get_description` use them, the Frappe title prefix is stripped, Open Graph and Twitter follow, image alt text checked, one canonical.
- Check automatically: a table test with long, short and empty inputs; every public page has a title of 30 to 60 and a description of 120 to 160, all unique, one `h1`.
- Check by hand: view the source of each page on `evergro.local`.

### Phase 2: indexing policy and offer pages

- Build: `indexing.py` table, header and meta from it, `robots.txt` with `/api/` only, the offer landing meta rendered on the server, the step pages noindex with the landing canonical.
- Check automatically: a policy table test; the rendered offer page has the meta without JavaScript; `robots.txt` has no stale text.
- Check by hand: `curl -I` for a few paths on `evergro.local`.

### Phase 3: sitemap and the site map page

- Build: `sitemap.xml` from the page table, the blog and the offers; `/site-map` and its footer link; `docs/guides/site-map.md` with the list.
- Check automatically: sitemap contents test; the page lists the same addresses.
- Check by hand: open `/site-map` at 414 and 1280 px.

### Phase 4: proprietary licence

- Build: `LICENSE`, `THIRD-PARTY.md`, `app_license`, `pyproject.toml`, `package.json`, README and docs.
- Check automatically: a test that `hooks.app_license` is `Proprietary` and `license.txt` is gone.
- Check by hand: read the text.

### Phase 5: launch guide

- Build: `docs/guides/launch-checklist-cloudflare-and-search-console.md`.
- Check by hand: each step names a screen and what you see.

## Tests

- Backend: `portal/tests/test_seo_titles.py`, extended `test_website_seo.py`, `test_offer_page.py`.
- Playwright: `website-crawl.spec.ts` checks title 30 to 60 and description 120 to 160.

## Out of scope

Image sitemap, `hreflang`, a new blog theme, any production change, the other repos.

## Open questions

1. Licence and the apps underneath. Frappe, Wiki and Payments are MIT. ERPNext is GPL-3.0. Frappe CRM, Raven and Print Designer are AGPL-3.0 (read from each app's `LICENSE` in this bench; the first draft of this question said GPL). The portal imports only Frappe and ERPNext code, and talks to CRM, Raven and Print Designer through data and APIs, never by importing them. The portal runs on our own server for our own use. GPL and AGPL duties arise when a program is given to others (and, for AGPL, when users reach a modified AGPL program over the network). So there is probably no duty today. Two things for a lawyer: (a) whether an app that imports ERPNext's Python code is a derivative work that the GPL asks to be GPL itself if it is ever given to anyone outside Evergro (a sale, a licence, a contractor who keeps a copy); (b) whether the AGPL apps, which we run with our own patches (the CRM fork on dev, Raven settings), oblige us to offer their source to the people who use them over the network, and whether that reaches the portal. Not legal advice. Until a lawyer answers, do not hand the portal to another company.
2. Offer step pages: noindex plus a canonical to the landing page (owner's wish) sends two signals. Kept as asked.
3. Is `/evergro` (a published Wiki Space) staff-only? Treated as employee pages, so noindex, because a wiki space route is looked up from the Wiki Space list at request time.

## Progress

- 2026-12-06: Spec written.
- 2026-12-06: Phases 1 to 3 built (titles, indexing table, offer pages, sitemap, `/site-map`). Phase 4 done: `license.txt` deleted, `LICENSE` proprietary, `THIRD-PARTY.md`.
