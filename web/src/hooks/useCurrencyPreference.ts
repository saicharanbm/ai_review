import { useCallback, useState } from "react";

import { type CurrencyCode, DEFAULT_CURRENCY, isSupportedCurrency } from "../utils/currency";

const storageKey = (groupId: number) => `splitly.currency.${groupId}`;

export function readCurrencyPreference(groupId: number): CurrencyCode {
  try {
    const stored = localStorage.getItem(storageKey(groupId));
    return isSupportedCurrency(stored) ? stored : DEFAULT_CURRENCY;
  } catch {
    return DEFAULT_CURRENCY;
  }
}

/** Per-group display currency, remembered in this browser only. */
export function useCurrencyPreference(groupId: number) {
  const [state, setState] = useState(() => ({ groupId, currency: readCurrencyPreference(groupId) }));

  // Re-read when the group changes without remounting.
  const currency = state.groupId === groupId ? state.currency : readCurrencyPreference(groupId);
  if (state.groupId !== groupId) {
    setState({ groupId, currency });
  }

  const setCurrency = useCallback(
    (next: CurrencyCode) => {
      setState({ groupId, currency: next });
      try {
        localStorage.setItem(storageKey(groupId), next);
      } catch {
        // Storage can be unavailable (private mode); keep the in-memory choice.
      }
    },
    [groupId],
  );

  return [currency, setCurrency] as const;
}
