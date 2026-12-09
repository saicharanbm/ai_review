import type {
  Expense,
  ExpensePage,
  GroupDetail,
  GroupSummary,
  NewExpense,
  NewRecurringExpense,
  RecurringExpense,
  RecurringExpenseUpdate,
  User,
} from "../types";

const API_URL: string = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const TOKEN_KEY = "splitly.token";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token === null) {
    localStorage.removeItem(TOKEN_KEY);
  } else {
    localStorage.setItem(TOKEN_KEY, token);
  }
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body !== undefined && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const resp = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (resp.status === 401) {
    setToken(null);
  }
  if (!resp.ok) {
    let message = resp.statusText;
    try {
      const body = await resp.json();
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      // non-JSON error body; keep statusText
    }
    throw new ApiError(resp.status, message);
  }
  if (resp.status === 204) {
    return undefined as T;
  }
  return (await resp.json()) as T;
}

export async function login(email: string, password: string): Promise<void> {
  const { access_token } = await api<{ access_token: string }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  setToken(access_token);
}

export const getMe = (signal?: AbortSignal) => api<User>("/users/me", { signal });

export const listGroups = (signal?: AbortSignal) => api<GroupSummary[]>("/groups", { signal });

export const getGroup = (groupId: number, signal?: AbortSignal) =>
  api<GroupDetail>(`/groups/${groupId}`, { signal });

export const listExpenses = (groupId: number, limit = 50, offset = 0, signal?: AbortSignal) =>
  api<ExpensePage>(`/groups/${groupId}/expenses?limit=${limit}&offset=${offset}`, { signal });

export const createExpense = (groupId: number, expense: NewExpense) =>
  api<Expense>(`/groups/${groupId}/expenses`, { method: "POST", body: JSON.stringify(expense) });

export const deleteExpense = (groupId: number, expenseId: number) =>
  api<void>(`/groups/${groupId}/expenses/${expenseId}`, { method: "DELETE" });

export const listRecurring = (groupId: number, signal?: AbortSignal) =>
  api<RecurringExpense[]>(`/groups/${groupId}/recurring`, { signal });

export const createRecurring = (groupId: number, recurring: NewRecurringExpense) =>
  api<RecurringExpense>(`/groups/${groupId}/recurring`, { method: "POST", body: JSON.stringify(recurring) });

export const updateRecurring = (groupId: number, recurringId: number, patch: RecurringExpenseUpdate) =>
  api<RecurringExpense>(`/groups/${groupId}/recurring/${recurringId}`, {
    method: "PATCH",
    body: JSON.stringify(patch),
  });

export const deleteRecurring = (groupId: number, recurringId: number) =>
  api<void>(`/groups/${groupId}/recurring/${recurringId}`, { method: "DELETE" });
