import type { MapPick, ZoneMapData, ZoneMapProperty, ZoneMapWaiting, ZoneMapZone } from "./overview";

// The words of the zone map (spec 051): what a card says about a zone or a dot, and the search in the data already loaded.
// Plain functions; the Desk bundle translates the labels and draws them.

export type MapCard = { title: string; rows: [string, string][]; links: [string, string][] };
export type MapMatch = { text: string; pick: MapPick };

const MAXIMUM_MATCHES = 8;

const route = (doctype: string, name: string) => `/app/${doctype}/${encodeURIComponent(name)}`;

export function getCard(pick: MapPick): MapCard {
  if (pick.kind === "zone") return getZoneCard(pick.item);
  return pick.kind === "property" ? getPropertyCard(pick.item) : getWaitingCard(pick.item);
}

function getZoneCard(zone: ZoneMapZone): MapCard {
  return {
    title: zone.name,
    rows: [
      ["Weekday", zone.weekday],
      ["Crew", zone.crew || "None"],
      ["Active", zone.is_active ? "Yes" : "No"],
      ["Properties", String(zone.property_count)],
      ["Waiting", String(zone.waiting_count)],
    ],
    links: [["Open zone", route("route-zone", zone.name)]],
  };
}

function getPropertyCard(property: ZoneMapProperty): MapCard {
  const links: [string, string][] = [
    ["Open customer", route("customer", property.customer)],
    ["Open address", route("address", property.address)],
  ];
  if (property.zone) links.push(["Open zone", route("route-zone", property.zone)]);
  if (property.subscription) links.push(["Open subscription", route("subscription", property.subscription)]);
  return {
    title: property.customer_name,
    rows: [
      ["Address", property.address_line],
      ["Zone", property.zone || "None"],
      ["Subscription", property.subscription || "None running"],
    ],
    links,
  };
}

function getWaitingCard(place: ZoneMapWaiting): MapCard {
  return {
    title: place.lead_name || place.lead,
    rows: [
      ["Status", "Waiting"],
      ["Address", place.address_line],
    ],
    links: [
      ["Open lead", route("crm-lead", place.lead)],
      ["Open address", route("address", place.address)],
    ],
  };
}

// Every word typed must be somewhere in the entry. Zones first, then customers, then waiting people.
export function findInZoneMap(data: ZoneMapData, text: string): MapMatch[] {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  return getEntries(data)
    .filter((entry) => words.every((word) => entry.haystack.includes(word)))
    .slice(0, MAXIMUM_MATCHES)
    .map(({ text, pick }) => ({ text, pick }));
}

function getEntries(data: ZoneMapData): (MapMatch & { haystack: string })[] {
  const entry = (text: string, extra: string, pick: MapPick) => ({ text, pick, haystack: `${text} ${extra}`.toLowerCase() });
  return [
    ...data.zones.map((item) => entry(`${item.name} · ${item.weekday}`, "zone", { kind: "zone", item })),
    ...data.properties.map((item) => entry(`${item.customer_name} · ${item.address_line}`, `${item.customer} ${item.address}`, { kind: "property", item })),
    ...data.waiting.map((item) => entry(`${item.lead_name || item.lead} · ${item.address_line}`, `${item.address} waiting`, { kind: "waiting", item })),
  ];
}
