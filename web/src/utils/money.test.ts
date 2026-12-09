import { describe, expect, it } from "vitest";

import { formatCents, parseCents } from "./money";

describe("parseCents", () => {
  it.each([
    ["12", 1200],
    ["12.5", 1250],
    ["12.34", 1234],
    ["0.29", 29],
    ["0.07", 7],
    [" 3.10 ", 310],
    ["1000000", 100000000],
  ])("parses %s", (input, expected) => {
    expect(parseCents(input)).toBe(expected);
  });

  it.each(["", "abc", "1.234", "-5", "1,000", "1e3", ".5", "12."])("rejects %s", (input) => {
    expect(parseCents(input)).toBeNull();
  });
});

describe("formatCents", () => {
  it("formats dollars", () => {
    expect(formatCents(1234)).toBe("$12.34");
    expect(formatCents(-500)).toBe("-$5.00");
    expect(formatCents(0)).toBe("$0.00");
  });

  it("formats other currencies and locales", () => {
    expect(formatCents(1234, "EUR")).toBe("€12.34");
    expect(formatCents(123456, "INR", "en-IN")).toBe("₹1,234.56");
    expect(formatCents(1234, "EUR", "de-DE")).toBe("12,34\u00a0€");
  });

  it("caches formatters per locale and currency", () => {
    expect(formatCents(100, "GBP", "en-GB")).toBe("£1.00");
    expect(formatCents(100, "USD", "en-GB")).toBe("US$1.00");
    expect(formatCents(100, "GBP", "en-GB")).toBe("£1.00");
  });
});
