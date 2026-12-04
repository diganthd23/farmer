import { describe, expect, it } from "vitest";
import en from "../src/i18n/en.json";
import hi from "../src/i18n/hi.json";
import kn from "../src/i18n/kn.json";

function flattenKeys(obj: Record<string, unknown>, prefix = ""): string[] {
  const keys: string[] = [];
  for (const [k, v] of Object.entries(obj)) {
    const next = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === "object" && !Array.isArray(v)) {
      keys.push(...flattenKeys(v as Record<string, unknown>, next));
    } else {
      keys.push(next);
    }
  }
  return keys.sort();
}

describe("i18n translation completeness", () => {
  it("keeps identical keys across kn, hi, and en", () => {
    const enKeys = flattenKeys(en);
    const knKeys = flattenKeys(kn);
    const hiKeys = flattenKeys(hi);

    expect(knKeys).toEqual(enKeys);
    expect(hiKeys).toEqual(enKeys);
  });
});
