export type VisitStatus = "Completed" | "Upcoming" | "Skipped" | "Rescheduled";

// Optional fields come as null when the visit has no value
export interface Visit {
  id: string;
  date: string;
  isoDate: string;
  month: string;
  day: number;
  timeWindow: string;
  property: string;
  service: string;
  status: VisitStatus;
  // Where an Upcoming visit really is (spec 072): its day passed and the office has not closed it, or the crew is there
  progress: "confirming" | "arrived" | null;
  // Still to happen, or happening now
  isAhead: boolean;
  arrival?: string | null;
  finish?: string | null;
  summary?: string | null;
  notes?: string | null;
  reason?: string | null;
  newDate?: string | null;
  newVisitId?: string | null;
  beforePhoto?: string | null;
  afterPhoto?: string | null;
  tasks?: string[];
  team?: string | null;
  teamNote?: string | null;
  // Skip and Ask to move (spec 042): what the server allows now, the dates offered, and the customer's request
  canSkip: boolean;
  canReschedule: boolean;
  rescheduleDates: RescheduleDate[];
  request: VisitRequest | null;
  // Held for an overdue invoice (spec 069): "active" now, "passed" for a day that went by on hold
  hold: "active" | "passed" | null;
}

export type VisitRequestState = "Skipped by customer" | "Reschedule requested" | "Reschedule accepted" | "Reschedule declined";

export interface VisitRequest {
  state: VisitRequestState;
  requestedDate: string | null;
  note: string | null;
  declineReason: string | null;
}

// A weekday a visit can move to: "2026-12-10" and "Thursday 10 December"
export interface RescheduleDate {
  isoDate: string;
  label: string;
}

export interface ServiceOption {
  id: string;
  name: string;
}

// The months the calendar can show (YYYY-MM), the services to filter by, the visit a desktop opens first,
// and where Rate us sends a customer (null hides it)
export interface ScheduleOptions {
  firstMonth: string;
  lastMonth: string;
  services: ServiceOption[];
  defaultVisitId: string | null;
  reviewUrl: string | null;
}

// Everything Home shows, from one request. The greeting is the person's first name, not the customer's
export interface HomeData {
  firstName: string;
  nextVisit: Visit | null;
  lastVisit: Visit | null;
  // A rescheduled or skipped visit to tell the customer about, or null
  notice: Visit | null;
  checklist: HomeChecklist;
  // Something is still to do and the customer has not closed the guide (remembered for that person)
  isGuideShown: boolean;
  // Premium's birthday month, shown in the month before when the next invoice gets it (spec 033), else null
  birthdayMonth: { month: string; percent: number } | null;
  // The newest open quote the customer has not closed (spec 050)
  openQuote: { id: string; total: number; validTill: string } | null;
  // Visits are held for an overdue invoice (spec 069)
  isOnHold: boolean;
  // Ask for a saved card (spec 071), else null. Without a billing day the card pays each invoice when it is due
  cardPrompt: { hasBillingDay: boolean } | null;
  // A declined card or an overdue invoice (spec 073), else null
  paymentAlert: PaymentAlert | null;
}

export interface PaymentAlert {
  reason: "declined" | "overdue";
  // The failed charge was to the saved card
  isCardDeclined: boolean;
  count: number;
  // Set when there is exactly one
  invoice: string | null;
  amount: number;
  // A commercial group pays by EFT, so no card is mentioned
  isByTransfer: boolean;
}

// What the customer has set up, true when done
export interface HomeChecklist {
  account: boolean;
  profile: boolean;
  property: boolean;
  contact: boolean;
  accessNotes: boolean;
  // null when the step does not apply: a customer who pays by EFT
  card: boolean | null;
  billingDay: boolean | null;
}

export type PlanStatus = "Trialling" | "Active" | "Past Due Date" | "Unpaid";

// One running plan on a property. Frequency is null only for an old plan saved without visits a month
export interface PropertyPlan {
  id: string;
  name: string;
  frequency: string | null;
  status: PlanStatus;
  // The subscription the plan row belongs to, and what is happening to it (spec 061)
  subscription: string;
  isEnding: boolean;
  endsOnText: string | null;
  pause: PlanPause | null;
  pendingChangeText: string | null;
  // Yard maintenance plans with a dearer plan to pick (spec 065)
  canUpgrade: boolean;
}

