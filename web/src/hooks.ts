import { useCallback, useEffect, useState } from "react";
import { api } from "./api";

// useFetch("/bookings/") → { data, error, loading, reload }
export function useFetch<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(!!path);
  const reload = useCallback(() => {
    if (!path) return;
    setLoading(true);
    api<T>(path).then((d) => { setData(d); setError(""); }).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, [path]);
  useEffect(reload, [reload]);
  return { data, error, loading, reload };
}

export const iso = (d: Date) => {
  const z = new Date(d.getTime() - d.getTimezoneOffset() * 60000);
  return z.toISOString().slice(0, 10);
};
// تاريخ مكتمل وصالح بصيغة yyyy-mm-dd (أثناء الكتابة يمر الحقل بقيم ناقصة)
export const isFullDate = (s: string) => /^\d{4}-\d{2}-\d{2}$/.test(s) && Number(s.slice(0, 4)) >= 2000 && !isNaN(new Date(s + "T00:00:00").getTime());
export const addDays = (s: string, n: number) => {
  if (!isFullDate(s)) return s;
  const d = new Date(s + "T00:00:00"); d.setDate(d.getDate() + n); return iso(d);
};
export const today = () => iso(new Date());
