# WhatsApp messages as the customer sees them

Spec 068, Phases 3 and 4. Made from `portal/services/whatsapp/wording.py` with sample values. `*word*` shows bold on the phone. Every message ships switched off.

## Template messages

### welcome (utility)

> **Welcome to Evergro Landscapers**
>
> Hi Thandi,
>
> Thank you for choosing us. We are glad to have you.
>
> Your first visit is on Monday 4 January. Your plan is billed on the 15th.
>
> You can see your visits and invoices in your portal. No password needed: we email you a link to log in.
>
> _From your friendly neighbourhood landscapers_
>
> [ Log in to my portal ]

Buttons: Log in to my portal: opens this message's link.

### quote_sent (utility)

> **[PDF: Quote.pdf]**
>
> Hi Thandi,
>
> Here is your quote from Evergro Landscapers.
>
> Quote SAL-QTN-2026-00065 is ready. Accept it to start your plan.
>
> You can look through it and accept it on your phone. You do not need to log in.
>
> _From your friendly neighbourhood landscapers_
>
> [ View my quote ]

Buttons: View my quote: opens this message's link.

### visit_tomorrow (utility)

> **Your visit is tomorrow**
>
> Hi Thandi,
>
> Your visit is tomorrow between 07:00 and 12:00. Please make sure the crew can get in.
>
> Need to skip this one? You can do it from the button below.
>
> See you then.
>
> _From your friendly neighbourhood landscapers_
>
> [ See or skip my visit ]

Buttons: See or skip my visit: opens this message's link.

### visit_done (utility)

> **Your visit is done**
>
> Hi Thandi,
>
> Sipho and Zanele finished at 09:10. See the before and after photos.
>
> If something is not right, reply here and tell us. Thank you.
>
> _From your friendly neighbourhood landscapers_
>
> [ See my visit ]

Buttons: See my visit: opens this message's link.

### visit_done_review (marketing)

> **Your visit is done**
>
> Hi Thandi,
>
> Sipho and Zanele finished at 09:10.
>
> Happy with the work? A short Google review helps other people near you find us. Thank you.
>
> _Reply STOP to stop these messages_
>
> [ See my visit ]
> [ Rate us on Google ]

Buttons: See my visit: opens this message's link; Rate us on Google: opens the company's Google review page.

### visit_moved (utility)

> **About your visit**
>
> Hi Thandi,
>
> We have moved your visit as you asked. Your new date is Wednesday 23 December.
>
> If the date does not suit you, reply here and we will help. Thank you.
>
> _From your friendly neighbourhood landscapers_
>
> [ See my visit ]

Buttons: See my visit: opens this message's link.

### visit_skipped (utility)

> **About your visits**
>
> Hi Thandi,
>
> We have skipped your Wednesday 23 December visit as you asked. Your price does not change.
>
> You can see what is coming up in your portal. Thank you.
>
> _From your friendly neighbourhood landscapers_
>
> [ Open my portal ]

Buttons: Open my portal: opens this message's link.

### payment_link (utility)

> **Your invoice is ready**
>
> Hi Thandi,
>
> Invoice IN-0042 for R850 is ready. Please pay by Friday 1 January.
>
> If you have already paid, thank you, and please ignore this.
>
> _From your friendly neighbourhood landscapers_
>
> [ View or pay invoice ]

Buttons: View or pay invoice: opens this message's link.

### payment_received (utility)

> **We have your payment**
>
> Hi Thandi,
>
> Thank you. We have your payment of R850 for invoice IN-0042.
>
> There is nothing more you need to do.
>
> _From your friendly neighbourhood landscapers_
>
> [ See my payments ]

Buttons: See my payments: opens this message's link.

### payment_failed (utility)

> **Your card payment did not go through**
>
> Hi Thandi,
>
> Your card was declined for invoice IN-0042 (R850). Please pay now or add another card.
>
> If you have already paid, thank you, and please ignore this. If you need help, reply here.
>
> _From your friendly neighbourhood landscapers_
>
> [ Pay now ]

