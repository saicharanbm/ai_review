import { useCallback, useEffect, useState } from "react";

import { getGroup } from "../api/client";
import type { GroupDetail } from "../types";

interface GroupState {
  data: GroupDetail | null;
  error: string | null;
  loading: boolean;
}

export function useGroup(groupId: number) {
  const [state, setState] = useState<GroupState>({ data: null, error: null, loading: true });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let ignore = false;
    setState((prev) => ({ ...prev, loading: true, error: null }));
    getGroup(groupId)
      .then((data) => {
        if (!ignore) setState({ data, error: null, loading: false });
      })
      .catch((err: Error) => {
        if (!ignore) setState({ data: null, error: err.message, loading: false });
      });
    return () => {
      ignore = true;
    };
  }, [groupId, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);

  return { ...state, reload };
}
