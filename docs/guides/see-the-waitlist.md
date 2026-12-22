---
title: See the waitlist
---
A visitor whose property is outside every Route Zone still answers the questions, draws their lawn and leaves their details. They then see that we do not work in their area yet and that they are on the waitlist. The office finds every waiting person as a standard ERPNext **Lead** with the status **Waitlist** and their property as an Address, so it can choose the next zone from real demand.

To find it: Desk > **Lead**, filter **Status** = **Waitlist** (`/app/lead?status=Waitlist`).

## 1. Before you start

- The **Waitlist** status is one of the Lead's statuses. A migrate adds it (a Property Setter on the Lead's **Status** options).
- At least one Route Zone exists (see [Set up route zones](set-up-route-zones.md)). With no zone at all, every visitor is waitlisted.

## 2. What the visitor sees

1. The visitor enters the address, answers the questions and draws the lawn, as anyone does. The zone is checked when they press **Save** on the map, but they are not told yet.
2. Everyone leaves their details after drawing: name, mobile number, email and consent to be contacted, with no terms tick and no birthday. The form is the same inside and outside our zones, so nobody is told before the next screen. A pin outside every zone gets no price.
3. After **Send**, a short working-out moment ticks through "Checking your area", "Measuring your lawn" and "Working out your price" for at least 1.8 seconds while the request is saved.

<img src="../images/guides/offer-working-out-phone-light.webp" alt="The working-out moment on a phone: One moment, with Checking your area and Measuring your lawn ticked and Working out your price still turning">

4. The waitlist screen says "We're not in {suburb} yet.", thanks the visitor by first name, says they are on the waitlist and that we will contact them when we start near them. **Share with a neighbour** opens the phone's share sheet, or WhatsApp on a laptop, with the offer link. **Back to the offer** starts again. The **Support** menu stays in the header.

<img src="../images/guides/offer-waitlist-phone-light.webp" alt="The waitlist screen on a phone: a pin icon, We're not in Meyerton yet, the thank-you text, Share with a neighbour and Back to the offer, with Support at the top">

## 3. What the office gets

| Record | What it holds |
| :--- | :--- |
| **Lead** | Name, mobile number and email, source and **Campaign** both the offer's Campaign name (a **Lead Source** of that name is made when missing; a contact form lead has source **Website contact form**), status **Waitlist**. A person who asks again is found by phone (0821234567 and +27821234567 are the same number) or email: no second lead, only a new note, and the first **Campaign** stays while they wait. A waiting person whose pin lands inside an open area leaves the waitlist (status **Open**) and carries on with the normal sign-up. A lead that someone is already working on (any status except **Lead** and **Open**) keeps its status |
| **Notes** on the lead (its **Notes** table) | The offer, `Outcome: waitlist`, the address, the answers in the visitor's words, the pin, the areas in m² and the consent with its date and wording |
| **Address** | Type **Other**, line 1, the suburb as line 2, city, postal code, the pin and the drawn shapes, linked to the Lead in **Links**. Lawn, paving and beds areas are worked out on save. A second request for the same street and postal code updates its pin and shapes (unless **Verified by staff**); another street adds a second Address |

The Lead's form lists its Address in the side panel. You can also open Desk > **Address** and filter **Links** on the lead's name, or search the street. A waiting person's Address gets no Street View picture, so it costs no Google call; it gets one when it is linked to a Customer.

> Note: every offer request saves its Address this way, not only the waitlist. A priced or quoted request's Address is linked to its lead too.

## 4. See demand by area

Open Desk > search **Waitlist by area** (a report in the Evergro module, for Sales User, Sales Manager and System Manager). It shows one row for each postal code and suburb with waiting leads:

