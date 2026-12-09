import { describe, expect, it } from "vitest";

import { DEFAULT_CURRENCY, SUPPORTED_CURRENCIES, currencyName, isSupportedCurrency } from "./currency";

describe("isSupportedCurrency", () => {
  it("accepts supported codes", () => {
    for (const code of SUPPORTED_CURRENCIES) {
      expect(isSupportedCurrency(code)).toBe(true);
    }
  });

  it.each(["usd", "JPY", "", null, undefined, 42])("rejects %s", (value) => {
    expect(isSupportedCurrency(value)).toBe(false);
  });

  it("has a supported default", () => {
    expect(isSupportedCurrency(DEFAULT_CURRENCY)).toBe(true);
  });
});

describe("currencyName", () => {
  it("returns a readable name", () => {
    expect(currencyName("EUR")).toBe("Euro");
    expect(currencyName("GBP")).toBe("British Pound");
  });
});