Buttons: Pay now: opens this message's link.

### card_expiring (utility)

> **Your card is about to expire**
>
> Hi Thandi,
>
> Your Visa ending 4242 expires at the end of January. Add a new card to avoid a failed payment.
>
> It takes about a minute. Thank you.
>
> _From your friendly neighbourhood landscapers_
>
> [ Update my card ]

Buttons: Update my card: opens this message's link.

### plan_changed (utility)

> **Your plan has changed**
>
> Hi Thandi,
>
> Your plan at 14 Protea Road is now R850 a month from your next invoice.
>
> There is nothing you need to do. If you did not expect this, reply here and we will help.
>
> _From your friendly neighbourhood landscapers_
>
> [ See my plan ]

Buttons: See my plan: opens this message's link.

### plan_paused (utility)

> **Your pause is booked**
>
> Hi Thandi,
>
> Your plan at 14 Protea Road is paused from 1 January until 1 March.
>
> There is nothing you need to do. If you did not ask for this, reply here and we will help.
>
> _From your friendly neighbourhood landscapers_
>
> [ See my plan ]

Buttons: See my plan: opens this message's link.

### plan_resume_reminder (utility)

> **Your plan restarts soon**
>
> Hi Thandi,
>
> Your plan at 14 Protea Road restarts on Monday 1 March.
>
> If we do not hear from you, your plan restarts on that date.
>
> _From your friendly neighbourhood landscapers_
>
> [ Confirm the date ]

Buttons: Confirm the date: opens this message's link.

### waitlist_joined (marketing)

> **You are on our waitlist**
>
> Hi Thandi,
>
> We do not cut lawns in Auckland Park yet. So far 2 of 8 neighbours have joined.
>
> Do you know a neighbour who would like us to come too? Send them this message or the link in the button.
>
> We will message you when we start in your area.
>
> _Reply STOP to stop these messages_
>
> [ Open the link ]

Buttons: Open the link: opens this message's link.

### area_opened (marketing)

> **Good news from Evergro Landscapers**
>
> Hi Thandi,
>
> You asked us to tell you when we start in your area.
>
> We now cut lawns in Auckland Park and your price is ready.
>
> Your details are already filled in, so it only takes a minute.
>
> _Reply STOP to stop these messages_
>
> [ Get my price ]

Buttons: Get my price: opens this message's link.

### security_new_device (utility)

> **New login to your portal**
>
> Hi Thandi,
>
> Someone just logged in to your Evergro portal from a new device.
>
> It was on iPhone Safari on Tuesday 22 December at 09:12.
>
> If it was you, there is nothing to do.
>
> If it was not, reset your password now and then call us.
>
> _From your friendly neighbourhood landscapers_
>
> [ Reset my password ]

Buttons: Reset my password: opens /login?forgot=1.

### security_password_changed (utility)

> **Your password was changed**
>
> Hi Thandi,
>
> The password for your Evergro portal was just changed.
>
> This was on Tuesday 22 December at 09:12.
>
> If it was you, there is nothing to do.
>
> If it was not, reset your password now and then call us.
>
> _From your friendly neighbourhood landscapers_
>
> [ Reset my password ]

Buttons: Reset my password: opens /login?forgot=1.

### quote_follow_up_day_1 (marketing)

> Hi Thandi, it's Ntando from Evergro Landscapers.
>
> I just want to make sure the quote I sent on Tuesday 15 December for your yard reached you.
>
> Is there anything I can explain or change?
>
> _Reply STOP to stop these messages_
>
> [ Change something ]
> [ Not now ]
> [ View my quote ]

Buttons: Change something: quick reply; Not now: quick reply; View my quote: opens this message's link.

### quote_follow_up_day_1_team (marketing)

> Hi Thandi, it's the Evergro Landscapers team.
>
> We just want to make sure the quote we sent on Tuesday 15 December for your yard reached you.
>
> Is there anything we can explain or change?
>
> _Reply STOP to stop these messages_
>
> [ Change something ]
> [ Not now ]
> [ View my quote ]

