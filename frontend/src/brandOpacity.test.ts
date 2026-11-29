// @vitest-environment node
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import postcss from "postcss";
import tailwindcss from "tailwindcss";
import { describe, expect, it } from "vitest";
// @ts-expect-error The Tailwind config is plain JavaScript with no types
import config from "../tailwind.config.js";

// Tailwind leaves out a class it cannot build without a word, so a brand colour with an opacity (text-primary/45)
// that it cannot build shows the default colour on screen. This compiles every such class the screens use.
const BRAND_OPACITY_CLASS = /\b(?:[a-z]+-)+(?:primary-soft|accent-soft|primary|accent|page)\/\d+\b/g;

function listSourceFiles(directory: string): string[] {
  return readdirSync(directory).flatMap((entry) => {
    const path = join(directory, entry);
    if (statSync(path).isDirectory()) return listSourceFiles(path);
    return /\.(vue|ts)$/.test(path) && !path.endsWith(".test.ts") ? [path] : [];
  });
}

function getUsedClasses(): string[] {
  const text = listSourceFiles(import.meta.dirname)
    .map((file) => readFileSync(file, "utf8"))
    .join("\n");
  return [...new Set(text.match(BRAND_OPACITY_CLASS))].sort();
}

describe("brand colours with an opacity", () => {
  it("are all built by Tailwind", async () => {
    const used = getUsedClasses();
    expect(used.length).toBeGreaterThan(40);
    const result = await postcss([tailwindcss({ ...config, content: [{ raw: used.join(" ") }] })]).process(
      "@tailwind utilities;",
      { from: undefined },
    );
    const missing = used.filter((name) => !result.css.includes(`.${name.replace("/", "\\/")}`));
    expect(missing).toEqual([]);
  });
});
