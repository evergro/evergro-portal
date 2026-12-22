// Screenshots of specs 069 and 071 with every backend call answered here, so no site is read or written.
// Run the frontend dev server on port 8080, then: node specs/assets/069/screenshots.mjs (from the repository root).
import { createRequire } from "node:module";

const require = createRequire(new URL("../../../frontend/package.json", import.meta.url));
const { chromium } = require("@playwright/test");

const visit = (day, hold, extra = {}) => ({
  id: `SV-DEMO-${day}`, date: `Tuesday ${day} January 2027`, isoDate: `2027-01-${String(day).padStart(2, "0")}`,
  month: "January 2027", day, timeWindow: "09:00–11:00", property: "24 Jacaranda Lane, Parkview",
  service: "Weekly Standard yard maintenance", status: "Upcoming", tasks: ["Mow the lawn", "Trim the edges"],
  canSkip: !hold, canReschedule: !hold, rescheduleDates: [], request: null, hold, ...extra,
});

function getAnswer(method, state) {
  const hold = state === "hold" ? "active" : null;
  const visits = [visit(5, hold), visit(12, hold)];
  const answers = {
    get_context_for_dev: { csrf_token: "demo", site_name: "demo" },
    get_customers: [{ id: "demo", name: "Demo Customer", isActive: true }],
    get_profile: { name: "Thandi Demo", firstName: "Thandi", customerName: "Demo Customer", email: "demo@example.com", phone: "", birthday: "", since: "March 2026", avatar: "TD", image: null },
    get_notifications: { unread: 0, items: [] },
    get_home: {
      firstName: "Thandi", nextVisit: visits[0], lastVisit: null, notice: null, isGuideShown: false, birthdayMonth: null, openQuote: null,
      checklist: { account: true, profile: true, property: true, contact: true, accessNotes: true, card: false, billingDay: true },
      isOnHold: state === "hold", cardPrompt: state === "card" ? { hasBillingDay: true } : null,
    },
    get_referral: { code: "DEMO", url: "", percentPerFriend: 10, maxPercent: 100, currentPercent: 0, referrals: [] },
    get_schedule_options: { firstMonth: "2026-12", lastMonth: "2027-01", services: [], defaultVisitId: visits[0].id, reviewUrl: null },
    get_visits: visits,
    get_visit: visits[0],
    get_member_offer: null,
    get_push_status: { publicKey: "", isSubscribed: false },
  };
  return answers[method] ?? null;
}

async function shoot(browser, state, path, file, viewport) {
  const page = await browser.newPage({ viewport });
  await page.route(/\/(api|socket\.io|files|private)\//, (route) => {
    const method = new URL(route.request().url()).pathname.split(".").pop();
    return route.fulfill({ json: { message: getAnswer(method, state) } });
  });
  page.on("pageerror", (error) => console.log("page error", error.message));
  await page.goto(`http://localhost:8080${path}`);
  await page.getByTestId(path === "/portal/schedule" ? "visit-list" : state === "hold" ? "visit-hold" : "save-card-prompt").filter({ visible: true }).first().waitFor();
  await page.waitForTimeout(800);
  await page.screenshot({ path: file });
  await page.close();
}

const phone = { width: 390, height: 844 };
const desktop = { width: 1440, height: 900 };
const browser = await chromium.launch();
for (const [size, viewport] of [["phone", phone], ["desktop", desktop]]) {
  await shoot(browser, "hold", "/portal", `specs/assets/069/home-on-hold-${size}.png`, viewport);
  await shoot(browser, "hold", "/portal/schedule", `specs/assets/069/schedule-on-hold-${size}.png`, viewport);
  await shoot(browser, "card", "/portal", `specs/assets/071/home-save-card-${size}.png`, viewport);
}
await shoot(browser, "hold", "/portal/schedule/SV-DEMO-5", "specs/assets/069/visit-on-hold-phone.png", phone);
await browser.close();