Buttons: Change something: quick reply; Not now: quick reply; View my quote: opens this message's link.

### quote_follow_up_day_3 (marketing)

> Hi Thandi, it's Ntando from Evergro again.
>
> Is your quote for *R850* right for you? If you would like another plan, size or day, tell me and I will look at it.
>
> If you are happy with it, you can accept it on your phone.
>
> _Reply STOP to stop these messages_
>
> [ Change something ]
> [ Not now ]
> [ View my quote ]

Buttons: Change something: quick reply; Not now: quick reply; View my quote: opens this message's link.

### quote_follow_up_day_3_team (marketing)

> Hi Thandi, it's the Evergro team again.
>
> Is your quote for *R850* right for you? If you would like another plan, size or day, tell us and we will look at it.
>
> If you are happy with it, you can accept it on your phone.
>
> _Reply STOP to stop these messages_
>
> [ Change something ]
> [ Not now ]
> [ View my quote ]

Buttons: Change something: quick reply; Not now: quick reply; View my quote: opens this message's link.

### quote_follow_up_day_7 (marketing)

> Hi Thandi, it's Ntando from Evergro. This is my last message about your quote.
>
> Quote SAL-QTN-2026-00065 for your yard stays open until Thursday 14 January 2027. If the time is not right, that is completely fine.
>
> Thank you for giving us the chance.
>
> _Reply STOP to stop these messages_
>
> [ Change something ]
> [ Not now ]
> [ View my quote ]

Buttons: Change something: quick reply; Not now: quick reply; View my quote: opens this message's link.

### quote_follow_up_day_7_team (marketing)

> Hi Thandi, it's the Evergro team. This is our last message about your quote.
>
> Quote SAL-QTN-2026-00065 for your yard stays open until Thursday 14 January 2027. If the time is not right, that is completely fine.
>
> Thank you for giving us the chance.
>
> _Reply STOP to stop these messages_
>
> [ Change something ]
> [ Not now ]
> [ View my quote ]

Buttons: Change something: quick reply; Not now: quick reply; View my quote: opens this message's link.

## After a tap: The person who made the quote is known ("I")

### Change something, with the published form

**Customer:** taps [ Change something ]

**Evergro:**

> Of course, Thandi. Tell me what you would like to change on quote SAL-QTN-2026-00065 and I will look at it.
>
> _It takes less than a minute_
>
> [ Open the form ]

The form, one screen titled **Change my quote**:

- Heading: What would you like to change?
- Tick all that apply (required, tick boxes):
  - The plan: Essential, Standard or Premium
  - How often we come: Weekly or every two weeks
  - The size: The area we quoted for
  - The day: The day of the week that suits you
  - The extras: Add something or take it out
  - Something else: Tell us in your own words below
- In your own words (optional). Help text: For example: every two weeks instead of weekly.
- Best way to reach you (required): WhatsApp, Phone call, Email
- Button: Send my request

**Customer:** ticks The plan and The day, picks Phone call, sends

**Evergro:**

> Thank you, Thandi. I have your request to change the plan, the day on quote SAL-QTN-2026-00065. I will look at it and come back to you by phone.

Only "Something else" ticked:

**Evergro:**

> Thank you, Thandi. I have your request about quote SAL-QTN-2026-00065. I will look at it and come back to you here on WhatsApp.

### Change something, without a published form

**Customer:** taps [ Change something ]

**Evergro:**

> Of course, Thandi. What would you like to change on quote SAL-QTN-2026-00065? For example the plan, how often we come, the size, the day or the extras. Type it here in one message and I will look at it.

**Customer:** types, with or without swiping: "Every two weeks please"

**Evergro:**

> Thank you, Thandi. I have your message about quote SAL-QTN-2026-00065. I will look at it and come back to you here.

### Not now

**Customer:** taps [ Not now ]

**Evergro:**

