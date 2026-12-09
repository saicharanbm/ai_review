export interface User {
  id: number;
  email: string;
  name: string;
}

export interface GroupSummary {
  id: number;
  name: string;
  created_at: string;
  my_balance_cents: number;
}

export interface Member {
  user_id: number;
  name: string;
  balance_cents: number;
}

export interface Transfer {
  from_user_id: number;
  to_user_id: number;
  amount_cents: number;
}

export interface GroupDetail {
  id: number;
  name: string;
  created_at: string;
  members: Member[];
  suggested_transfers: Transfer[];
}

export type Currency = "USD" | "EUR" | "GBP" | "CAD" | "AUD" | "INR";

export const CURRENCIES: Currency[] = ["USD", "EUR", "GBP", "CAD", "AUD", "INR"];

export interface Share {
  user_id: number;
  amount_cents: number;
}

export interface Expense {
  id: number;
  group_id: number;
  payer_id: number;
  description: string;
  amount_cents: number;
  currency: Currency;
  created_at: string;
  shares: Share[];
}

export interface ExpensePage {
  items: Expense[];
  total: number;
}

export interface NewExpense {
  description: string;
  amount_cents: number;
  currency?: Currency;
  payer_id?: number;
  participant_ids: number[];
}
