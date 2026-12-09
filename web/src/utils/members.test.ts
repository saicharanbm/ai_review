import { describe, expect, it } from "vitest";

import type { Member } from "../types";
import { sortMembers, totalOutstanding } from "./members";

const members: Member[] = [
  { user_id: 1, name: "Carol", balance_cents: -2500 },
  { user_id: 2, name: "alice", balance_cents: 4000 },
  { user_id: 3, name: "Bob", balance_cents: -1500 },
  { user_id: 4, name: "Dan", balance_cents: 0 },
];

describe("sortMembers", () => {
  it("sorts by balance, biggest creditor first", () => {
    expect(sortMembers(members, "balance").map((m) => m.user_id)).toEqual([2, 4, 3, 1]);
  });

  it("sorts by name case-insensitively", () => {
    expect(sortMembers(members, "name").map((m) => m.name)).toEqual(["alice", "Bob", "Carol", "Dan"]);
  });

  it("does not mutate the input", () => {
    const copy = [...members];
    sortMembers(members, "name");
    expect(members).toEqual(copy);
  });
});

describe("totalOutstanding", () => {
  it("sums what the group owes its creditors", () => {
    expect(totalOutstanding(members)).toBe(4000);
    expect(totalOutstanding([])).toBe(0);
  });
});
