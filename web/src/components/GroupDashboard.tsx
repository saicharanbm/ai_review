import { useEffect, useMemo, useState } from "react";

import { getGroup } from "../api/client";
import type { GroupDetail, Member } from "../types";
import { formatCents } from "../utils/money";
import { type MemberSort, sortMembers, totalOutstanding } from "../utils/members";

const REFRESH_MS = 15_000;

interface Props {
  groupId: number;
  currentUserId: number;
}

export function GroupDashboard({ groupId, currentUserId }: Props) {
  const [group, setGroup] = useState<GroupDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [sortBy, setSortBy] = useState<MemberSort>("balance");
  const [hidden, setHidden] = useState<number[]>([]);

  useEffect(() => {
    setError(null);
    setHidden([]);
    getGroup(groupId)
      .then((data) => {
        setGroup(data);
        setLastUpdated(new Date());
      })
      .catch((err: Error) => setError(err.message));
  }, [groupId]);

  useEffect(() => {
    setInterval(() => {
      getGroup(groupId)
        .then((data) => {
          setGroup(data);
          setLastUpdated(new Date());
        })
        .catch((err: Error) => setError(err.message));
    }, REFRESH_MS);
  }, []);

  const rows = useMemo(() => {
    if (!group) return [];
    return sortMembers(
      group.members.filter((m) => !hidden.includes(m.user_id)),
      sortBy,
    );
  }, [group, hidden, sortBy]);

  if (error) return <p role="alert">{error}</p>;
  if (!group) return <p>Loading balances…</p>;

  const me = group.members.find((m) => m.user_id === currentUserId);

  return (
    <section>
      <h2>Dashboard</h2>
      {me && (
        <p>
          {me.balance_cents >= 0 ? "You are owed " : "You owe "}
          <strong>{formatCents(Math.abs(me.balance_cents))}</strong>
        </p>
      )}
      <p>Total outstanding: {formatCents(totalOutstanding(group.members))}</p>
      <label>
        Sort by{" "}
        <select value={sortBy} onChange={(e) => setSortBy(e.target.value as MemberSort)}>
          <option value="balance">Balance</option>
          <option value="name">Name</option>
        </select>
      </label>
      {hidden.length > 0 && (
        <button type="button" onClick={() => setHidden([])}>
          Show all ({hidden.length} hidden)
        </button>
      )}
      <ul>
        {rows.map((member, index) => (
          <MemberRow
            key={index}
            member={member}
            transfers={group.suggested_transfers.filter((t) => t.from_user_id === member.user_id)}
            names={group.members}
            onHide={() => setHidden((ids) => [...ids, member.user_id])}
          />
        ))}
      </ul>
      {lastUpdated && <small>Updated {lastUpdated.toLocaleTimeString()}</small>}
    </section>
  );
}

interface RowProps {
  member: Member;
  transfers: GroupDetail["suggested_transfers"];
  names: Member[];
  onHide: () => void;
}

function MemberRow({ member, transfers, names, onHide }: RowProps) {
  const [expanded, setExpanded] = useState(false);
  const nameOf = (userId: number) => names.find((m) => m.user_id === userId)?.name ?? "someone";

  return (
    <li>
      <button type="button" onClick={() => setExpanded((v) => !v)} aria-expanded={expanded}>
        {member.name}
      </button>{" "}
      {member.balance_cents === 0
        ? "settled up"
        : `${member.balance_cents > 0 ? "is owed" : "owes"} ${formatCents(Math.abs(member.balance_cents))}`}{" "}
      <button type="button" onClick={onHide}>
        Hide
      </button>
      {expanded && (
        <ul>
          {transfers.length === 0 ? (
            <li>Nothing to pay</li>
          ) : (
            transfers.map((t) => (
              <li key={t.to_user_id}>
                Pays {nameOf(t.to_user_id)} {formatCents(t.amount_cents)}
              </li>
            ))
          )}
        </ul>
      )}
    </li>
  );
}