// A property is an Address of the customer. A property can have several running plans, or none
export interface Property {
  id: string;
  address: string;
  photo: string | null;
  lastVisit: string | null;
  plans: PropertyPlan[];
  accessNotes: string | null;
  // The pin, and the grass and paving drawn on the map, in m². The band is the price band the grass falls in
  latitude: number | null;
  longitude: number | null;
  lawnArea: number | null;
  areaBand: string | null;
  pavingArea: number | null;
  bedsArea: number | null;
  // Every shape drawn, so a change starts from them and staff can check them
  lawnShapes: MeasureShape[];
  // Staff checked the measurement. The customer then sees it read only and the server refuses a change
  isLawnVerified: boolean;
  // The lawn is priced by size band (Evergro Portal Settings), so the band means something to the customer
  isBandPricing: boolean;
  // Your price (spec 028): null while a plan runs, and in the list; only one property's page has it
  offer: PropertyOffer | null;
}

// The packages priced from the verified drawing, and what Start this plan needs
export interface PropertyOffer {
  isVerified: boolean;
  packages: OfferPackage[];
  fortnightlyPackages: OfferPackage[];
  recommendationId: string | null;
  // Only monthly add-ons: a once-off one is booked by phone
  addOns: OfferAddOn[];
  // The zone's next open days (ISO dates). Empty: the property is in no zone yet
  startDates: string[];
  // A card with consent to charge it every month (spec 009); without one, the card page opens first
  hasCard: boolean;
}

export interface MeasureShape {
  type: "grass" | "paving" | "beds";
  path: LatLng[];
}

export interface LatLng {
  lat: number;
  lng: number;
}

export interface Transaction {
  id: string;
  date: string;
  amount: number;
  status: "Paid" | "Due" | "Overdue";
  type: "Invoice" | "Payment";
}

// type is the card brand. Paystack also has brands such as Verve, so it is not limited to Visa and Mastercard
export interface PaymentCard {
  type: string;
  last4: string;
  expiry: string;
  cardholder: string;
}

// day is 1 to 28, or 31 for the last day of the month, or null when the customer pays when each invoice is made. reason says why canChange is false
export interface BillingDay {
  day: number | null;
  canChange: boolean;
  reason: string | null;
  nextChangeOn: string | null;
}

// Both are empty when staff have not filled them on the default Company. whatsapp is digits with the country code
export interface Support {
  phone: string;
  whatsapp: string;
}

export interface NotificationSettings {
  reminders: boolean;
  completed: boolean;
  invoices: boolean;
  promotions: boolean;
  referrals: boolean;
}

// One entry of the bell's list (spec 044). kind is the scrubbed Notification Type, for example visit_tomorrow
export interface CustomerNotification {
  id: string;
  kind: string;
  title: string;
  body: string;
  link: string;
  isRead: boolean;
  createdAt: string;
}

export interface NotificationList {
  unread: number;
  items: CustomerNotification[];
}

// The key a browser subscribes with (public by design) and whether this browser has push on
export interface PushStatus {
  publicKey: string;
  isSubscribed: boolean;
}

export interface Customer {
  name: string;
  firstName: string;
  customerName: string;
  email: string;
  phone: string;
  birthday: string;
  since: string;
  avatar: string;
  image: string | null;
}

export interface CustomerAccount {
  id: string;
  name: string;
  isActive: boolean;
  // An offer sign-up that has not paid yet sees only the Finish your sign-up screen (spec 064)
  isSignUpUnpaid?: boolean;
  // A commercial group with no saved card pays by EFT, so no card is mentioned
  isByTransfer?: boolean;
}

export type FriendStatus = "Pending" | "Active" | "Paused" | "Ended";

export interface Referral {
  name: string;
  month: string;
  status: FriendStatus;
  percent: number;
}

export interface ReferralSummary {
  code: string;
  url: string;
  percentPerFriend: number;
  maxPercent: number;
  currentPercent: number;
  referrals: Referral[];
}

