import { useEffect, useState } from "react";

import { listGroups } from "../api/client";
import type { GroupSummary } from "../types";

interface Props {
  groupId: number;
  onSwitch: (groupId: number) => void;
}

export function GroupSwitcher({ groupId, onSwitch }: Props) {
  const [groups, setGroups] = useState<GroupSummary[]>([]);

  useEffect(() => {
    const controller = new AbortController();
    listGroups(controller.signal)
      .then(setGroups)
      .catch(() => setGroups([]));
    return () => controller.abort();
  }, []);

  if (groups.length < 2) return null;

  return (
    <select value={groupId} onChange={(e) => onSwitch(Number(e.target.value))} aria-label="Switch group">
      {groups.map((g) => (
        <option key={g.id} value={g.id}>
          {g.name}
        </option>
      ))}
    </select>
  );
}
