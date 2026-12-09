import { deleteExpense } from "../api/client";
import { useExpenses } from "../hooks/useExpenses";
import { useGroup } from "../hooks/useGroup";
import type { User } from "../types";
import { AddExpenseForm } from "./AddExpenseForm";
import { ExpenseList } from "./ExpenseList";
import { GroupDashboard } from "./GroupDashboard";
import { GroupSwitcher } from "./GroupSwitcher";

interface Props {
  groupId: number;
  me: User;
  onBack: () => void;
  onSwitchGroup: (groupId: number) => void;
}

export function GroupPage({ groupId, me, onBack, onSwitchGroup }: Props) {
  const group = useGroup(groupId);
  const expenses = useExpenses(groupId);

  function refreshAll() {
    group.reload();
    expenses.reload();
  }

  async function onDelete(expenseId: number) {
    await deleteExpense(groupId, expenseId);
    refreshAll();
  }

  if (group.loading && !group.data) return <p>Loading…</p>;
  if (group.error || !group.data) return <p role="alert">{group.error ?? "Group not found"}</p>;

  return (
    <main>
      <button type="button" onClick={onBack}>
        ← All groups
      </button>
      <GroupSwitcher groupId={groupId} onSwitch={onSwitchGroup} />
      <h1>{group.data.name}</h1>
      <GroupDashboard groupId={groupId} currentUserId={me.id} />
      <AddExpenseForm key={groupId} groupId={groupId} members={group.data.members} onAdded={refreshAll} />
      <h2>Expenses</h2>
      {expenses.error && <p role="alert">{expenses.error}</p>}
      <ExpenseList
        expenses={expenses.expenses}
        members={group.data.members}
        currentUserId={me.id}
        onDelete={onDelete}
      />
    </main>
  );
}