> No problem, Thandi, and thank you for telling me. What is the main reason? It helps me quote better next time.
>
> [ Choose a reason ]

The list, section **Main reason**:

- Too expensive: It costs more than I want to spend
- Found someone else: I have chosen another company
- Not needed now: Maybe later
- Wrong scope: The work on the quote is not what I need
- Something else: None of these

**Customer:** picks **Too expensive**

**Evergro:**

> Thank you for being honest, Thandi. I have closed quote SAL-QTN-2026-00065 for now. A smaller plan, or a visit every two weeks, may suit you better. Would you like me to look at it?
>
> [ Change my quote ]
> [ No, thank you ]

**Customer:** picks **Found someone else**

**Evergro:**

> Thank you for telling me, Thandi. I have closed quote SAL-QTN-2026-00065. I hope it goes well, and you are welcome to message me if you ever need us. If you change your mind, you can open it again from your quote link until Thursday 14 January 2027.

**Customer:** picks **Not needed now**

**Evergro:**

> That is fine, Thandi. I have closed quote SAL-QTN-2026-00065. When you are ready, send me a message here and I will help you. If you change your mind, you can open it again from your quote link until Thursday 14 January 2027.

**Customer:** picks **Wrong scope**

**Evergro:**

> Sorry I did not get it right, Thandi. I have closed quote SAL-QTN-2026-00065 for now. Would you like to tell me what you need, so that I can change it?
>
> [ Change my quote ]
> [ No, thank you ]

**Customer:** picks **Something else**

**Evergro:**

> Thank you, Thandi. I have closed quote SAL-QTN-2026-00065. If you would like to tell me more, just type it here. I will read it. If you change your mind, you can open it again from your quote link until Thursday 14 January 2027.

For a once-off quote the middle sentence of "Too expensive" is: Leaving something out, or doing it in parts, may suit you better.

**Customer:** taps [ Change my quote ]

The quote opens again and the conversation goes on as under "Change something".

**Customer:** taps [ No, thank you ]

**Evergro:**

> Thank you for your time, Thandi. You are welcome to message me any time.

### The quote is accepted or closed

**Customer:** taps any button

**Evergro:**

> Hi Thandi, quote SAL-QTN-2026-00065 is already accepted or closed. If you need something, just type it here and I will help.

### The quote has run out

**Customer:** taps [ Change something ]

**Evergro:**

> Quote SAL-QTN-2026-00065 has run out, Thandi, but that is easy to fix. Tell me here what you need and I will make you a new one.

## After a tap: Nobody made the quote ("we")

### Change something, with the published form

**Customer:** taps [ Change something ]

**Evergro:**

> Of course, Thandi. Tell us what you would like to change on quote SAL-QTN-2026-00065 and we will look at it.
>
> _It takes less than a minute_
>
> [ Open the form ]

The form, one screen titled **Change my quote**:

- Heading: What would you like to change?
- Tick all that apply (required, tick boxes):
  - The plan: Essential, Standard or Premium
  - How often we come: Weekly or every two weeks
  - The size: The area we quoted for
  - The day: The day of the week that suits you
  - The extras: Add something or take it out
  - Something else: Tell us in your own words below
- In your own words (optional). Help text: For example: every two weeks instead of weekly.
- Best way to reach you (required): WhatsApp, Phone call, Email
- Button: Send my request

**Customer:** ticks The plan and The day, picks Phone call, sends

**Evergro:**

> Thank you, Thandi. We have your request to change the plan, the day on quote SAL-QTN-2026-00065. We will look at it and come back to you by phone.

Only "Something else" ticked:

**Evergro:**

> Thank you, Thandi. We have your request about quote SAL-QTN-2026-00065. We will look at it and come back to you here on WhatsApp.

### Change something, without a published form

**Customer:** taps [ Change something ]

**Evergro:**

> Of course, Thandi. What would you like to change on quote SAL-QTN-2026-00065? For example the plan, how often we come, the size, the day or the extras. Type it here in one message and we will look at it.

