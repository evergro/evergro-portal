---
title: Run a campaign offer
---
Staff set up an offer on an ERPNext **Campaign**. It gets its own public page, `/offer/<page address>`, and can be emailed with an **Email Campaign**.

## 1. Make the offer page

1. In Desk open **Campaign** (the readable name stays in Desk; only the page address is random) (`/app/campaign`) and click **+ Add Campaign**.
2. Under **Offer page** fill **Page address** (leave it empty: a long random address is made when you save, so nobody can guess the offer's page from its name. You can type your own, but anyone who guesses it can open the page), **Starts on** and **Ends on** (empty means always on), **Headline**, **Offer text**, a public **Hero image** and the **Button text** ("Get my price" when empty).
3. Under **Reward** choose the **Reward type** and its value. For a referral campaign choose **Referral discount**: **Referral discount per friend** and **Referral discount cap** then appear, and apply to friends who sign up through this campaign. Make one campaign for referrals and set them there. Other reward types do not show these two fields.
4. Save and open `/offer/<page address>`. The button opens WhatsApp with the offer named, or phones the office when no WhatsApp number is set.

On a phone the offer fills the screen as a story: the picture behind, **Support** and **Skip** (straight to the address step) at the top, and at the bottom the headline, reward, text, Google rating, button, terms and a short footer line. A laptop keeps the offer beside the picture.

![The offer on a phone filling the screen: Support and Skip, E2E offer, Your first cut is on us, 15% off, the Google rating, Get my price, Terms and conditions and the footer line](../images/guides/offer-landing-phone-light.webp)

![The offer page on a laptop with the headline, reward and button on the left](../images/guides/offer-laptop-light.webp)

Before **Starts on**, after **Ends on**, or for an address that does not exist, the visitor lands on the standard page (`/offer/standard`) instead.

A Campaign with a **Hero image** shows it clean beside the offer, with no tint or text over it. Without one, a laptop shows a clean brand panel of mowing stripes. The landing page never shows the packages; they come after the visitor has answered the questions and drawn the lawn.

![The offer with a hero image on a small phone: the image behind a dark green shade, the headline, 15% off, the Google rating and Get my price](../images/guides/offer-hero-phone-small-light.webp)

An offer for **Existing clients** shows a guest only "Log in to see this offer".

![The members-only page on a phone: Log in to see this offer and a Log in button](../images/guides/offer-members-phone-small-light.webp)

The **Support** menu in the header has the same **Call us** and **WhatsApp us** options as the portal's Support tab.

## 2. Email the offer

1. Open **Email Template** **Evergro Campaign Offer** (`/app/email-template`) and click **Duplicate**. Name the copy after the campaign.
2. In the copy change the subject, the pill text, the headline, the paragraph and the button link (write it as `{{ frappe.utils.get_url('/offer/<page address>') }}`, so it follows the site's `host_name` and never names a host). Keep the layout: it is built to stay readable on phones and in dark mode.
3. On the Campaign add a row under **Email Schedule** with the template and the day to send.
4. Make an **Email Campaign** for a Lead, a Contact or an Email Group. ERPNext sends on the schedule.

Every email ends with Frappe's **Unsubscribe from this campaign** link. People who unsubscribe are skipped from then on.

![The campaign email on a phone: green header with the Evergro name, Spring special pill, the headline, a short paragraph, one yellow Get my price button, and the unsubscribe link at the bottom](../images/guides/campaign-email-phone-light.webp)

## Google rating on the offer page

The offer page, the waitlist screen and the landing page `/` show Evergro's Google star rating and number of reviews; the landing page also quotes up to three recent 4 and 5 star reviews, with "Posted on Google" and a link to all reviews. It shows only when the default Company has a **Google place ID** (Desk > **Company** > **Customer portal**, find the ID with Google's Place ID Finder) and Google billing is on for the Maps key (spec 038): a daily job then reads the rating and keeps it for 26 hours. Without it nothing shows and the pages load as before.

<img src="../images/guides/offer-rating-phone-light.webp" alt="The E2E offer page on a phone: the headline Your first cut is on us, 15% off, Sign up before the end of the month, then five yellow stars, 4.8 and 37 Google reviews above the Get my price button">

## Offers for existing clients

Set **Audience** on the Campaign (under **Offer page**) to **Existing clients**. The offer then shows once, as a popup on Home, to a logged-in customer who switched on **Promotions** in their notification settings, inside the campaign's dates, and after they finished the first-login guide or closed it. **Not now** and the action button are both remembered for that person and offer. An offer for existing clients may only hold deals that change the plan by themselves, or the Campaign does not save: **Free add-on** with an item from **Offer Add-ons** (the add-on joins the plan, its first month free), or **Percent off first month** with a **Package** (the plan moves to that package, priced from the verified drawing, with the percent off the first month of the new lines). When a customer accepts, the popup shows the new price a month and asks **Yes, add it**; the Subscription then has the new rows and a comment saying what changed. Staff can remove a row in Desk; the portal has no undo. A plan made before area prices, or a property whose drawing is not verified, cannot be upgraded by itself: the **Quote follow-up agent** gets a ToDo instead, as for an offer with no deals. A guest who opens the offer's page sees only "Log in to see this offer".

## Terms of an offer

Write the offer's full terms in the Campaign's **Terms** field (Desk > **Campaign** > **Offer page**). The offer page shows a **Terms and conditions** link that opens them, and the sign-up asks the visitor to tick **I accept the terms**. Each acceptance is saved as a note on the lead with the version, the date and the exact words. Editing the terms makes a new version, so a visitor with an old page open must reload before they can accept. The Spring special has draft terms that a lawyer must review before they go live. The ended-offer page shows no terms.

![The offer filling a phone screen, light theme: Skip at the top, the headline, reward, Get my price and Terms and conditions](../images/guides/offer-landing-phone-light.webp)
![The offer filling a phone screen, dark theme: Skip at the top, the headline, reward, Get my price and Terms and conditions](../images/guides/offer-landing-phone-dark.webp)
![The standard prices page on a phone, light theme: Your lawn, priced, Get my price and Terms and conditions](../images/guides/offer-standard-phone-light.webp)
![The standard prices page on a phone, dark theme: Your lawn, priced, Get my price and Terms and conditions](../images/guides/offer-standard-phone-dark.webp)
