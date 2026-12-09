import type { Expense, Member } from "../types";
import { formatCents } from "../utils/money";
import { ExpenseNotes } from "./ExpenseNotes";

interface Props {
  groupId: number;
  expenses: Expense[];
  members: Member[];
  currentUserId: number;
  onDelete: (expenseId: number) => void;
  onChanged: () => void;
}

export function ExpenseList({ groupId, expenses, members, currentUserId, onDelete, onChanged }: Props) {
  const names = new Map(members.map((m) => [m.user_id, m.name]));

  if (expenses.length === 0) {
    return <p>No expenses yet.</p>;
  }

  return (
    <ul>
      {expenses.map((expense) => (
        <li key={expense.id}>
          <strong>{expense.description}</strong> {formatCents(expense.amount_cents)} paid by{" "}
          {names.get(expense.payer_id) ?? "unknown"}
          {expense.payer_id === currentUserId && (
            <button type="button" onClick={() => onDelete(expense.id)}>
              Delete
            </button>
          )}
          <ExpenseNotes groupId={groupId} expense={expense} onSaved={onChanged} />
        </li>
      ))}
    </ul>
  );
}
