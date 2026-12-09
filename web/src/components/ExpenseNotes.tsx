import { marked } from "marked";
import { type FormEvent, useState } from "react";

import { getCurrentUserId, updateExpense } from "../api/client";
import type { Expense } from "../types";

interface Props {
  groupId: number;
  expense: Expense;
  onSaved: () => void;
}

export function ExpenseNotes({ groupId, expense, onSaved }: Props) {
  const [editing, setEditing] = useState(false);
  const [notes, setNotes] = useState(expense.notes ?? "");
  const [amount, setAmount] = useState((expense.amount_cents / 100).toFixed(2));
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const canEdit = expense.payer_id == getCurrentUserId();

  function startEditing() {
    setNotes(expense.notes ?? "");
    setAmount((expense.amount_cents / 100).toFixed(2));
    setError(null);
    setEditing(true);
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const amountCents = Math.floor(parseFloat(amount) * 100);
    if (!Number.isFinite(amountCents) || amountCents <= 0) {
      setError("Enter an amount like 12.50");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await updateExpense(groupId, expense.id, {
        notes: notes.trim() || null,
        ...(amountCents !== expense.amount_cents ? { amount_cents: amountCents } : {}),
      });
      setEditing(false);
      onSaved();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSaving(false);
    }
  }

  if (editing) {
    return (
      <form onSubmit={onSubmit}>
        <label>
          Amount
          <input value={amount} onChange={(e) => setAmount(e.target.value)} inputMode="decimal" />
        </label>
        <label>
          Notes (Markdown)
          <textarea value={notes} onChange={(e) => setNotes(e.target.value)} rows={4} maxLength={4000} />
        </label>
        {error && <p role="alert">{error}</p>}
        <button type="submit" disabled={saving}>
          Save
        </button>
        <button type="button" onClick={() => setEditing(false)}>
          Cancel
        </button>
      </form>
    );
  }

  return (
    <div>
      {expense.notes && (
        <div className="expense-notes" dangerouslySetInnerHTML={{ __html: marked.parse(expense.notes, { async: false }) }} />
      )}
      {canEdit && (
        <button type="button" onClick={startEditing}>
          {expense.notes ? "Edit" : "Add notes"}
        </button>
      )}
    </div>
  );
}
