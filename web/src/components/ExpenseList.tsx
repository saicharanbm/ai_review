import type { Expense, Member } from "../types";
import type { CurrencyCode } from "../utils/currency";
import { formatCents } from "../utils/money";

interface Props {
  expenses: Expense[];
  members: Member[];
  currentUserId: number;
  onDelete: (expenseId: number) => void;
  currency: CurrencyCode;
}

export function ExpenseList({ expenses, members, currentUserId, onDelete, currency }: Props) {
  const names = new Map(members.map((m) => [m.user_id, m.name]));

  if (expenses.length === 0) {
    return <p>No expenses yet.</p>;
  }

  return (
    <ul>
      {expenses.map((expense) => (
        <li key={expense.id}>
          <strong>{expense.description}</strong> {formatCents(expense.amount_cents, currency)} paid by{" "}
          {names.get(expense.payer_id) ?? "unknown"}
          {expense.payer_id === currentUserId && (
            <button type="button" onClick={() => onDelete(expense.id)}>
              Delete
            </button>
          )}
        </li>
      ))}
    </ul>
  );
}