export interface Campaign {
  slug: string;
  name: string;
  headline: string;
  highlight: string;
  terms: string;
  tagline: string;
  badges: string[];
  discountPercent: number;
  heroImage: string;
  bannerTitle: string;
  bannerText: string;
}

export type AddressClass = "skycity" | "quote" | "waitlist";
export type TierId = "essential" | "standard" | "complete";
export type ZoneId = "outside" | "front" | "back";

export interface PricingTier {
  id: TierId;
  name: string;
  description: string;
  zone: ZoneId;
}

export interface PricingBundle {
  id: string;
  name: string;
  tagline: string;
  includes: string[];
  prices: Record<TierId, number>;
}

export interface LayoutZone {
  id: ZoneId;
  label: string;
  rects: [number, number, number, number][];
}

export interface HouseLayout {
  id: string;
  name: string;
  description: string;
  house: [number, number, number, number][];
  gate: [number, number];
  zones: LayoutZone[];
}

export interface PromoStep {
  id: string;
  label: string;
}

export interface FaqItem {
  q: string;
  a: string;
}

// ---- Guided onboarding ----
export type Cadence = "weekly" | "fortnightly";

export interface GuideOption {
  id: string;
  label: string;
  hint?: string;
}

export interface GuideQuestion {
  id: string;
  /** "options" renders a list of choices; "areas" renders the yard diagram. */
  kind: "options" | "areas";
  title: string;
  subtitle: string;
  options: GuideOption[];
  /** Educates the customer on why we ask. */
  why: string;
  /** Why Evergro beats the alternative at this stage. */
  edge: { title: string; text: string };
}

export interface IntroSlide {
  id: string;
  title: string;
  text: string;
  image?: string;
}

export interface PlanOffer {
  id: string;
  name: string;
  tagline: string;
  cadence: Cadence;
  cutsPerMonth: number;
  bundleId: string;
  includes: string[];
  fertiliser: boolean;
  monthly: number;
  firstMonth: number;
  saving: number;
}

export interface PlanRecommendation {
  offers: PlanOffer[];
  recommendedId: string;
  reasons: string[];
}

// A Campaign's public offer page (spec 024). An unknown or ended offer has only slug and isActive.
export interface OfferPackage {
  name: string;
  summary: string;
}

export interface Offer {
  slug: string;
  isActive: boolean;
  // For existing clients: a guest sees only this, and is asked to log in
  isMembersOnly?: boolean;
  name?: string;
  headline?: string;
  offerText?: string;
  heroImage?: string | null;
  callToAction?: string;
  // The campaign's full terms as safe HTML, and a short hash that names this wording
  terms?: string;
  termsVersion?: string | null;
  rewardLabel?: string | null;
  endsOn?: string | null;
  // The referrer's first name when the page was opened from a customer's referral link (spec 032), else null
  invitedBy?: string | null;
}

