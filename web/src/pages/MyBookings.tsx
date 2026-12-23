import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, Booking, money, Page } from "../api";
import { useFetch } from "../hooks";
import { formatDate, statusLabel, useI18n } from "../i18n";

export default function MyBookings() {
  const { t, lang } = useI18n();
  const [params] = useSearchParams();
  const { data, reload, error } = useFetch<Page<Booking>>("/bookings/");
  const [msg, setMsg] = useState(params.get("new") ? t("تم إنشاء الحجز. ادفع العربون خلال 15 دقيقة لتأكيده.", "Booking created. Pay the deposit within 15 minutes to confirm it.") : "");
  const [review, setReview] = useState<{ booking: number; rating: number; comment: string } | null>(null);

  async function run(fn: () => Promise<unknown>, ok: string) {
    try { await fn(); setMsg(ok); reload(); } catch (e: any) { setMsg(e.message); }
  }
  async function cancel(b: Booking) {
    const { refund } = await api<{ refund: number }>(`/bookings/${b.id}/refund_preview/`);
    if (confirm(t(`سيتم إلغاء الحجز واسترداد ${money(refund)}. متابعة؟`, `Cancel and refund ${money(refund)}?`)))
      run(() => api(`/bookings/${b.id}/cancel/`, { method: "POST" }), t("تم إلغاء الحجز.", "Booking cancelled."));
  }

  return (
    <div className="wrap" style={{ padding: "2rem 0 4rem" }}>
      <h1 style={{ fontSize: "2rem" }}>{t("حجوزاتي", "My bookings")}</h1>
      {msg && <div className="alert ok" style={{ marginBottom: "1rem" }}>{msg}</div>}
      {error && <div className="alert">{error}</div>}
      {data?.count === 0 && <div className="empty">{t("لا حجوزات بعد. ابحث عن شقة واحجز أول إقامة.", "No bookings yet. Find an apartment to book your first stay.")}</div>}
      <div style={{ display: "grid", gap: "1rem" }}>
        {data?.results.map((b) => (
          <div key={b.id} className="panel row" style={{ justifyContent: "space-between" }}>
            <div>
              <h3 style={{ margin: 0 }}>{b.apartment_name}</h3>
              <span className="muted">{b.city} · {formatDate(b.check_in, lang)} – {formatDate(b.check_out, lang)} · {b.nights} {t("ليالٍ", "nights")}</span>
              <div className="row small" style={{ marginTop: ".35rem" }}>
                <span className={`badge ${b.status}`}>{statusLabel(b.status, t)}</span>
                <span className="num">{t("المجموع", "Total")} {money(b.total_price)}</span>
                <span className="num muted">{t("المدفوع", "Paid")} {money(b.paid_amount)}</span>
              </div>
            </div>
            <div className="row">
              {b.status === "pending" && <button className="btn" onClick={() => run(() => api(`/bookings/${b.id}/pay/`, { method: "POST", body: {} }), t("تم الدفع وتأكيد الحجز.", "Paid. Your booking is confirmed."))}>
                {t(`ادفع العربون ${money(b.deposit)}`, `Pay deposit ${money(b.deposit)}`)}</button>}
              {(b.status === "pending" || b.status === "confirmed") && <button className="btn danger" onClick={() => cancel(b)}>{t("إلغاء الحجز", "Cancel booking")}</button>}
              {b.status === "completed" && !b.has_review && <button className="btn ghost" onClick={() => setReview({ booking: b.id, rating: 5, comment: "" })}>{t("قيّم إقامتك", "Rate your stay")}</button>}
            </div>
          </div>
        ))}
      </div>

      {review && (
        <dialog open>
          <h3>{t("كيف كانت إقامتك؟", "How was your stay?")}</h3>
          <div className="form">
            <div className="row">{[1, 2, 3, 4, 5].map((n) => (
              <button key={n} className={`btn sm ${n <= review.rating ? "" : "ghost"}`} onClick={() => setReview({ ...review, rating: n })}>★ {n}</button>
            ))}</div>
            <textarea placeholder={t("اكتب رأيك (اختياري)", "Your comments (optional)")} value={review.comment} onChange={(e) => setReview({ ...review, comment: e.target.value })} />
            <div className="row">
              <button className="btn" onClick={() => { run(() => api("/reviews/", { body: review }), t("شكراً على تقييمك.", "Thanks for your review.")); setReview(null); }}>{t("أرسل التقييم", "Send review")}</button>
              <button className="btn ghost" onClick={() => setReview(null)}>{t("إغلاق", "Close")}</button>
            </div>
          </div>
        </dialog>
      )}
    </div>
  );
}
