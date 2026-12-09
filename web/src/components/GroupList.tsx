import { useEffect, useState } from "react";

import { listGroups } from "../api/client";
import { readCurrencyPreference } from "../hooks/useCurrencyPreference";
import type { GroupSummary } from "../types";
import { formatCents } from "../utils/money";

interface Props {
  onOpen: (groupId: number) => void;
}

export function GroupList({ onOpen }: Props) {
  const [groups, setGroups] = useState<GroupSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    listGroups(controller.signal)
      .then(setGroups)
      .catch((err: Error) => {
        if (err.name !== "AbortError") setError(err.message);
      });
    return () => controller.abort();
  }, []);

  if (error) return <p role="alert">{error}</p>;
  if (!groups) return <p>Loading…</p>;

  return (
    <main>
      <h1>Your groups</h1>
      <ul>
        {groups.map((g) => (
          <li key={g.id}>
            <button type="button" onClick={() => onOpen(g.id)}>
              {g.name}
            </button>{" "}
            {g.my_balance_cents === 0 ? "settled up" : formatCents(g.my_balance_cents, readCurrencyPreference(g.id))}
          </li>
        ))}
      </ul>
    </main>
  );
}
