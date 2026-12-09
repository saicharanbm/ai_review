import { type FormEvent, useState } from "react";

import { createExpense } from "../api/client";
import { CURRENCIES, type Currency, type Member } from "../types";
import { parseCents } from "../utils/money";

interface Props {
  groupId: number;
  members: Member[];
  onAdded: () => void;
}

export function AddExpenseForm({ groupId, members, onAdded }: Props) {
  const [description, setDescription] = useState("");
  const [amount, setAmount] = useState("");
  const [currency, setCurrency] = useState<Currency>("USD");
  const [participantIds, setParticipantIds] = useState<number[]>(() => members.map((m) => m.user_id));
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  function toggle(userId: number) {
    setParticipantIds((ids) => (ids.includes(userId) ? ids.filter((id) => id !== userId) : [...ids, userId]));
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const amountCents = parseCents(amount);
    if (amountCents === null || amountCents === 0) {
      setError("Enter an amount like 12.50");
      return;
    }
    if (participantIds.length === 0) {
      setError("Pick at least one person");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await createExpense(groupId, {
        description: description.trim(),
        amount_cents: amountCents,
        currency,
        participant_ids: participantIds,
      });
      setDescription("");
      setAmount("");
      onAdded();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={onSubmit}>
      <h2>Add expense</h2>
      <input value={description} onChange={(e) => setDescription(e.target.value)} placeholder="What for?" required />
      <input value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="0.00" inputMode="decimal" />
      <select value={currency} onChange={(e) => setCurrency(e.target.value as Currency)} aria-label="Currency">
        {CURRENCIES.map((c) => (
          <option key={c} value={c}>
            {c}
          </option>
        ))}
      </select>
      <fieldset>
        <legend>Split between</legend>
        {members.map((m) => (
          <label key={m.user_id}>
            <input type="checkbox" checked={participantIds.includes(m.user_id)} onChange={() => toggle(m.user_id)} />
            {m.name}
          </label>
        ))}
      </fieldset>
      {error && <p role="alert">{error}</p>}
      <button type="submit" disabled={submitting}>
        Add
      </button>
    </form>
  );
}
