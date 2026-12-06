# One domain: the public website and blog move into the ERP

Date: 2026-12-06
Status: **In progress** (built on `fix/058-one-website`; production phases 0, 1, 5 to 8 are prepared elsewhere and wait for the owner). Must be live on v15 before the v16 migration (spec 056 master).

## Problem

The public website is a WordPress site on `landscapers.evergro.co.za` and the ERP and customer portal are on `erp.landscapers.evergro.co.za`. Customers see two sites with two designs, WordPress needs its own maintenance and plugins, and the blog (about 10 posts a week from staff and an AI employee workflow) has no approval step or link to our own data.

## Goal

`landscapers.evergro.co.za` is served by the ERP: the landing page, About, Services, Projects, Terms, Privacy, the blog, the customer login, `/offer/<campaign>` and `/quote/<name>`, all in the Evergro style. `erp.landscapers.evergro.co.za` no longer answers. WordPress is retired. Google keeps ranking the pages we already rank for, because the addresses of those pages do not change. Search Console shows the new site indexed.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | How we build the pages | Reuse what we have. About, Services and Projects are Jinja pages in the portal, next to `www/index.html`, sharing one nav, footer and stylesheet. Terms and Privacy are standard **Web Pages**, so staff can edit them. The blog is the standard **Blog Post**. We do not install Frappe Builder: it adds an app, a second design system and a bigger deploy for five pages. Revisit if marketing needs many landing pages without a developer (offers already have Campaign pages). |
| 2 | Where we build | On `evergro.local`, then on production at `erp.` while WordPress stays live on `landscapers.`. Only the final Hestia switch needs downtime. |
| 3 | The `erp.` host after cutover | Removed: the Hestia vhost and the DNS record go. No redirects (owner, 2026-12-06): no customer holds an `erp.` link. |
| 4 | Google must not index `erp.` while we build | `X-Robots-Tag: noindex` on the `erp.` vhost, removed with the vhost. `host_name` stays `erp.` during the build and flips at cutover, because sitemap and canonical URLs come from it. |
| 5 | Same addresses | `/about`, `/services`, `/projects`, `/privacy`, `/terms-and-conditions` keep their WordPress slugs and, where they rank, their title, meta description and main heading. No redirect is needed for them. |
| 6 | Removed pages | `/estimate`, `/welcome`, `/shop`, `/cart`, `/checkout`, `/my-account` answer **410 Gone** (owner: estimate and welcome removed completely). Before cutover we check Search Console for backlinks or traffic to `/estimate`. The estimate flow is `/offer/<campaign>`. |
| 7 | Blog post address | The one existing post moves from `/<slug>` to `/blog/<category>/<slug>` with a single 301 on the same domain. New posts use Frappe's address. |
| 8 | Blog approval | Standard **Workflow** on Blog Post: Draft, In Review, Published. The Published state sets `published` (`update_field`). Writers (staff and the AI employee's user) hold the standard `Blogger` role and cannot publish. Approvers hold `Website Manager`. No new role. The AI employee uses its own API user and moves its posts to In Review; a person approves. Posts carry a real staff `Blogger` as author. |
| 9 | Scheduling | None in the first cut: Blog Post has no scheduled publishing (it lists every `published` post, whatever its date). Approval is the publish moment. A scheduled job can come later if wanted. |
| 10 | Images | Brand and page images live in the app (`public/`), blog images are `File` records. Every uploaded image is converted to webp and capped in width, and pages lazy-load them. Only images that are used are imported. The full WordPress uploads archive is kept off the server. |
| 11 | Site folder name | Stays `erp.landscapers.evergro.co.za` on v15. `FRAPPE_SITE_NAME_HEADER` already pins it, so any host works. The site is named `landscapers.evergro.co.za` when the v16 stack is built from a restored backup. |
| 12 | DNS | `landscapers.` already points at this server (through Cloudflare); the switch is the Hestia vhost. The only DNS change is deleting the `erp.` record. Search Console is already set up. |
| 14 | Old `erp.` links already sent | Owner, 2026-12-06: accept the breakage. `erp.` goes dark at cutover. 41 emails, 18 unpaid invoices and 3 started payment requests carry `erp.` links; the 18 invoices and 3 payments get new links by hand if a customer asks. |
| 15 | One site feel (owner, 2026-12-06, assumed) | One header, footer, logo, fonts and brand tokens (`brand.css`) on every public page, the login page included (it keeps its split layout but uses the same tokens and heading font). The font file is self-hosted, so no request goes to Google and nothing blocks the first paint |
| 16 | Contact (assumed) | `/contact` shows the Company's **Phone No**, **WhatsApp number**, **Email** and default Address, and a form that makes a CRM Lead (source *Website contact form*) or adds a note to the lead with the same phone or email. Guest method, 5 an hour per address, hidden field, consent tick, no PII in logs. No email is sent: staff read the lead in CRM. No opening hours are shown or put in the data, because none are in the system |
| 17 | Search data (assumed) | Own `/sitemap.xml`, `/robots.txt` and `/rss.xml` renderers, because Frappe's sitemap skips the blog list and gives every page today's date. All addresses come from `get_url`, so `host_name` is the one switch. The business data is `LocalBusiness` (schema.org has no landscaping type); the rating is added on the home page only and only from the Google rating service |
| 18 | noindex (assumed) | The portal, `/login`, the offer flow, quote and referral links, and every error response carry `X-Robots-Tag: noindex`. `/login` is not blocked in robots.txt, so a crawler can read the header. Offers are ad landing pages, not content to rank, so `/offer/<campaign>` is not indexed either |
| 19 | Legal pages (assumed) | Privacy and Terms are rewritten from what the system does today and keep the wording of the Standard Quotation and Invoice Terms. Numbers that live in settings (Pre-pay percent, minimum and days, deposit, reschedule hours) are read from **Evergro Portal Settings**. The late fee (10%, reminders at 3, 7 and 14 days) is written in the text as the Standard Invoice Terms say it, because it lives on the Paystack Gateway Setting: change both together. The Information Officer name and email are two new fields on Evergro Portal Settings, defaulted from the old WordPress policy. The date at the top is the constant `POLICY_LAST_UPDATED` |
| 13 | v16 | Everything is v16-safe (spec 056 rules): ordered queries, no commit in hooks, `IntegrationTestCase`, no hard-coded `/app`. |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Blog Post`, `Blog Category`, `Blogger` | Standard | The blog | None |
| `Workflow` (and states) | Standard | Blog approval | A fixture, no custom field |
| `Web Page` | Standard | Terms and Privacy | None |
| `Website Route Redirect` (Website Settings) | Standard | The one blog redirect | None |
| `Website Settings` | Standard | Robots, head HTML, footer | None |
| `File` | Standard | Blog images | A `before_insert` hook converts to webp |
| `Evergro Portal Settings` | Ours | Phase 2 reads contact details (phone, address, email) from here for the footer instead of hard-coding them | Added only if no field exists for them |

## Data

- Fixtures: the Blog Post Workflow, Website Settings values, the redirect, Web Pages for Terms and Privacy.
- Patches (safe to run twice): `import_wordpress_blog` (post, category, author, images), `import_wordpress_pages` (images for the pages).
- No new doctype and no custom field. Anything added in a phase goes into `data-model.md` in the same commit.

## Phases

Each phase can be run and seen on its own.

### Phase 0: inventory and safety (read only)

- Build: a written list in this spec's Progress of every `erp.` URL in production (Paystack webhook and callback, Google Maps key referrers, WhatsApp webhook, n8n flows, FreePBX, Evergro Portal Settings, email and print templates, `docs/guides/run-a-campaign-offer.md`); a WordPress database dump and a tarball of `wp-content/uploads` copied off the server; the Search Console export of pages and queries from the last 16 months, and the list of every URL in the WordPress sitemap; the Forminator entries compared with the ERP leads (the owner believes they are already in the ERP).
- Check automatically: none (data gathering).
- Check by hand: the dump restores; the uploads tarball lists; the URL list has one row per WordPress page and post.

### Phase 1: Hestia proxy template and noindex

- Build: one proxy-only Hestia web template for the v15 stack (Host, `X-Forwarded-*`, websockets, long timeouts), an `/assets/` path that works (today it aliases a folder that does not exist, so every asset goes through Frappe), the Cloudflare real IP, and `X-Robots-Tag: noindex` on the `erp.` vhost. Apply it to `erp.` first. Exact commands go to the owner; this is production.
- Check automatically: `curl` shows `noindex` on `erp.`, `/assets/frappe/...` served by nginx, and the socket.io upgrade succeeds.
- Check by hand: log in on `erp.`, load Desk and the portal; run a Hestia domain rebuild and confirm the template survives.

### Phase 2: shared shell

- Build: move the nav and footer from `www/index.html` into a Jinja partial and one stylesheet used by every public page; add Blog and Log in links; a head slot for canonical, structured data and (later) tracking.
- Check automatically: a test renders `/` and asserts the nav, footer, canonical and the guest or logged-in button.
- Check by hand: `/` looks the same as before in light and dark on a phone and a laptop (screenshots in `docs/`).

### Phase 3: the blog

- Build: the importer patch for the existing post and its images; the Blog Post Workflow fixture (Draft, In Review, Published) with the roles in decision 8; a check that only an approver can set `published`; the list page with pagination and category pages in the shell; webp conversion and a width cap on image upload; sitemap and RSS confirmed to list posts; the one 301 for the old post address; a short guide `docs/guides/write-a-blog-post.md` for staff and for the AI employee's integration (API user, endpoint, fields to fill, how a post reaches In Review).
- Check automatically: the importer twice gives one post; a Blogger cannot publish and an approver can; the list paginates at the page size; an uploaded jpeg is stored as webp under the width cap.
- Check by hand: write a post as a Blogger, send it for review, approve it as a Website Manager, see it on `/blog`, in `/sitemap.xml` and `/rss`.

### Phase 4: core pages and removed pages

- Build: About, Services and Projects from the WordPress copy in the shell, with the same slugs, titles and meta descriptions; Terms and Privacy as Web Pages with their text and "Last updated" date; the page images imported; the six removed routes answering 410; the estimate form's links on every page replaced by the `/offer/<campaign>` link from a setting.
- Check automatically: a test requests every address in the Phase 0 URL list and expects 200, the one 301, or 410. A test fails on any internal link that does not resolve and on any image that is not served from our domain.
- Check by hand: compare each page with its WordPress original side by side on a phone.

### Phase 5: pre-launch checks on `erp.`

- Build: nothing new; this is a gate. Crawl the whole site, compare the URL list from Phase 0, validate structured data (Organization or LocalBusiness on `/`, Article on posts, breadcrumbs), and run Lighthouse on mobile for `/`, a service page and a post.
- Check automatically: the crawl shows zero 404s and zero mixed-content warnings; each page has one title, one description, one `h1` and a canonical.
- Check by hand: the owner reads the pages; the Lighthouse performance and SEO scores are written in Progress.

### Phase 6: cutover (owner approves each production command)

- Build: back up the site; set `host_name` to `https://landscapers.evergro.co.za`; update every `erp.` URL from Phase 0 (Paystack, Google, WhatsApp, n8n, FreePBX, templates); switch the `landscapers.` vhost to the proxy template; set a Cloudflare rule so HTML and `/api` are never cached, and static assets are; delete the `erp.` vhost and its DNS record; keep WordPress files and database archived but stopped.
- Check automatically: the smoke script: `/`, `/login`, `/blog`, `/offer/<campaign>`, `/quote/<name>?key=<key>` and `/sitemap.xml` return 200 with the right canonical; the removed routes return 410; `erp.` does not resolve.
- Check by hand: log in as a customer and as staff; a Paystack test payment returns to the right page; an inbound WhatsApp message and a PBX click-to-call arrive. Rollback: restore the old vhost and set `host_name` back (minutes).

### Phase 7: Search Console

- Build: confirm the verification still holds (DNS TXT, domain property); submit `sitemap.xml`; request indexing for the home, About, Services, Projects and the blog list; check the removed routes are reported as gone.
- Check automatically: none.
- Check by hand: after 48 hours the sitemap shows as read with no errors; after two weeks coverage and queries match the Phase 0 export, and anything lost is fixed.

### Phase 8: retire WordPress (30 days after cutover)

- Build: remove the WordPress domain files and database from Hestia after the archive is copied off the server. Check Hestia mail for `@landscapers.evergro.co.za` first so no mailbox goes with it.
- Check by hand: mail still sends and receives; rankings stable in Search Console.

## Tests

- Unit: importer idempotency, workflow permissions, webp conversion, redirect and 410 routes.
- Playwright: guest visits `/`, the blog list and a post, follows the Log in button; an approver publishes a post.
- A crawl script (Phase 4 and 5) is the regression test for addresses.

## Out of scope

- **Service area and location pages** (owner, 2026-12-06: after WordPress is retired). A later spec. Route Zones, area pricing and the before and after photos are the data to build them on. Pages need real content per area, not a suburb name swapped into a template.
- **Tracking** (Google or Facebook attribution, GA4, the Meta pixel, consent notice). A later spec. Phase 2's head slot is where it will go.
- **Renaming the site folder** (decision 11).
- Frappe Builder.
- Scheduled publishing.

## Legal wording: the owner must read it

The Privacy policy and the Terms were written by developers from the system's behaviour and the old WordPress text. Nobody who is a lawyer has read them. Before launch the owner (or a lawyer) must read both pages. Points to check: the retention statement (invoices five years, other data "as long as needed", no fixed term), the statement that data may be stored outside South Africa, the Information Officer's registration with the Information Regulator, the mailbox `privacy@landscapers.evergro.co.za` existing, the 50% deposit and 7-day balance (the old WordPress terms said 50/25/25 by milestone), the monthly invoice and cancellation rules (the old terms said invoice around the 25th and payment before the 1st; the system bills on each customer's billing day), no VAT, and the WhatsApp and push sentences (WhatsApp sends nothing to customers yet).

## Open questions

1. Which Campaign does the home page's "Get a free estimate" button point to? Assumed: the main sign-up offer, set in a setting.
2. Does `/estimate` have backlinks or search traffic? Phase 0 reads Search Console; if it does, we choose a 301 to `/offer/<campaign>` instead of a 410.
3. Who owns the AI employee's API user and its key? It is created on production by the owner; the key never goes in a repo.
4. Does Route Zone already hold suburb names and coordinates? Needed by the later service area spec, not this one.

## Progress

- 2026-12-06: Spec written after reading the WordPress site (13 pages, 1 post, 109 media items, Elementor and Forminator, no WooCommerce) and production's Hestia and compose setup. Nothing built.
- 2026-12-06 (build, on evergro.local): Phases 2 to 4 built. What changed from the plan: the standard offer is the constant `offers.STANDARD_SLUG`, not a setting; a `/contact` page was added because Search Console showed impressions for it; the About page leaves out the "1K clients / 64 projects" figures because nothing here proves them; Privacy and Terms became portal pages (`www/privacy.html`, `www/terms-and-conditions.html`) with a contents list, not Web Pages, so they match the site and need no Web Page rows; the blog post page is our own template (`website/doctype/blog_post/templates/blog_post.html`) with no likes or comments; the header and footer follow the portal's own mark (icon plus wordmark, light bar) with social icons and a Log in / View dashboard button; every public stylesheet link carries its modified time, so a deploy is seen at once. Checked: 22 tests in `portal.tests.test_website` pass, and two of them fail when the approval rule or the webp conversion is switched off. Pages checked by eye on a laptop and a phone. The full portal suite ran 1021 tests with 15 failures outside this work. Twelve were Redis connection errors caused by the dev stack being stopped during the run; they pass once it is back (`test_zone_change`: 7 of 7). The other three (an offer terms test, a quotation lead test and the invite email test) and five `test_patches` errors (a duplicate mobile number already in the dev data) were not run against the base commit, so whether they are older is unconfirmed.
- 2026-12-06: Owner chose to accept the broken `erp.` links at cutover (Decision 14). Phase 6 therefore needs no temporary `erp.` host.
- Still open: Phase 1 (Hestia template, noindex on `erp.`, `/assets/` fix), Phase 5 crawl script, Phase 6 cutover, Phase 7 Search Console, Phase 8 retire WordPress. Each of those touches production and goes to the owner as exact commands.
- 2026-12-06 (fix/058-one-website): reviewed on evergro.local at 414 and 1280 px and fixed what was wrong. Found and fixed: the shell loaded `erpnext-web.bundle.css` by a relative path (a 404 on every blog page); two description tags on a post; `www/terms-and-conditions.py` never ran because Frappe looks for `terms_and_conditions.py` (the page had an auto title and was missing from the sitemap), now renamed; no `/blog` in the sitemap; sitemap dates all today; the `<head>` had no Open Graph, Twitter card, robots, feed link or breadcrumbs; the data had a local phone format and no area; images had no size; the post's alt texts were "projects 4" and "services 5"; the Google font blocked rendering; the login page had its own copy of the brand colours and no heading font; the projects hero was a 506 px photo stretched to the page width. Added: `/contact` page and form (`services/contact_form.py`, `portal.api.promo.submit_contact_message`), `website/seo.py`, `website/crawlers.py`, `website/images.py`, `website/policy.py`, `brand.css`, the self-hosted font, rewritten Privacy and Terms, two Information Officer fields, the robots refresh patch, tests (`tests/test_website_seo.py`, `frontend/e2e/website-crawl.spec.ts`) and the guide `docs/guides/how-the-website-is-put-together.md`. The WordPress import was compared with the public REST API: the one post (789 words, five pictures) and the page texts are all in; WordPress has no other posts, and its `welcome` and `estimate` pages are removed on purpose. The landing page no longer hotlinks anything (the Unsplash links left are in the single page app's mock data, not served). Not done here: Phase 1 and the production phases; the `evergro.co.za` and `www` 302 to 301 and the WordPress sitemap and robots fixes from the audit are production work prepared elsewhere.

