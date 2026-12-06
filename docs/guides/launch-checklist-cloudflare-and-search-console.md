---
title: Launch checklist for Cloudflare and Search Console
---
This is the owner's list for after the website moved to the ERP. Part 1 sets up Cloudflare so it never gets in the way of the site. Part 2 tells Google about the new site. Do the steps in order. Each step says what you should see afterwards. Nothing here needs a password in a file: you log in to each service yourself.

> **Note:** Names of buttons change from time to time. If a button has moved, search the page for the setting name in bold.

## 1. Before you start

- You can log in to Cloudflare for `evergro.co.za` and to Google Search Console with the Google account that owns the site.
- The site answers at `https://landscapers.evergro.co.za` (open it and check).
- Phone or laptop both work. A laptop is easier.

## 2. Cloudflare

### 2.1 Clear the old pages from Cloudflare's memory

Cloudflare may still hold copies of the old WordPress pages and the old `robots.txt`.

1. Log in at `dash.cloudflare.com` and click the domain **evergro.co.za**.
2. In the left menu click **Caching**, then **Configuration**.
3. Click **Purge Everything**, then confirm.
4. Wait one minute. Open `https://landscapers.evergro.co.za/robots.txt` in a private window.

You should see a short file that has `Disallow: /api/` and a `Sitemap:` line with `sitemap.xml`. If you still see `wp-admin` or `sitemap_index.xml`, purge again and wait five minutes.

### 2.2 Stop Cloudflare adding its own robots.txt text

Cloudflare can paste a long list of AI bot rules at the top of `robots.txt`. Our site does not write them.

1. In the left menu click **Security**, then **Settings** (it may be called **Bots**).
2. Find **Manage AI crawlers**, **Block AI bots** or **AI Crawl Control**. Turn off **Managed robots.txt** (also called **Content Signals Policy**).
3. Purge the cache again (step 2.1) and open `robots.txt`.

You should see no "Cloudflare Managed content" block. If you want to block AI bots on purpose, leave it on. It does not hurt Google ranking.

### 2.3 Turn off three features that change our pages

1. Click **Speed**, then **Optimization**, then **Content Optimization**.
2. Turn **Rocket Loader** off. It delays our scripts and can break the login and the offer pages.
3. Turn off **Auto Minify** for HTML, CSS and JavaScript if you see it. (Cloudflare has removed it on some plans. If it is gone, skip it.)
4. Click **Scrape Shield** (it may sit under **Security**) and turn **Email Address Obfuscation** off. It hides our email address from Google.

You should see all three switches grey (off). Purge the cache once more.

### 2.4 Encryption

1. Click **SSL/TLS**, then **Overview**.
2. Choose **Full (strict)**.
3. Click **Edge Certificates**. Turn on **Always Use HTTPS**.
4. Leave **HSTS** alone. The website already sends it. Turning it on in Cloudflare too does nothing useful and is hard to undo.

You should see **Full (strict)** selected. Then open `http://landscapers.evergro.co.za` and see it jump to `https://`.

### 2.5 Do not cache pages, do cache pictures and styles

1. Click **Caching**, then **Cache Rules**, then **Create rule**.
2. Name it `Never cache pages or the API`. Under **When incoming requests match**, choose **Custom filter expression** and paste: `(starts_with(http.request.uri.path, "/api")) or (starts_with(http.request.uri.path, "/app")) or (starts_with(http.request.uri.path, "/portal")) or (starts_with(http.request.uri.path, "/login")) or (starts_with(http.request.uri.path, "/quote")) or (starts_with(http.request.uri.path, "/offer")) or (starts_with(http.request.uri.path, "/private")) or (starts_with(http.request.uri.path, "/socket.io"))`.
3. Under **Then**, choose **Bypass cache**. Click **Deploy**.
4. Do not add a rule that caches HTML pages. The website sends its own cache rules. Cloudflare already caches files under `/assets/`.

You should see the rule listed and switched on.

### 2.6 Let the webhooks through

Paystack, WhatsApp and the phone system call our server on their own. Cloudflare's bot protection can block them.

1. Click **Security**, then **WAF**, then **Custom rules**, then **Create rule**.
2. Name it `Allow webhooks`. Use **Edit expression** and paste: `(http.request.uri.path eq "/api/method/frappe_paystack.api.paystack_webhook") or (starts_with(http.request.uri.path, "/api/method/frappe_whatsapp.utils.webhook")) or (starts_with(http.request.uri.path, "/api/method/freepbx.api"))`.
3. Choose **Skip**. Tick **All remaining custom rules**, **Rate limiting rules** and **Super Bot Fight Mode rules** (names vary). Click **Deploy**.
4. Make the rule the first one in the list.
5. Ask the developer to send one Paystack test event and one WhatsApp test message, and look in **Security**, **Events** that none was blocked.

You should see no blocked event for those paths. If the phone system uses a different path, add it to the expression. The developer knows the exact paths.

### 2.7 The `www.landscapers` address

Cloudflare's free certificate covers `evergro.co.za` and `*.evergro.co.za`, one level only. `www.landscapers.evergro.co.za` has two levels, so it is not covered. If the address is orange (proxied), a visitor gets a security error. Our own server has a certificate that does list `www.landscapers`.

1. Click **DNS**, then **Records**.
2. Find the record named `www.landscapers`. Look at the **Proxy status** column.
3. If it shows an orange cloud, click **Edit**, click the cloud so it turns grey (**DNS only**), and **Save**.
4. Wait five minutes. Open `https://www.landscapers.evergro.co.za`.

