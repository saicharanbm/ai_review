import { useCallback, useEffect, useState } from "react";

import { listExpenses } from "../api/client";
import type { Expense } from "../types";

export function useExpenses(groupId: number) {
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    listExpenses(groupId, 50, 0, controller.signal)
      .then((page) => setExpenses(page.items))
      .catch((err: Error) => {
        if (err.name !== "AbortError") setError(err.message);
      });
    return () => controller.abort();
  }, [groupId, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);

  return { expenses, error, reload };
}
