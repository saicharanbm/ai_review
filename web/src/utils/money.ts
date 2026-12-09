const AMOUNT_PATTERN = /^(\d{1,9})(?:\.(\d{1,2}))?$/;

/**
 * Parse a user-typed amount like "12", "12.5" or "12.34" into integer cents.
 * Works on the string directly so we never go through floating point.
 * Returns null for anything that isn't a plain non-negative amount.
 */
export function parseCents(input: string): number | null {
  const match = AMOUNT_PATTERN.exec(input.trim());
  if (!match) return null;
  const [, whole, fraction = ""] = match;
  return Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
}

const formatters = new Map<string, Intl.NumberFormat>();

export function formatCents(cents: number, currency = "USD", locale = "en-US"): string {
  const key = `${locale}|${currency}`;
  let formatter = formatters.get(key);
  if (!formatter) {
    formatter = new Intl.NumberFormat(locale, { style: "currency", currency });
    formatters.set(key, formatter);
  }
  return formatter.format(cents / 100);
}