You should see the page jump to `https://landscapers.evergro.co.za/`, with no security warning. (On 6 December 2026 it already did this from our check: the record was already grey.) The other choice is to buy Cloudflare's Advanced Certificate Manager (paid, per month). We recommend grey, because it is free and already works.

### 2.8 Review the DNS records

1. In **DNS**, **Records**, read every line.
2. `landscapers` should be an `A` (and maybe `AAAA`) record pointing at the server, orange cloud.
3. There must be no `erp.landscapers` record after the old address is retired. Delete it when the developer says its 24 to 48 hours are over.
4. Keep the `TXT` record that starts with `google-site-verification`. Search Console needs it.
5. Keep the mail records (`MX`, `TXT` for SPF, DKIM and DMARC). Do not touch them.

You should see no record you cannot explain. Ask before deleting anything.

## 3. Google Search Console

### 3.1 Check the property

1. Go to `search.google.com/search-console` and sign in.
2. Click the property name at the top left. Look for a **Domain** property: `evergro.co.za` (it has no `https://`).
3. If it is there and has data, go to 3.2. If not, click **Add property**, choose **Domain**, type `evergro.co.za`, click **Continue**.
4. Google shows a `TXT` record. In Cloudflare, **DNS**, **Add record**: type `TXT`, name `@`, paste the text, **Save**. Back in Search Console, click **Verify**.

You should see "Ownership verified". It may take a few minutes.

### 3.2 Send the sitemap

1. In the left menu click **Sitemaps**.
2. Under the list of submitted sitemaps, if you see `sitemap_index.xml`, click it, then the three dots, then **Remove sitemap**. It belongs to the old WordPress site.
3. In **Add a new sitemap**, type `sitemap.xml` and click **Submit**.

You should see **Status: Success** within a few minutes, with the number of pages found (about 15 plus one for each blog post and offer). If it says **Couldn't fetch**, wait an hour and press the sitemap again.

### 3.3 Ask Google to look at each page

Do this for each address in [the site map](site-map.md): `/`, `/services`, `/about`, `/projects`, `/contact`, `/blog`, `/login`, `/privacy`, `/terms-and-conditions`, `/site-map`, every offer and a few blog posts.

1. Paste the full address into the bar at the top (**Inspect any URL**) and press Enter.
2. Wait for the result. If you see **URL is on Google**, you are done.
3. If you see **URL is not on Google**, click **Test live URL**, then **Request indexing**.

You should see "Indexing requested". Google lets you request about ten a day, so spread it over a few days.

### 3.4 Check the pages we do not want

1. Inspect `https://landscapers.evergro.co.za/portal/home` and `https://landscapers.evergro.co.za/app`.
2. Click **Test live URL**.

You should see "Excluded by 'noindex' tag" or a redirect to the login page. Both are right.

### 3.5 The old estimate page

1. Click **Performance**, **Search results**. Set the date range to **Last 16 months**.
2. Click **+ New**, **Page**, choose **URL contains**, type `/estimate`, **Apply**.

You should see how many people came from Google to `/estimate`. If it is many, tell the developer: the page answers "gone" (410) on purpose, and the estimate now lives at the offer page. If you see a few, do nothing.

### 3.6 The reports to read

1. **Pages** (under **Indexing**): lists what is on Google and why other pages are not. The reasons "Excluded by noindex", "Page with redirect" and "Not found (404)" for old WordPress addresses are normal at first. A **Server error (5xx)** is not: tell the developer.
2. **Core Web Vitals**: shows speed on phones and laptops. It needs 28 days of data, so it is empty at first.
3. **Performance**: click **Export**, **Download CSV**, once a week for the first month. Keep the files.

### 3.7 Test the page data

1. Open `search.google.com/test/rich-results`.
2. Paste `https://landscapers.evergro.co.za/` and click **Test URL**. Do the same for one blog post and one offer page.

You should see **LocalBusiness** found on the home page, **Article** on a post and **Service** on an offer, with no red errors. Yellow warnings are fine.

### 3.8 Google Business Profile

1. Open `business.google.com` and choose Evergro Landscapers.
2. Click **Edit profile**, then **Business information**, then **Website**.
3. Type `https://landscapers.evergro.co.za` and save.

You should see the new address under the business name. Google may take a day or two to show it.

### 3.9 Bing

1. Open `www.bing.com/webmasters` and sign in.
2. Click **Import from Google Search Console** and follow the prompts.

You should see the site and its sitemap listed within a day.

## 4. What to watch in the first two weeks

| When | What to look at | A good sign | Tell the developer if |
| :--- | :--- | :--- | :--- |
| Day 1 | `robots.txt` and the sitemap open | Both open and look right | Either is missing or old |
| Day 2 | **Sitemaps** | Success and a page count | An error |
| Days 3 to 7 | **Pages** | Pages on Google go up | Pages are "Server error" or "Blocked by robots.txt" |
| Day 7 | **Performance** | Impressions and clicks continue near the WordPress levels | A sharp drop for the home page or services |
| Day 14 | **Pages** and **Performance** | Most of the site is on Google; the old WordPress addresses drop out | A good page is "Excluded" |

Rankings can move for a few weeks after a site moves. A small dip is normal. A big, lasting dip is not.

## 5. Related pages

- [The site map](site-map.md)
- [How the website is put together](how-the-website-is-put-together.md)
