// عميل HTTP صغير: يضيف رمز JWT، ويجدده تلقائياً عند انتهائه، ويوحّد رسائل الخطأ.
const BASE = import.meta.env.VITE_API_URL || "";

export type Role = "admin" | "owner" | "guest" | "worker";
export interface User { id: number; username: string; first_name: string; last_name: string; email: string; phone: string; role: Role }
export interface Amenity { id: number; name_ar: string; name_en: string; icon: string }
export interface Apartment {
  id: number; name: string; city: string; address: string; description: string; capacity: number; bedrooms: number;
  base_price: string; weekend_price: string | null; company_share?: string; status: "ready" | "cleaning" | "maintenance";
  is_active: boolean; owner?: number; amenities_detail: Amenity[]; images: { id: number; image: string; is_main: boolean }[];
  rating: number | null; reviews_count: number; lat: string | null; lng: string | null;
}
export interface Quote { nights: { date: string; rule: "season" | "weekend" | "base"; price: number }[]; total: number; deposit: number }
export type BookingStatus = "pending" | "confirmed" | "checked_in" | "completed" | "cancelled";
export interface Booking {
  id: number; apartment: number; apartment_name: string; city?: string; guest?: number; guest_name?: string;
  check_in: string; check_out: string; nights?: number; guests_count?: number; total_price: string; deposit?: string;
  paid_amount?: string; status: BookingStatus; expires_at?: string | null; has_review?: boolean;
}
export interface Task {
  id: number; apartment: number; apartment_name: string; address: string; worker: number | null; worker_name: string | null;
  kind: "cleaning" | "repair"; title: string; due_date: string; status: "open" | "done"; photo: string | null;
}
export interface Page<T> { count: number; results: T[] }

export class ApiError extends Error {
  constructor(public status: number, message: string, public code?: string) { super(message); }
}

const tokens = {
  get access() { return localStorage.getItem("access"); },
  get refresh() { return localStorage.getItem("refresh"); },
  set(a: string, r?: string) { localStorage.setItem("access", a); if (r) localStorage.setItem("refresh", r); },
  clear() { localStorage.removeItem("access"); localStorage.removeItem("refresh"); },
};

function firstMessage(data: unknown): string {
  if (!data) return "حدث خطأ غير متوقع.";
  if (typeof data === "string") return data;
  if (Array.isArray(data)) return firstMessage(data[0]);
  if (typeof data === "object") {
    const d = data as Record<string, unknown>;
    if (d.detail) return String(d.detail);
    const [k, v] = Object.entries(d)[0] ?? [];
    return k === "non_field_errors" ? firstMessage(v) : `${k}: ${firstMessage(v)}`;
  }
  return String(data);
}

async function refresh(): Promise<boolean> {
  if (!tokens.refresh) return false;
  const r = await fetch(`${BASE}/api/auth/refresh/`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh: tokens.refresh }),
  });
  if (!r.ok) { tokens.clear(); return false; }
  tokens.set((await r.json()).access);
  return true;
}

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown; raw?: boolean } = {}, retry = true): Promise<T> {
  const isForm = opts.body instanceof FormData;
  const headers: Record<string, string> = {};
  if (!isForm && opts.body !== undefined) headers["Content-Type"] = "application/json";
  if (tokens.access) headers.Authorization = `Bearer ${tokens.access}`;
  const res = await fetch(`${BASE}/api${path}`, {
    method: opts.method || (opts.body ? "POST" : "GET"), headers,
    body: isForm ? (opts.body as FormData) : opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
  });
  if (res.status === 401 && retry && (await refresh())) return api<T>(path, opts, false);
  if (opts.raw && res.ok) return res as unknown as T;
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, firstMessage(data), data?.code);
  return data as T;
}

export async function login(username: string, password: string) {
  const r = await api<{ access: string; refresh: string }>("/auth/login/", { body: { username, password } }, false);
  tokens.set(r.access, r.refresh);
  return api<User>("/auth/me/");
}
export const logout = () => tokens.clear();
export const hasToken = () => !!tokens.access;

export const money = (v: string | number | null | undefined) =>
  v == null ? "—" : `$${Number(v).toLocaleString("en-US", { maximumFractionDigits: 2 })}`;
