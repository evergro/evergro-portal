import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import keys from "./keys.json";

// The backend tests compare each serializer with keys.json. This keeps keys.json in step with index.ts.
function readTypeKeys(source: string): Record<string, string[]> {
  const result: Record<string, string[]> = {};
  for (const block of source.matchAll(/export interface (\w+) \{\n([\s\S]*?)\n\}/g)) {
    result[block[1]] = [...block[2].matchAll(/^ {2}(\w+)\??:/gm)].map((field) => field[1]);
  }
  return result;
}

describe("types/keys.json", () => {
  it("lists the keys of every interface in types/index.ts", () => {
    const source = readFileSync(join(import.meta.dirname, "index.ts"), "utf8");
    expect(keys).toEqual(readTypeKeys(source));
  });
});
