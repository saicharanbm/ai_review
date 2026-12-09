import { describe, expect, it } from "vitest";

import { formatRunDate, frequencyLabel, toDateInputValue } from "./schedule";

describe("frequencyLabel", () => {
  it("labels each frequency", () => {
    expect(frequencyLabel("weekly")).toBe("Every week");
    expect(frequencyLabel("monthly")).toBe("Every month");
  });
});

describe("toDateInputValue", () => {
  it("pads month and day", () => {
    expect(toDateInputValue(new Date(2026, 2, 5))).toBe("2026-03-05");
    expect(toDateInputValue(new Date(2026, 10, 18))).toBe("2026-11-18");
  });
});

describe("formatRunDate", () => {
  it("formats in UTC", () => {
    expect(formatRunDate("2026-03-10T09:00:00Z")).toBe("Mar 10, 2026");
    expect(formatRunDate("2026-03-10T09:00:00+00:00")).toBe("Mar 10, 2026");
  });
});
