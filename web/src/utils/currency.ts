/** Currencies we can display. All use two minor units, matching how amounts are stored (cents). */
export const SUPPORTED_CURRENCIES = ["USD", "EUR", "GBP", "INR", "CAD", "AUD"] as const;

export type CurrencyCode = (typeof SUPPORTED_CURRENCIES)[number];

export const DEFAULT_CURRENCY: CurrencyCode = "USD";

export function isSupportedCurrency(value: unknown): value is CurrencyCode {
  return typeof value === "string" && (SUPPORTED_CURRENCIES as readonly string[]).includes(value);
}

export function currencyName(code: CurrencyCode, locale = "en-US"): string {
  return new Intl.DisplayNames([locale], { type: "currency" }).of(code) ?? code;
}
