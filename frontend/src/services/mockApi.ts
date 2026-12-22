import type {
  BillingDay,
  Customer,
  HomeData,
  NotificationSettings,
  PaymentCard,
  Property,
  ReferralSummary,
  Transaction,
  Visit,
} from "@/types"

const lawnPhoto =
  "https://images.unsplash.com/photo-1636301587190-88cbb412fea0?crop=entropy&cs=tinysrgb&fit=crop&fm=jpg&q=85&w=900"
const gardenPhoto =
  "https://images.unsplash.com/photo-1658595060302-20219e956ad0?crop=entropy&cs=tinysrgb&fit=crop&fm=jpg&q=85&w=900"

const customer: Customer = {
  name: "Ntando Mazibuko",
  firstName: "Ntando",
  customerName: "Ntando Mazibuko",
  email: "ntandomazibuko@example.co.za",
  phone: "082 555 0143",
  birthday: "2001-12-18",
  since: "March 2022",
  avatar: "NM",
  image: null,
}

// The mock visits offer no skip or move: the real rules live on the server (spec 042)
const noChanges = { canSkip: false, canReschedule: false, rescheduleDates: [], request: null, hold: null, progress: null }
const visits: Visit[] = ([
  {
    id: "v5",
    isoDate: "2025-06-20",
    date: "20 June 2025",
    month: "June 2025",
    day: 20,
    timeWindow: "09:00–11:00",
    property: "24 Jacaranda Lane, Parkview",
    service: "Garden maintenance",
    status: "Upcoming",
  },
  {
    id: "v1",
    isoDate: "2025-06-18",
    date: "18 June 2025",
    month: "June 2025",
    day: 18,
    timeWindow: "09:00–11:00",
    property: "24 Jacaranda Lane, Parkview",
    service: "Garden maintenance",
    status: "Rescheduled",
    reason: "Heavy rain is forecast in your area.",
    newDate: "20 June 2025",
    newVisitId: "v5",
  },
  {
    id: "v2",
    isoDate: "2025-06-04",
    date: "04 June 2025",
    month: "June 2025",
    day: 4,
    timeWindow: "09:10–10:35",
    property: "24 Jacaranda Lane, Parkview",
    service: "Lawn care",
    status: "Completed",
    arrival: "09:10",
    finish: "10:35",
    summary:
      "Mowed and edged the lawn, pruned shrubs and cleared all garden waste.",
    notes:
      "The lawn is looking healthy. We recommend feeding again next month.",
    tasks: ["Mowed lawn", "Edged borders", "Blew paths and driveway", "Trimmed hedges"],
    team: "Jake & Team",
    teamNote: "Gate latched after service",
    beforePhoto: gardenPhoto,
    afterPhoto: lawnPhoto,
  },
  {
    id: "v3",
    isoDate: "2025-05-21",
    date: "21 May 2025",
    month: "May 2025",
    day: 21,
    timeWindow: "10:00–12:00",
    property: "24 Jacaranda Lane, Parkview",
    service: "Garden maintenance",
    status: "Completed",
    arrival: "10:04",
    finish: "11:42",
    summary: "Mowed, edged and tidied garden beds.",
    tasks: ["Mowed lawn", "Edged borders", "Tidied garden beds"],
    team: "Jake & Team",
    teamNote: "Dog toys moved to patio",
    beforePhoto: gardenPhoto,
    afterPhoto: lawnPhoto,
  },
  {
    id: "v4",
    isoDate: "2025-05-07",
    date: "07 May 2025",
    month: "May 2025",
    day: 7,
    timeWindow: "09:00–11:00",
    property: "24 Jacaranda Lane, Parkview",
    service: "Lawn care",
    status: "Skipped",
    reason: "Access gate was locked when our team arrived.",
  },
] as Omit<Visit, keyof typeof noChanges | "isAhead">[]).map((visit) => ({ ...noChanges, ...visit, isAhead: visit.status === "Upcoming" }))

