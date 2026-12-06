---
title: The site map
---
The site map is the list of every address on the public website that search engines may show. It exists twice: as `/sitemap.xml` for Google, and as the page `/site-map` for people, linked from the footer of every page.

![The site map page on a laptop with four groups of links: Our website, Blog, Offers, Customers and legal](../images/guides/site-map-laptop-light.webp)

## 1. What is listed and what is not

Everything public is listed. Only employee pages and private customer pages are kept out. The rule is one table, `RULES` in `portal/website/indexing.py`. Those pages carry an `X-Robots-Tag: noindex` header and are not in the sitemap. They are not blocked in `robots.txt`, because Google can only read a `noindex` on a page it may open. `robots.txt` blocks only `/api/`, which has nothing to show.

| Kept out (noindex) | Why |
| :--- | :--- |
| `/app`, `/desk`, `/crm`, `/raven`, `/api`, the Wiki spaces, `/printview` | Employee pages |
| `/portal/*`, `/quote/<name>`, `/me`, `/update-password`, `/private/*`, payment pages | Private customer pages |
| `/offer/<campaign>/*` (the steps), `/refer/<code>` | Steps of a flow and a redirect. The steps name the offer page as their canonical address |

## 2. The addresses in the sitemap

| Address | Notes |
| :--- | :--- |
| `/` | Home |
| `/services`, `/about`, `/projects`, `/contact` | The core pages |
| `/privacy`, `/terms-and-conditions` | Legal pages |
| `/login` | The customer login page, with its own title and description |
| `/site-map` | This list for people |
| `/blog` | The blog list. Its date is the newest post's |
| `/blog/<category>` | One address for each category that has a published post |
| `/blog/<category>/<post>` | One address for each published post, dated from its last change |
| `/offer/standard` | The standard price offer |
| `/offer/<campaign>` | Each running offer for new customers. A members-only offer, an ended or future offer and a referral offer are left out |

The date (`lastmod`) of a fixed page is set in `PAGES` in `portal/website/indexing.py`. Change it in the same commit as the page's text. A test fails when a page in the table is missing from the sitemap.

## 3. Titles and descriptions

A title is at most 60 characters and a description is 120 to 160 characters. The rules and the builders are in `portal/website/titles.py`. A Blog Post uses its own **Meta Title** and **Meta Description** fields when you change them. An offer uses its Campaign **Headline** and **Offer text**, so write those with the words a customer would search for.

## 4. Related pages

- [How the website is put together](how-the-website-is-put-together.md)
- [Run a campaign offer](run-a-campaign-offer.md)
- [Launch checklist: Cloudflare and Search Console](launch-checklist-cloudflare-and-search-console.md)
