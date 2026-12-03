import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

// One logo component. No other file may draw the logo or import its image files (spec 025, owner 2026-12-02).
const root = join(import.meta.dirname, "..");
function files(directory: string): string[] {
  return readdirSync(directory).flatMap((name) => {
    const path = join(directory, name);
    return statSync(path).isDirectory() ? files(path) : /\.(vue|ts)$/.test(name) && !name.endsWith(".test.ts") ? [path] : [];
  });
}

describe("the brand logo", () => {
  const others = files(root).filter((path) => !path.endsWith("BrandLogo.vue"));

  it("is the only file that imports a logo asset", () => {
    expect(others.filter((path) => /assets\/logo-/.test(readFileSync(path, "utf8")))).toEqual([]);
  });

  it("is never drawn by hand as a wordmark or a copied icon path", () => {
    const drawn = others.filter((path) => /LANDSCAPERS|M6 27c-2-9|>evergro</.test(readFileSync(path, "utf8")));
    expect(drawn).toEqual([]);
  });
});