const properties: Property[] = [
  {
    id: "parkview",
    address: "24 Jacaranda Lane, Parkview",
    photo: lawnPhoto,
    lastVisit: "04 June 2025",
    plans: [{ id: "plan-1", name: "Garden Care", frequency: "Every 2 weeks", status: "Active", subscription: "ACC-SUB-1", isEnding: false, endsOnText: null, pause: null, pendingChangeText: null, canUpgrade: false }],
    accessNotes: "Gate code 4521. The dog is friendly.",
    latitude: null,
    pavingArea: null,
    bedsArea: null,
    lawnShapes: [],
    isLawnVerified: false,
    isBandPricing: false,
    offer: null,
    longitude: null,
    lawnArea: null,
    areaBand: null,
  },
  {
    id: "rosebank",
    address: "8 Oxford Road, Rosebank",
    photo: gardenPhoto,
    lastVisit: "21 May 2025",
    plans: [{ id: "plan-2", name: "Lawn Essentials", frequency: "Monthly", status: "Unpaid", subscription: "ACC-SUB-2", isEnding: false, endsOnText: null, pause: null, pendingChangeText: null, canUpgrade: false }],
    accessNotes: null,
    latitude: null,
    pavingArea: null,
    bedsArea: null,
    lawnShapes: [],
    isLawnVerified: false,
    isBandPricing: false,
    offer: null,
    longitude: null,
    lawnArea: null,
    areaBand: null,
  },
]

const transactions: Transaction[] = [
  {
    id: "INV-1048",
    date: "01 June 2025",
    amount: 650,
    status: "Due",
    type: "Invoice",
  },
  {
    id: "PAY-1032",
    date: "20 May 2025",
    amount: 650,
    status: "Paid",
    type: "Payment",
  },
  {
    id: "INV-1016",
    date: "01 May 2025",
    amount: 650,
    status: "Paid",
    type: "Invoice",
  },
]

const card: PaymentCard = {
  type: "Visa",
  last4: "1234",
  expiry: "08/28",
  cardholder: "THANDI MOKOENA",
}

const notificationDefaults: NotificationSettings = {
  reminders: true,
  completed: true,
  invoices: true,
  promotions: false,
  referrals: true,
}

const wait = <T>(value: T) => Promise.resolve(structuredClone(value))

export const getCustomer = () => wait(customer)
export const getCustomerAccounts = () =>
  wait([{ id: "mock", name: customer.customerName, isActive: true }])
export const updateCustomer = (value: Customer) => wait(value)
// Like the API: a month gives that month's visits, otherwise every visit, with the filters applied
export const getVisits = (params: Record<string, unknown> = {}) =>
  wait(
    visits.filter(
      (visit) =>
        (!params.month || visit.isoDate.startsWith(String(params.month))) &&
        (!params.status || visit.status === params.status) &&
        (!params.year || visit.isoDate.startsWith(String(params.year))),
    ),
  )
export const getScheduleOptions = () =>
  wait({
    firstMonth: "2025-05",
    lastMonth: "2025-07",
    services: [
      { id: "Garden maintenance", name: "Garden maintenance" },
      { id: "Lawn care", name: "Lawn care" },
    ],
    defaultVisitId: "v5",
    reviewUrl: "https://g.page/r/CfVHT0_brpCKEBM/review",
  })
export const getVisit = (id: string) => wait(visits.find((visit) => visit.id === id))
export const getHome = (): Promise<HomeData> =>
  wait({
    firstName: customer.firstName,
    nextVisit: visits[1],
    lastVisit: visits.find((visit) => visit.status === "Completed")!,
    notice: visits.find((visit) => visit.status === "Rescheduled") ?? null,
    checklist: { account: true, profile: true, property: false, contact: false, accessNotes: false, card: true, billingDay: false },
    isGuideShown: true,
    birthdayMonth: null, openQuote: null, isOnHold: false, cardPrompt: null, paymentAlert: null,
  })
export const getProperties = () => wait(properties)
export const getProperty = (id: string) =>
  wait(properties.find((property) => property.id === id))
export const getTransactions = () => wait(transactions)
export const getActiveCard = () => wait(card)
export const getBillingDay = () =>
  wait<BillingDay>({ day: 25, canChange: true, reason: null, nextChangeOn: null })
export const getNotificationSettings = () => wait(notificationDefaults)
export const saveNotificationSettings = (settings: NotificationSettings) =>
  wait(settings)
export const getReferral = () =>
  wait<ReferralSummary>({
    code: "THANDI250",
    url: "evergro.co.za/refer/THANDI250",
    percentPerFriend: 10,
    maxPercent: 100,
    currentPercent: 10,
    referrals: [
      { name: "Priya Naidoo", month: "Sep 2026", status: "Active", percent: 10 },
      { name: "David Chen", month: "Oct 2026", status: "Paused", percent: 0 },
      { name: "Sipho Dlamini", month: "Nov 2026", status: "Pending", percent: 0 },
    ],
  })
export const getSupport = () =>
  wait({ phone: "082 925 4447", whatsapp: "27829254447" })