**Customer:** types, with or without swiping: "Every two weeks please"

**Evergro:**

> Thank you, Thandi. We have your message about quote SAL-QTN-2026-00065. We will look at it and come back to you here.

### Not now

**Customer:** taps [ Not now ]

**Evergro:**

> No problem, Thandi, and thank you for telling us. What is the main reason? It helps us quote better next time.
>
> [ Choose a reason ]

The list, section **Main reason**:

- Too expensive: It costs more than I want to spend
- Found someone else: I have chosen another company
- Not needed now: Maybe later
- Wrong scope: The work on the quote is not what I need
- Something else: None of these

**Customer:** picks **Too expensive**

**Evergro:**

> Thank you for being honest, Thandi. We have closed quote SAL-QTN-2026-00065 for now. A smaller plan, or a visit every two weeks, may suit you better. Would you like us to look at it?
>
> [ Change my quote ]
> [ No, thank you ]

**Customer:** picks **Found someone else**

**Evergro:**

> Thank you for telling us, Thandi. We have closed quote SAL-QTN-2026-00065. We hope it goes well, and you are welcome to message us if you ever need us. If you change your mind, you can open it again from your quote link until Thursday 14 January 2027.

**Customer:** picks **Not needed now**

**Evergro:**

> That is fine, Thandi. We have closed quote SAL-QTN-2026-00065. When you are ready, send us a message here and we will help you. If you change your mind, you can open it again from your quote link until Thursday 14 January 2027.

**Customer:** picks **Wrong scope**

**Evergro:**

> Sorry we did not get it right, Thandi. We have closed quote SAL-QTN-2026-00065 for now. Would you like to tell us what you need, so that we can change it?
>
> [ Change my quote ]
> [ No, thank you ]

**Customer:** picks **Something else**

**Evergro:**

> Thank you, Thandi. We have closed quote SAL-QTN-2026-00065. If you would like to tell us more, just type it here. We will read it. If you change your mind, you can open it again from your quote link until Thursday 14 January 2027.

For a once-off quote the middle sentence of "Too expensive" is: Leaving something out, or doing it in parts, may suit you better.

**Customer:** taps [ Change my quote ]

The quote opens again and the conversation goes on as under "Change something".

**Customer:** taps [ No, thank you ]

**Evergro:**

> Thank you for your time, Thandi. You are welcome to message us any time.

### The quote is accepted or closed

**Customer:** taps any button

**Evergro:**

> Hi Thandi, quote SAL-QTN-2026-00065 is already accepted or closed. If you need something, just type it here and we will help.

### The quote has run out

**Customer:** taps [ Change something ]

**Evergro:**

> Quote SAL-QTN-2026-00065 has run out, Thandi, but that is easy to fix. Tell us here what you need and we will make you a new one.

## What staff read

- ToDo: Thandi Mokoena answered your WhatsApp and wants to change quote SAL-QTN-2026-00065. To change: the plan, the day. In their words: "Fridays". Reach them: Phone call. Change the quote, send it again and let them know. We told them you would come back to them.
- ToDo, more words after a no: Thandi Mokoena said more about why your quote SAL-QTN-2026-00065 is not for them: "I wanted paving". Please read it and answer if it needs an answer.
- ToDo: Thandi Mokoena answered our WhatsApp and wants to change quote SAL-QTN-2026-00065. To change: the plan, the day. In their words: "Fridays". Reach them: Phone call. This quote has no maker, so please take it. Change the quote, send it again and let them know. We told them we would come back to them.
- ToDo, more words after a no: Thandi Mokoena said more about why quote SAL-QTN-2026-00065 is not for them: "I wanted paving". Please read it and answer if it needs an answer.
- ToDo, words about a quote already accepted or closed: Thandi Mokoena wrote on WhatsApp about quote SAL-QTN-2026-00065: "Can the crew come earlier". Please read it and answer.
- Comment on a decline: Thandi Mokoena said not now to quote SAL-QTN-2026-00065 on WhatsApp. Reason: Too expensive.
