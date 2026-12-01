---
title: Run a campaign offer
---
Staff set up an offer on an ERPNext **Campaign**. It gets its own public page, `/offer/<page address>`, and can be emailed with an **Email Campaign**.

## 1. Make the offer page

1. In Desk open **Campaign** (the readable name stays in Desk; only the page address is random) (`/app/campaign`) and click **+ Add Campaign**.
2. Under **Offer page** fill **Page address** (leave it empty: a long random address is made when you save, so nobody can guess the offer's page from its name. You can type your own, but anyone who guesses it can open the page), **Starts on** and **Ends on** (empty means always on), **Headline**, **Offer text**, a public **Hero image** and the **Button text** ("Get my price" when empty).
3. Under **Reward** choose the **Reward type** and its value. For a referral campaign choose **Referral discount**: **Referral discount per friend** and **Referral discount cap** then appear, and apply to friends who sign up through this campaign. Make one campaign for referrals and set them there. Other reward types do not show these two fields.
4. Save and open `/offer/<page address>`. The button opens WhatsApp with the offer named, or phones the office when no WhatsApp number is set.

![The offer page on a phone: the campaign name, a big headline, the reward in yellow, the offer text and a yellow Get my price button](../images/guides/offer-phone-light.webp)

![The offer page on a laptop with the headline, reward and button on the left](../images/guides/offer-laptop-light.webp)

Before **Starts on**, after **Ends on**, or for an address that does not exist, the page says the offer has ended and offers a call.

![The ended offer page: This offer has ended, and a Call us button](../images/guides/offer-ended-phone-light.webp)

## 2. Email the offer

1. Open **Email Template** **Evergro Campaign Offer** (`/app/email-template`) and click **Duplicate**. Name the copy after the campaign.
2. In the copy change the subject, the pill text, the headline, the paragraph and the button link (`https://erp.landscapers.evergro.co.za/offer/<page address>`). Keep the layout: it is built to stay readable on phones and in dark mode.
3. On the Campaign add a row under **Email Schedule** with the template and the day to send.
4. Make an **Email Campaign** for a Lead, a Contact or an Email Group. ERPNext sends on the schedule.

Every email ends with Frappe's **Unsubscribe from this campaign** link. People who unsubscribe are skipped from then on.

![The campaign email on a phone: green header with the Evergro name, Spring special pill, the headline, a short paragraph, one yellow Get my price button, and the unsubscribe link at the bottom](../images/guides/campaign-email-phone-light.webp)

## Offers for existing clients

Set **Audience** on the Campaign (under **Offer page**) to **Existing clients**. The offer then shows once, as a popup on Home, to a logged-in customer who switched on **Promotions** in their notification settings, inside the campaign's dates, and after they finished the first-login guide or closed it. **Not now** and the action button are both remembered for that person and offer. When a customer accepts, the **Quote follow-up agent** gets a ToDo to add the deal to the plan. A guest who opens the offer's page sees only "Log in to see this offer".

## Terms of an offer

Write the offer's full terms in the Campaign's **Terms** field (Desk > **Campaign** > **Offer page**). The offer page shows a **Terms** link that opens them, and the sign-up asks the visitor to tick **I accept the terms**. Each acceptance is saved as a note on the lead with the version, the date and the exact words. Editing the terms makes a new version, so a visitor with an old page open must reload before they can accept. The Spring special has draft terms that a lawyer must review before they go live. The ended-offer page shows no terms.

![The offer page on a phone, light theme. It has the real Evergro logo, the offer headline, one button and a Terms link, and it does not scroll.](../images/guides/offer-landing-phone-light.webp)
![The offer page on a phone, dark theme. It has the real Evergro logo, the offer headline, one button and a Terms link, and it does not scroll.](../images/guides/offer-landing-phone-dark.webp)
![The ended-offer page on a phone, light theme, with the button Get your price without the offer.](../images/guides/offer-ended-phone-light.webp)
![The ended-offer page on a phone, dark theme, with the button Get your price without the offer.](../images/guides/offer-ended-phone-dark.webp)
