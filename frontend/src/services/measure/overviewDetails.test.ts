import { describe, expect, it } from "vitest";
import type { ZoneMapData } from "./overview";
import { findInZoneMap, getCard } from "./overviewDetails";

const DATA: ZoneMapData = {
  zones: [{ name: "Sky City North", weekday: "Tuesday", crew: null, is_active: 1, boundary: [], property_count: 2, waiting_count: 1 }],
  properties: [{ address: "Thandi-Billing", address_line: "4 Acacia Road, Sky City", lat: -26, lng: 28, customer: "CUST-1", customer_name: "Thandi Nkosi", zone: null, subscription: null }],
  waiting: [{ address: "Sipho-Other", address_line: "9 Protea Street, Palm Ridge", lat: -26.1, lng: 28.1, lead: "CRM-LEAD-1", lead_name: "Sipho Dube" }],
};

const texts = (text: string) => findInZoneMap(DATA, text).map((match) => match.text);

describe("findInZoneMap", () => {
  it("finds zones before customers, by any words in any case", () => {
    expect(texts("sky")).toEqual(["Sky City North · Tuesday", "Thandi Nkosi · 4 Acacia Road, Sky City"]);
    expect(texts("  road THANDI ")).toEqual(["Thandi Nkosi · 4 Acacia Road, Sky City"]);
  });

  it("finds a waiting person by name or street", () => {
    expect(texts("protea")).toEqual(["Sipho Dube · 9 Protea Street, Palm Ridge"]);
  });

  it("finds nothing for an empty box or an unknown word", () => {
    expect(texts("  ")).toEqual([]);
    expect(texts("heidelberg")).toEqual([]);
  });
});

describe("getCard", () => {
  it("shows a zone's counts and links to it", () => {
    const card = getCard({ kind: "zone", item: DATA.zones[0] });
    expect(card.rows).toContainEqual(["Properties", "2"]);
    expect(card.rows).toContainEqual(["Waiting", "1"]);
    expect(card.links).toEqual([["Open zone", "/app/route-zone/Sky%20City%20North"]]);
  });

  it("links a property to its zone and subscription only when it has them", () => {
    const bare = getCard({ kind: "property", item: DATA.properties[0] });
    expect(bare.links.map(([label]) => label)).toEqual(["Open customer", "Open address"]);
    const full = getCard({ kind: "property", item: { ...DATA.properties[0], zone: "Sky City North", subscription: "ACC-SUB-1" } });
    expect(full.links.map(([label]) => label)).toEqual(["Open customer", "Open address", "Open zone", "Open subscription"]);
  });

  it("links a waiting person to the lead and the address", () => {
    expect(getCard({ kind: "waiting", item: DATA.waiting[0] }).links[0]).toEqual(["Open lead", "/app/crm-lead/CRM-LEAD-1"]);
  });
});
