import { createContext, ReactNode, useContext, useEffect, useState } from "react";

// ترجمة مباشرة: t("نص عربي", "English text"). أبسط من ملفات المفاتيح لمشروع بهذا الحجم.
type Lang = "ar" | "en";
const Ctx = createContext<{ lang: Lang; toggle: () => void; t: (ar: string, en: string) => string }>(null!);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>(() => (localStorage.getItem("lang") as Lang) || "ar");
  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";   // NFR-10
    localStorage.setItem("lang", lang);
  }, [lang]);
  const t = (ar: string, en: string) => (lang === "ar" ? ar : en);
  return <Ctx.Provider value={{ lang, t, toggle: () => setLang(lang === "ar" ? "en" : "ar") }}>{children}</Ctx.Provider>;
}
export const useI18n = () => useContext(Ctx);

export const statusLabel = (s: string, t: (a: string, e: string) => string) => ({
  pending: t("بانتظار الدفع", "Awaiting payment"), confirmed: t("مؤكد", "Confirmed"),
  checked_in: t("الضيف في الشقة", "Checked in"), completed: t("منتهٍ", "Completed"), cancelled: t("ملغى", "Cancelled"),
  ready: t("جاهزة", "Ready"), cleaning: t("قيد التنظيف", "Cleaning"), maintenance: t("قيد الصيانة", "Maintenance"),
  open: t("مفتوحة", "Open"), done: t("منجزة", "Done"),
}[s] || s);

export function formatDate(d: string, lang: Lang) {
  return new Date(d + "T00:00:00").toLocaleDateString(lang === "ar" ? "ar-SY" : "en-GB", { day: "numeric", month: "short" });
}