| Column | What it holds |
| :--- | :--- |
| **Postal code**, **Suburb** | From the Address (the suburb is Address Line 2) |
| **Leads** | How many leads wait there |
| **Lawn m²** | All their drawn lawn together |
| **Newest request** | When the newest Address there was last saved |
| **Monthly value (Essential weekly)** | An estimate: each lawn priced today as Essential every week, from the same Price List as the offer. A lawn we quote by hand counts 0 |
| **Open** | Opens the Lead list with exactly those leads |

**Status** is **Waitlist** by default, so a lead staff converted or moved on is left out; clear it to see every offer request by area. **From date** keeps only requests saved since that day. The busiest areas come first.

<img src="../images/guides/waitlist-by-area-report-light.webp" alt="The Waitlist by area report in Desk: three rows with postal code, suburb, leads, lawn m², newest request, monthly value and an Open link, and a total row">

## 5. When a zone opens over waiting people

When you save a Route Zone that is new, has a new boundary, or was just switched to active, the portal counts the Waitlist leads whose Address pin is inside it. If there are any, the **Quote follow-up agent** (Evergro Portal Settings) gets one ToDo on the zone: "2 people on the waitlist are inside {zone}." with **Open the zone** and **Open the leads**. Saving the zone again without changing its boundary makes no second ToDo. Nothing changes on the leads and no message is sent by itself.

> Warning: with no **Quote follow-up agent** set, no ToDo is made and an Error Log "Waitlist in a zone has no agent" says how many people wait inside the zone.

To tell them:

1. Open the Route Zone and press **Send area-open messages**.
2. Read the preview: each person's name, suburb and the channels we have for them (Email, WhatsApp), and whether this zone told them already. Nothing has been sent.
3. Press **Approve and send to N**. Each person who has not been told by this zone gets the **Area Opened** email and, when WhatsApp is switched on in Evergro Portal Settings, the `area_opened` WhatsApp. With WhatsApp off, a dry-run note is written on the lead instead. The zone's ToDo is closed.

<img src="../images/guides/area-open-preview-desk-light.webp" alt="The Send area-open messages dialog on a Route Zone in Desk: a table with the waiting person's name, suburb, channels Email and WhatsApp and the status Will be told, and the Approve and send button">

Pressing the button again sends to nobody who was already told. A person who was not in the preview (outside the zone, or no longer on the waitlist) is never sent to, even if the list is changed in the browser.

### The resume link

Each message holds a link like `/offer/standard?resume=<token>`. It opens the offer at the price with the person's own name, phone, email, address, pin and drawn shapes already filled in, so they only add a card. It gives no login and shows nothing else. The link works for the number of days in **Area-open link valid for (days)** in Evergro Portal Settings (30), and stops when the person has signed up or when a newer link is sent. Only a hash of the token is stored, and the copy of the email on the lead has the token taken out. Anyone who opens a wrong, old or used link sees "This link has expired or was already used" and a **Start again** button.

<img src="../images/guides/offer-resume-plan-phone-light.webp" alt="The offer on a phone opened from an area-open link: the price page with the person's package and monthly price already worked out">

Move each lead from **Waitlist** to **Open** when you start working with them, then follow up as with any lead. When a quote to the lead is accepted, ERPNext makes the Customer by itself and keeps the Address (see [Quote from a verified property](quote-from-a-verified-property.md)).

### What the person is told when they join

An offer request from a pin outside every zone sends **Waitlist Joined** (email) and `waitlist_joined` (WhatsApp) once: where we are not yet, how many neighbours have joined out of the number that opens an area (Evergro Portal Settings, **Neighbours needed to open an area**), and a link to the running referral offer, where a friend's first cut is free. A person who asks again gets nothing more. A person who is in range, or who writes through the contact form, gets **Enquiry Received** instead. Both emails are Notifications that ship off; switch them on in the Notification list when you have read them.

## 6. Related pages

- [Set up route zones](set-up-route-zones.md)
- [Run a campaign offer](run-a-campaign-offer.md)
- [Price the packages and write an offer's questions](price-packages-and-offer-questions.md)
