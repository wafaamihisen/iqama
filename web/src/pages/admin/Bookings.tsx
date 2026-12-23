import { FormEvent, useState } from "react";
import { api, Apartment, Booking, money, Page } from "../../api";
import { useFetch } from "../../hooks";
import { formatDate, statusLabel, useI18n } from "../../i18n";

const STATUSES = ["", "pending", "confirmed", "checked_in", "completed", "cancelled"];

export default function AdminBookings() {
  const { t, lang } = useI18n();
  const [status, setStatus] = useState("");
  const { data, reload } = useFetch<Page<Booking>>(`/bookings/?status=${status}`);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [adding, setAdding] = useState(false);

  async function act(path: string, body: object = {}, ok = t("تم.", "Done.")) {
    try { await api(path, { method: "POST", body }); setMsg({ ok: true, text: ok }); reload(); }
    catch (e: any) { setMsg({ ok: false, text: e.message }); }
  }

  return (
    <>
      <header>
        <h1 style={{ fontSize: "1.75rem", margin: 0 }}>{t("الحجوزات", "Bookings")}</h1>
        <div className="row">
          <select value={status} onChange={(e) => setStatus(e.target.value)} style={{ width: "auto" }}>
            {STATUSES.map((s) => <option key={s} value={s}>{s ? statusLabel(s, t) : t("كل الحالات", "All statuses")}</option>)}
          </select>
          <button className="btn" onClick={() => setAdding(true)}>{t("حجز هاتفي", "Phone booking")}</button>
        </div>
      </header>
      {msg && <div className={`alert ${msg.ok ? "ok" : ""}`} style={{ marginBottom: "1rem" }}>{msg.text}</div>}
      <div className="table-wrap">
        <table className="data">
          <thead><tr>
            <th>#</th><th>{t("الشقة", "Apartment")}</th><th>{t("الضيف", "Guest")}</th><th>{t("الفترة", "Dates")}</th>
            <th>{t("المجموع", "Total")}</th><th>{t("المدفوع", "Paid")}</th><th>{t("الحالة", "Status")}</th><th />
          </tr></thead>
          <tbody>
            {data?.results.map((b) => (
              <tr key={b.id}>
                <td className="num">{b.id}</td><td>{b.apartment_name}</td><td>{b.guest_name}</td>
                <td className="num" style={{ whiteSpace: "nowrap" }}>{formatDate(b.check_in, lang)} – {formatDate(b.check_out, lang)}</td>
                <td className="num">{money(b.total_price)}</td><td className="num">{money(b.paid_amount)}</td>
                <td><span className={`badge ${b.status}`}>{statusLabel(b.status, t)}</span></td>
                <td><div className="row" style={{ flexWrap: "nowrap" }}>
                  {b.status === "pending" && <button className="btn sm" onClick={() => act(`/bookings/${b.id}/pay/`, { method: "cash" }, t("سُجلت دفعة نقدية.", "Cash payment recorded."))}>{t("دفع نقدي", "Cash paid")}</button>}
                  {b.status === "confirmed" && <button className="btn sm" onClick={() => act(`/bookings/${b.id}/check-in/`)}>{t("تسجيل وصول", "Check in")}</button>}
                  {b.status === "checked_in" && <button className="btn sm" onClick={() => act(`/bookings/${b.id}/check-out/`, {}, t("سُجلت المغادرة والشقة بانتظار التنظيف.", "Checked out. Apartment is now waiting for cleaning."))}>{t("تسجيل مغادرة", "Check out")}</button>}
                  {(b.status === "pending" || b.status === "confirmed") && <button className="btn danger sm" onClick={() => confirm(t("إلغاء هذا الحجز؟", "Cancel this booking?")) && act(`/bookings/${b.id}/cancel/`, {}, t("أُلغي الحجز.", "Booking cancelled."))}>{t("إلغاء", "Cancel")}</button>}
                </div></td>
              </tr>
            ))}
          </tbody>
        </table>
        {data?.count === 0 && <div className="empty">{t("لا حجوزات بهذه الحالة.", "No bookings with this status.")}</div>}
      </div>
      {adding && <PhoneBooking onClose={() => setAdding(false)} onDone={() => { setAdding(false); reload(); setMsg({ ok: true, text: t("أُنشئ الحجز بانتظار الدفع.", "Booking created, awaiting payment.") }); }} />}
    </>
  );
}

function PhoneBooking({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const { t } = useI18n();
  const { data: apts } = useFetch<Page<Apartment>>("/apartments/?page_size=100");
  const [f, setF] = useState({ apartment: "", first_name: "", phone: "", check_in: "", check_out: "", guests_count: 2 });
  const [err, setErr] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault(); setErr("");
    try {
      const { id: guest } = await api<{ id: number }>("/guests/quick/", { body: { first_name: f.first_name, phone: f.phone } });
      await api("/bookings/", { body: { apartment: Number(f.apartment), guest, check_in: f.check_in, check_out: f.check_out, guests_count: f.guests_count } });
      onDone();
    } catch (e: any) { setErr(e.message); }
  }
  return (
    <dialog open>
      <h3>{t("حجز لضيف اتصل هاتفياً", "Booking for a phone caller")}</h3>
      <form className="form" onSubmit={submit}>
        {err && <div className="alert">{err}</div>}
        <label className="field">{t("الشقة", "Apartment")}
          <select required value={f.apartment} onChange={(e) => setF({ ...f, apartment: e.target.value })}>
            <option value="" />{apts?.results.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
          </select>
        </label>
        <div className="grid2">
          <label className="field">{t("اسم الضيف", "Guest name")}<input required value={f.first_name} onChange={(e) => setF({ ...f, first_name: e.target.value })} /></label>
          <label className="field">{t("الهاتف", "Phone")}<input required value={f.phone} onChange={(e) => setF({ ...f, phone: e.target.value })} /></label>
          <label className="field">{t("الوصول", "Check-in")}<input type="date" required value={f.check_in} onChange={(e) => setF({ ...f, check_in: e.target.value })} /></label>
          <label className="field">{t("المغادرة", "Check-out")}<input type="date" required value={f.check_out} onChange={(e) => setF({ ...f, check_out: e.target.value })} /></label>
        </div>
        <div className="row"><button className="btn">{t("أنشئ الحجز", "Create booking")}</button><button type="button" className="btn ghost" onClick={onClose}>{t("إغلاق", "Close")}</button></div>
      </form>
    </dialog>
  );
}

