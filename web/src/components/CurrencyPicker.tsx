import { type CurrencyCode, SUPPORTED_CURRENCIES, currencyName, isSupportedCurrency } from "../utils/currency";

interface Props {
  value: CurrencyCode;
  onChange: (currency: CurrencyCode) => void;
}

export function CurrencyPicker({ value, onChange }: Props) {
  return (
    <label>
      Show amounts in{" "}
      <select
        value={value}
        onChange={(e) => {
          if (isSupportedCurrency(e.target.value)) onChange(e.target.value);
        }}
      >
        {SUPPORTED_CURRENCIES.map((code) => (
          <option key={code} value={code}>
            {code} ({currencyName(code)})
          </option>
        ))}
      </select>
    </label>
  );
}
