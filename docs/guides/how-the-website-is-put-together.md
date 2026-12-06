---
title: How the website is put together
---
The public website (`landscapers.evergro.co.za` after the cutover) is served by the same ERP as the customer portal. Every public page shares one header, footer, logo, colours and fonts, so it reads as one site. This page says where each page comes from, how to change it, and what staff see when someone writes to us.

![The contact page on a laptop: contact cards on the left and the message form on the right](../images/guides/website-contact-light.webp)

## 1. The pages

| Address | What it is | Where the text lives |
| :--- | :--- | :--- |
| `/` , `/about`, `/services`, `/projects` | Pages of the app | `portal/www/*.html`. A change is a code change |
| `/contact` | Phone, WhatsApp, email and address from the Company, plus a message form | The Company record (**Phone No**, **WhatsApp number**, **Email**, its default Address) and **Website Settings** |
| `/blog`, `/blog/<category>`, `/blog/<category>/<post>` | The blog | Blog Posts, see [Write a blog post](write-a-blog-post.md) |
| `/privacy`, `/terms-and-conditions` | Legal pages | `portal/website/pages/*.html`. The numbers (Pre-pay percent, days, deposit, reschedule hours) and the Information Officer come from **Evergro Portal Settings** |
| `/login` | The customer login | `portal/www/login.html` |
| `/offer/<campaign>`, `/quote/<name>?key=<key>` | The estimate flow and quote links | The portal app. The offer's own page ranks and its title and description come from the Campaign. Its steps and quote links are never indexed |
| `/site-map` | Every page in one list | Built from the same list as `sitemap.xml`, see [The site map](site-map.md) |

Menu and footer links, the **Get a free estimate** button, the footer address and the social links come from **Website Settings**. The brand colours and font are in one file, `portal/public/css/brand.css`. The font file is ours, so a visit sends nothing to Google.

## 2. The approval workflow for the blog

A **Blogger** writes and saves a Draft and chooses **Send for review**. A **Website Manager** reads it and chooses **Approve and publish**. Only a Website Manager can set a post to published, and the AI employee's user holds Blogger only, so its posts always wait for a person.

## 3. Messages from the contact form

A visitor fills in name, mobile number, email, message and a tick that lets us contact them. The form makes a **CRM Lead** with the source *Website contact form*, or adds a note to the lead that already has the same phone or email. Open **CRM** to read the message in the lead's notes. A person can send five messages an hour from one address, and a hidden field catches simple bots. Nothing in the logs holds a name, phone number or message. No email goes out, so check the CRM leads each working day.

## 4. What search engines see

- Every page has its own title and description, one main heading and a canonical address built from the site's `host_name`. At the cutover you change `host_name` and every canonical, the sitemap, the feed and the business data follow.
- `/sitemap.xml` lists the pages, the blog list, the categories and every published post. `/robots.txt` blocks only `/api/` and names the sitemap. `/rss.xml` is the blog feed.
- Titles are at most 60 characters and descriptions 120 to 160. The one table of what ranks and what does not is `RULES` in `portal/website/indexing.py`. Employee pages, customer pages, offer steps and quote links carry a `noindex` header, and so do error pages. `/login` and the offer pages rank.
- The home page carries the business's `LocalBusiness` data (name, phone in `+27` form, address, area, social links). The Google rating is added only when the daily Google job has a rating.
- `/estimate`, `/welcome`, `/shop`, `/cart`, `/checkout` and `/my-account` answer 410 Gone. The old blog post address answers one 301 to the new one.

## 5. Change the legal pages

1. Edit `portal/website/pages/privacy.html` or `terms-and-conditions.html`.
2. Change `POLICY_LAST_UPDATED` in `portal/website/policy.py`. It is the date shown at the top of both pages.
3. Run the tests and ask the owner to read the wording. These pages were written by developers, not by a lawyer, and must be read by the owner before launch.

![The terms and conditions page with a contents list and the last updated date](../images/guides/website-terms-light.webp)

## 6. Related pages

- [The site map](site-map.md)
- [Write a blog post](write-a-blog-post.md)
- [Send a quote link](send-a-quote-link.md)
- [Run a campaign offer](run-a-campaign-offer.md)
