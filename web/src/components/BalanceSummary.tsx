import type { GroupDetail } from "../types";
import type { CurrencyCode } from "../utils/currency";
import { formatCents } from "../utils/money";

interface Props {
  group: GroupDetail;
  currency: CurrencyCode;
}

export function BalanceSummary({ group, currency }: Props) {
  const names = new Map(group.members.map((m) => [m.user_id, m.name]));

  return (
    <section>
      <h2>Balances</h2>
      <ul>
        {group.members.map((m) => (
          <li key={m.user_id}>
            {m.name}: {m.balance_cents >= 0 ? "is owed " : "owes "}
            {formatCents(Math.abs(m.balance_cents), currency)}
          </li>
        ))}
      </ul>
      {group.suggested_transfers.length > 0 && (
        <>
          <h3>To settle up</h3>
          <ul>
            {group.suggested_transfers.map((t) => (
              <li key={`${t.from_user_id}-${t.to_user_id}`}>
                {names.get(t.from_user_id)} pays {names.get(t.to_user_id)} {formatCents(t.amount_cents, currency)}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
