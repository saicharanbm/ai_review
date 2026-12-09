import type { Member } from "../types";

export type MemberSort = "balance" | "name";

/** Returns a new array; biggest creditors first for "balance", alphabetical for "name". */
export function sortMembers(members: Member[], sortBy: MemberSort): Member[] {
  const sorted = [...members];
  if (sortBy === "name") {
    sorted.sort((a, b) => a.name.localeCompare(b.name) || a.user_id - b.user_id);
  } else {
    sorted.sort((a, b) => b.balance_cents - a.balance_cents || a.user_id - b.user_id);
  }
  return sorted;
}

export function totalOutstanding(members: Member[]): number {
  return members.reduce((sum, m) => (m.balance_cents > 0 ? sum + m.balance_cents : sum), 0);
}
