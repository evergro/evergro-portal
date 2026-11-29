// The same rule as SOUTH_AFRICAN_MOBILE in portal/services/profile.py. The server decides; this only answers sooner.
const SOUTH_AFRICAN_MOBILE = /^(?:\+?27|0)[678]\d{8}$/;

export function isSouthAfricanMobile(text: string): boolean {
  return SOUTH_AFRICAN_MOBILE.test(text.replace(/[\s()-]/g, ""));
}
