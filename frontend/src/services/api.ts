import { PurchaseItem, SearchResponse, UserPreferences } from "../types";

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(path, options);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => apiFetch<any>("/api/health"),
  getPreferences: () => apiFetch<UserPreferences>("/api/preferences"),
  updatePreferences: (body: Partial<UserPreferences>) =>
    apiFetch<UserPreferences>("/api/preferences", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  resetDemo: () => apiFetch<any>("/api/demo/reset", { method: "POST" }),
  syncEmbeddings: () => apiFetch<any>("/api/embeddings/sync", { method: "POST" }),

  getDashboard: (params?: { category?: string; seller?: string }) => {
    const qs = new URLSearchParams();
    if (params?.category) qs.set("category", params.category);
    if (params?.seller) qs.set("seller", params.seller);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiFetch<any>(`/api/dashboard${suffix}`);
  },

  getPurchases: (params?: Record<string, string>) => {
    const qs = new URLSearchParams(params || {});
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiFetch<{ total: number; items: PurchaseItem[] }>(`/api/purchases${suffix}`);
  },
  getPurchase: (id: number) => apiFetch<any>(`/api/purchases/${id}`),
  createPurchase: (body: Record<string, any>) =>
    apiFetch<PurchaseItem>("/api/purchases", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  updatePurchase: (id: number, body: Record<string, any>) =>
    apiFetch<PurchaseItem>(`/api/purchases/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  deletePurchase: (id: number) =>
    apiFetch<any>(`/api/purchases/${id}`, { method: "DELETE" }),

  previewInvoiceFile: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiFetch<any>("/api/invoices/preview", { method: "POST", body: fd });
  },
  previewInvoiceText: (receipt_text: string) =>
    apiFetch<any>("/api/invoices/preview-text", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ receipt_text }),
    }),

  search: (body: {
    query: string;
    selected_purchase_id?: number | null;
    confirmed_conditions?: Record<string, boolean>;
    mode?: "param2_exception_aware" | "param2_semantic" | "keyword_baseline";
    language?: string;
  }) =>
    apiFetch<SearchResponse>("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  assess: (body: {
    purchase_id: number;
    issue_category: string;
    confirmed_conditions: Record<string, boolean>;
    query?: string;
    language?: string;
  }) =>
    apiFetch<any>("/api/assess", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  getPolicies: (params?: Record<string, string>) => {
    const qs = new URLSearchParams(params || {});
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiFetch<any>(`/api/policies${suffix}`);
  },
  searchPoliciesCrossLingual: (body: { query: string; target_language?: string; top_k?: number }) =>
    apiFetch<any>("/api/policies/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  compareSellers: (product_query: string) =>
    apiFetch<any>("/api/policies/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ product_query }),
    }),
  detectConflicts: (body: { seller_name?: string; category?: string; product_name?: string }) =>
    apiFetch<any>("/api/policies/conflicts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  getWarranties: (status?: string) => {
    const suffix = status ? `?status=${encodeURIComponent(status)}` : "";
    return apiFetch<any>(`/api/warranties${suffix}`);
  },

  getReminders: () => apiFetch<any>("/api/reminders"),
  createReminder: (body: { purchase_id?: number | null; title: string; reminder_type: string; due_date: string; notes?: string }) =>
    apiFetch<any>("/api/reminders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  updateReminder: (id: number, body: { is_completed?: boolean }) =>
    apiFetch<any>(`/api/reminders/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  deleteReminder: (id: number) => apiFetch<any>(`/api/reminders/${id}`, { method: "DELETE" }),

  getEvaluationResults: () => apiFetch<any>("/api/evaluation/results"),
  runEvaluation: (split: string = "test") =>
    apiFetch<any>(`/api/evaluation/run?split=${encodeURIComponent(split)}`, { method: "POST" }),
};