// A Campaign's own questions and the priced packages of a measured property (spec 025)
export interface OfferAnswer {
  key: string;
  label: string;
  // A friendly line shown after the visitor picks this answer
  reply: string;
}
export interface OfferQuestion {
  key: string;
  title: string;
  why: string;
  // A short human line before the question, and an image beside it on desktop
  leadIn: string;
  image: string | null;
  answers: OfferAnswer[];
}
export interface OfferFlow {
  offer: Offer;
  questions: OfferQuestion[];
}
export interface OfferPackage {
  id: string;
  // The full name with its frequency: "Standard Yard Maintenance - Weekly" (spec 060)
  name: string;
  // The short name on a pill: "Standard"
  label: string;
  tagline: string;
  frequency: "Weekly" | "Fortnightly";
  visitsPerMonth: number;
  includes: string[];
  // One line for each slice item the areas reach, with its m² and amount: what an invoice shows
  lines: { item: string; label: string; measure: string; quantity: number; rate: number; amount: number }[];
  // The total of each measured area, an area of 0 was not drawn
  measures: { measure: string; label: string; area: number; perVisit: number }[];
  perVisit: number | null;
  perMonth: number | null;
  monthlyExtra: number;
  // The flat monthly item for this lawn's size (GreenCare small, medium or large), the quote's line
  monthlyExtraItem: string | null;
  isQuote: boolean;
}
export interface OfferAddOn {
  id: string;
  name: string;
  description: string;
  // A Month item is paid every month; any other unit buys it once (the clean-up). At most one of the two is set
  perMonth: number | null;
  onceOff: number | null;
  ratePerSquareMetre: number | null;
  // An add-on sold per m² of one drawn area, a month (pavement weed control): its m² and rate, in perMonth (spec 045)
  area: { measure: string; squareMetres: number; rate: number } | null;
  // The area to draw before it has a price ("paving"), else null
  missingMeasure: string | null;
  isSuggested: boolean;
  // Added by an answer and cannot be taken off: the clean-up after "Longer than that" (spec 048)
  isRequired?: boolean;
}
export interface OfferDeal {
  type: string;
  label: string;
  value: number | null;
  item: string | null;
  couponCode: string | null;
  package: string | null;
  // A referral's free first cut, which a clean-up removes (spec 032 Decision 5)
  isLostWithCleanUp: boolean;
}
export interface OfferRecommendation {
  packageId: string | null;
  reasons: string[];
}
export interface OfferQuote {
  outcome: "priced" | "quote" | "waitlist";
  weekday?: string;
  frequency?: "Weekly" | "Fortnightly";
  areas?: Record<string, number>;
  packages: OfferPackage[];
  // The one package we recommend and why, in the visitor's own words (spec 026)
  recommendation?: OfferRecommendation;
  upsells?: { greenCarePerMonth: number | null; greenCarePackages: string[]; weeklyPerMonth: Record<string, number | null> };
  addOns: OfferAddOn[];
  deals: OfferDeal[];
}

// A first visit day the visitor may choose on the details step: the zone's next open days (spec 029)
export interface OpenDay {
  date: string;
  weekday: string;
}

// What a sign-up from an offer made, for the card page and the success screen (spec 029)
export interface OfferSignUp {
  redirect: string;
  firstVisit: string;
  packageName: string;
  frequency: "Weekly" | "Fortnightly";
  perMonth: number;
  onceOff: string[];
  onceOffTotal: number;
  // How the new customer pays (spec 043): the card check, the month now or a year now
  payment: PaymentChoiceId;
  invoice: string | null;
  amountNow: number;
}

// A waitlisted person's details and property, from the one-time link in the Area Opened message (spec 061)
export interface ResumedOffer {
  name: string;
  email: string;
  phone: string;
  street: string;
  suburb: string;
  city: string;
  postalCode: string;
  pin: { lat: number; lng: number };
  shapes: MeasureShape[];
}

export type PaymentChoiceId = "service_day" | "month" | "year";

// One way to pay on Start your plan, with what it charges now (spec 043)
export interface PaymentChoice {
  id: PaymentChoiceId;
  amountNow: number;
  saving: number;
}

// How a year upfront is worked out, with the numbers its invoice will have (spec 048 Decision 2)
export interface YearWorking {
  months: number;
  perMonth: number;
  total: number;
  annualDiscount: number;
  // The offer's first-month discount, the free first cut when isFreeCut
  offerDiscount: number;
  isFreeCut: boolean;
  // The invoice rounds its total to the rand; this is that adjustment
  rounding: number;
  amount: number;
}

export interface PaymentChoices {
  perMonth: number;
  // The free first cut on the first month in rand, when it is the offer's only first-month discount, else 0
  firstCutFree: number;
  yearWorking: YearWorking;
  onceOffTotal: number;
  annualPercent: number;
  choices: PaymentChoice[];
}

// An offer for existing clients, shown once as a popup on Home (spec 025)
export interface MemberOffer {
  id: string;
  name: string;
  headline: string;
  offerText: string;
  rewardLabel: string | null;
  callToAction: string;
  deals: string[];
  // The properties with a running plan; the popup asks which one when there are several (spec 033)
  properties: { id: string; address: string }[];
}

// What accepting a member offer does to one property's plan (spec 033)
export interface MemberOfferPreview {
  propertyId: string;
  // Null when a price is missing, so no amount is shown (spec 070)
  perMonthBefore: number | null;
  perMonthAfter: number | null;
  added: string[];
  hasChange: boolean;
  // A deal the office adds by hand (an upgrade on an old plan)
  isByHand: boolean;
  // A once-off deal (the clean-up, spec 049): its price after the deal, the days it can be done, and the total due now
  onceOff: { name: string; amount: number }[];
  amountNow: number;
  startDates: string[];
  // After Yes: the invoice to pay in the checkout, when money is due now
  invoice?: string | null;
}

