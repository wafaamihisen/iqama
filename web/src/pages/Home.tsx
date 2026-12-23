import { FormEvent, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Apartment, Page } from "../api";
import ApartmentCard from "../components/ApartmentCard";
import { addDays, isFullDate, today, useFetch } from "../hooks";
import { useI18n } from "../i18n";

export default function Home() {
  const { t } = useI18n();
  const [params, setParams] = useSearchParams();
  const [form, setForm] = useState({
    city: params.get("city") || "", check_in: params.get("check_in") || "",
    check_out: params.get("check_out") || "", guests: params.get("guests") || "2",
  });
  const qs = params.toString();
  const { data, error, loading } = useFetch<Page<Apartment>>(`/apartments/?${qs}`);
  const { data: cities } = useFetch<string[]>("/apartments/cities/");

  function submit(e: FormEvent) {
    e.preventDefault();
    const next: Record<string, string> = {};
    Object.entries(form).forEach(([k, v]) => v && (next[k] = v));
    setParams(next);
  }
  const set = (k: keyof typeof form) => (e: { target: { value: string } }) => setForm({ ...form, [k]: e.target.value });

  return (
    <div className="wrap">
      <section className="hero">
        <h1>{t("بيت مفروش، جاهز لوصولك", "A furnished home, ready when you arrive")}</h1>
        <p>{t("شقق نظيفة في دمشق واللاذقية وحلب وإدلب، تحجزها وتدفع عربونها في دقائق، ونرسل لك تعليمات الدخول قبل وصولك بيوم.",
              "Clean apartments in Damascus, Latakia, Aleppo and Idlib. Book and pay the deposit in minutes; we send entry instructions the day before you arrive.")}</p>
        <form className="search" onSubmit={submit}>
          <label className="field">{t("المدينة", "City")}
            <select value={form.city} onChange={set("city")}>
              <option value="">{t("كل المدن", "All cities")}</option>
              {(cities || []).map((c) => <option key={c}>{c}</option>)}
            </select>
          </label>
          <label className="field">{t("الوصول", "Check-in")}
            <input type="date" min={today()} value={form.check_in}
              onChange={(e) => { const v = e.target.value; setForm({ ...form, check_in: v, check_out: !isFullDate(v) || form.check_out > v ? form.check_out : addDays(v, 2) }); }} />
          </label>
          <label className="field">{t("المغادرة", "Check-out")}
            <input type="date" min={form.check_in ? addDays(form.check_in, 1) : today()} value={form.check_out} onChange={set("check_out")} />
          </label>
          <label className="field">{t("الأشخاص", "Guests")}
            <input type="number" min={1} max={12} value={form.guests} onChange={set("guests")} />
          </label>
          <button className="btn">{t("ابحث", "Search")}</button>
        </form>
      </section>

      {error && <div className="alert">{error}</div>}
      {!loading && data?.count === 0 && (
        <div className="empty">{t("لا توجد شقق متاحة لهذه التواريخ. جرّب تواريخ أخرى أو مدينة أخرى.",
          "No apartments are free for these dates. Try other dates or another city.")}</div>
      )}
      <div className="cards">
        {data?.results.map((a) => <ApartmentCard key={a.id} a={a} query={qs ? `?${qs}` : ""} />)}
      </div>
    </div>
  );
}
