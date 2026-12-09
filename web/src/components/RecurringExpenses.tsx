import { type FormEvent, useCallback, useEffect, useState } from "react";

import { createRecurring, deleteRecurring, listRecurring, updateRecurring } from "../api/client";
import type { Frequency, Member, RecurringExpense } from "../types";
import { formatCents, parseCents } from "../utils/money";
import { formatRunDate, frequencyLabel, toDateInputValue } from "../utils/schedule";

interface Props {
  groupId: number;
  members: Member[];
  currentUserId: number;
}

export function RecurringExpenses({ groupId, members, currentUserId }: Props) {
  const [items, setItems] = useState<RecurringExpense[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    listRecurring(groupId, controller.signal)
      .then(setItems)
      .catch((err: Error) => {
        if (err.name !== "AbortError") setError(err.message);
      });
    return () => controller.abort();
  }, [groupId, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);
  const names = new Map(members.map((m) => [m.user_id, m.name]));

  async function run(action: () => Promise<unknown>) {
    setError(null);
    try {
      await action();
      reload();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <section>
      <h2>Recurring</h2>
      {error && <p role="alert">{error}</p>}
      {items.length === 0 ? (
        <p>No recurring expenses.</p>
      ) : (
        <ul>
          {items.map((item) => {
            const canEdit = item.payer_id === currentUserId;
            return (
              <li key={item.id}>
                <strong>{item.description}</strong> {formatCents(item.amount_cents)} ·{" "}
                {frequencyLabel(item.frequency)} · paid by {names.get(item.payer_id) ?? "unknown"} ·{" "}
                {item.active ? `next on ${formatRunDate(item.next_run_at)}` : "paused"}
                {canEdit && (
                  <>
                    {" "}
                    <button
                      type="button"
                      onClick={() => run(() => updateRecurring(groupId, item.id, { active: !item.active }))}
                    >
                      {item.active ? "Pause" : "Resume"}
                    </button>
                    <button type="button" onClick={() => run(() => deleteRecurring(groupId, item.id))}>
                      Remove
                    </button>
                  </>
                )}
              </li>
            );
          })}
        </ul>
      )}
      <AddRecurringForm key={groupId} groupId={groupId} members={members} onAdded={reload} />
    </section>
  );
}

interface FormProps {
  groupId: number;
  members: Member[];
  onAdded: () => void;
}

function AddRecurringForm({ groupId, members, onAdded }: FormProps) {
  const [description, setDescription] = useState("");
  const [amount, setAmount] = useState("");
  const [frequency, setFrequency] = useState<Frequency>("monthly");
  const [startDate, setStartDate] = useState(() => toDateInputValue(new Date()));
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
      await createRecurring(groupId, {
        description: description.trim(),
        amount_cents: amountCents,
        participant_ids: participantIds,
        frequency,
        start_date: startDate,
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
      <h3>Add recurring expense</h3>
      <input value={description} onChange={(e) => setDescription(e.target.value)} placeholder="e.g. Rent" required />
      <input value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="0.00" inputMode="decimal" />
      <select value={frequency} onChange={(e) => setFrequency(e.target.value as Frequency)}>
        <option value="weekly">{frequencyLabel("weekly")}</option>
        <option value="monthly">{frequencyLabel("monthly")}</option>
      </select>
      <label>
        Starting
        <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} required />
      </label>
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