// The quote link page (spec 035): a guest opens a submitted quote with its share key
export interface SharedQuoteLine {
  id: string;
  name: string;
  description: string;
  qty: number;
  amount: number;
  isOptional: boolean;
  // The plan option this line belongs to, else null: it is on every option (spec 061)
  choice: string | null;
  // False for a line of an option that is not the recommended one, so it is left out of the quote's own total
  isCounted: boolean;
  frequency: "monthly" | "once";
  // The item's before and after photos, shown on the quotation page only (spec 055)
  beforeAfter: { before: string; after: string; caption: string } | null;
}

// One plan the customer may pick on a quote: a package at a frequency, with what it costs a month (spec 061)
export interface QuoteChoice {
  id: string;
  group: string;
  packageId: string;
  label: string;
  frequency: "Weekly" | "Fortnightly";
  perMonth: number;
  isRecommended: boolean;
}

export interface SharedQuote {
  name: string;
  date: string;
  validTill: string | null;
  customerName: string;
  // Who is expected to accept: fills "Your name" in the sheet, still editable
  acceptName: string;
  property: string | null;
  // A plan quote starts a subscription; a once-off quote takes a deposit or Pre-pay (spec 050)
  kind: "plan" | "once";
  // A plan quote for a property that already has a running plan: accepting changes that plan from the next period (spec 065)
  isUpgrade: boolean;
  lines: SharedQuoteLine[];
  // The required lines only; a ticked optional line adds to it
  total: number;
  // The plans to pick from on an open quote; empty when the quote has no options
  choices: QuoteChoice[];
  currency: string;
  terms: string;
  termsVersion: string | null;
  status: "open" | "accepted" | "declined" | "closed";
  canReopen: boolean;
  depositUrl: string | null;
  // The Pre-pay discount lapsed unpaid: the full price still to pay
  lapsedBalance: number | null;
  pdfUrl: string | null;
  depositPercent: number;
  // A total at or under this is paid in full to accept; above it, the deposit percent
  depositThreshold: number;
  prepayPercent: number;
  prepayMinimum: number;
  // Days a Pre-pay order may stay unpaid before the discount falls away; 0 never
  prepayUnpaidDays: number;
}

export interface QuoteAcceptance {
  next: "deposit" | "done" | "invite" | "upgrade";
  deposit?: number;
  url?: string | null;
  startDate?: string;
  isInvited?: boolean;
}

// Evergro's Google rating on the public pages (spec 039), from the server's cache; null when there is none
export interface GoogleReview {
  author: string;
  photo: string | null;
  rating: number;
  text: string;
  when: string;
}

export interface GoogleRating {
  rating: number;
  count: number;
  url: string | null;
  reviews: GoogleReview[];
}

// Pause and upgrade (spec 061 Phase 6, spec 065)
export interface PlanPause {
  startsOn: string;
  startsOnText: string;
  resumesOn: string;
  resumesOnText: string;
  isConfirmed: boolean;
  needsConfirmation: boolean;
  // A pause that has not started can be cancelled; one that has can end at the first unbilled day
  canCancel: boolean;
  earlyResumeOnText: string | null;
}

export interface PlanCard {
  id: string;
  propertyId: string;
  property: string;
  perMonth: number | null;
  isEnding: boolean;
  endsOnText: string | null;
  pause: PlanPause | null;
  pendingChangeText: string | null;
  canUpgrade: boolean;
}

export interface PauseChoice {
  months: number;
  startsOn: string;
  startsOnText: string;
  resumesOn: string;
  resumesOnText: string;
  fee: number;
  feePerMonth: number;
  problem: string | null;
}

export interface PauseOptions {
  subscription: string;
  property: string;
  choices: PauseChoice[];
}


// The quote page where a yard maintenance customer picks a higher plan (spec 065)
export interface UpgradeLink {
  quotation: string;
  url: string;
}
