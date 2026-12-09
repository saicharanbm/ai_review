import { useEffect, useState } from "react";

import { getMe, getToken, setToken } from "./api/client";
import { GroupList } from "./components/GroupList";
import { GroupPage } from "./components/GroupPage";
import { LoginForm } from "./components/LoginForm";
import type { User } from "./types";

export function App() {
  const [me, setMe] = useState<User | null>(null);
  const [checked, setChecked] = useState(false);
  const [groupId, setGroupId] = useState<number | null>(null);

  function loadMe() {
    if (!getToken()) {
      setChecked(true);
      return;
    }
    getMe()
      .then(setMe)
      .catch(() => setMe(null))
      .finally(() => setChecked(true));
  }

  useEffect(loadMe, []);

  if (!checked) return null;
  if (!me) return <LoginForm onLoggedIn={loadMe} />;

  return (
    <>
      <header>
        Signed in as {me.name}{" "}
        <button
          type="button"
          onClick={() => {
            setToken(null);
            setMe(null);
          }}
        >
          Sign out
        </button>
      </header>
      {groupId === null ? (
        <GroupList onOpen={setGroupId} />
      ) : (
        <GroupPage groupId={groupId} me={me} onBack={() => setGroupId(null)} onSwitchGroup={setGroupId} />
      )}
    </>
  );
}
