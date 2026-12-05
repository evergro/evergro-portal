// One Google map a page (spec 051 decisions 7 and 8). Google bills each new map, so a screen borrows the map and its DOM
// node instead of making its own, and nothing loads until the screen's map box is on screen.

type SharedMap = { map: any; node: HTMLElement; release: () => void };

// On window, not in the module: each Desk bundle carries its own copy of this file
const getStore = (): WeakMap<object, SharedMap> => ((window as any).evergroSharedMaps ??= new WeakMap());

// Every setting a screen may change, so one screen's choice never reaches the next
const DEFAULTS = { mapTypeId: "satellite", tilt: 0, disableDefaultUI: true, zoomControl: false, gestureHandling: "greedy", clickableIcons: false, keyboardShortcuts: false, draggableCursor: null };

// Puts the page's map into `host` and returns it. `release` is called when another screen borrows it: the borrower must then
// take its overlays and listeners off the map.
export function borrowMap(maps: any, host: HTMLElement, options: Record<string, unknown>, release: () => void): any {
  const settings = { ...DEFAULTS, ...options };
  const shared = getStore().get(maps);
  if (!shared) {
    const node = document.createElement("div");
    Object.assign(node.style, { width: "100%", height: "100%" });
    host.appendChild(node);
    const map = new maps.Map(node, settings);
    getStore().set(maps, { map, node, release });
    return map;
  }
  shared.release();
  shared.release = release;
  host.appendChild(shared.node);
  shared.map.setOptions(settings);
  return shared.map;
}

export function whenVisible(element: Element): Promise<void> {
  if (typeof IntersectionObserver === "undefined") return Promise.resolve();
  return new Promise((resolve) => {
    const observer = new IntersectionObserver((entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      observer.disconnect();
      resolve();
    });
    observer.observe(element);
  });
}

// Loads once the box is on screen, and waits for it to be on screen again, so a screen the user has left never takes the
// map from the one they are on. Null when the box has been replaced.
export async function loadWhenVisible<Loaded>(box: Element, load: () => Promise<Loaded>): Promise<Loaded | null> {
  await whenVisible(box);
  const loaded = await load();
  await whenVisible(box);
  return box.isConnected ? loaded : null;
}
