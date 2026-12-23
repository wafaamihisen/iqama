import { FormEvent, useState } from "react";
import { api, Apartment, money, Page } from "../../api";
import { today, useFetch } from "../../hooks";
import { useI18n } from "../../i18n";

interface Expense { id: number; apartment_name: string; description: string; amount: string; paid_by: "owner" | "company"; date: string }

export default function Expenses() {
  const { t } = useI18n();
  const { data, reload } = useFetch<Page<Expense>>("/expenses/?page_size=100");
  const { data: apts } = useFetch<Page<Apartment>>("/apartments/?page_size=200");
  const [f, setF] = useState({ apartment: "", description: "", amount: "", paid_by: "owner", date: today() });
  const [err, setErr] = useState("");

  async function add(e: FormEvent) {
    e.preventDefault();
    try { await api("/expenses/", { body: { ...f, apartment: Number(f.apartment) } }); setF({ ...f, description: "", amount: "" }); reload(); }
    catch (e: any) { setErr(e.message); }
  }
  return (
    <>
      <header><h1 style={{ fontSize: "1.75rem", margin: 0 }}>{t("المصاريف", "Expenses")}</h1></header>
      {err && <div className="alert" style={{ marginBottom: "1rem" }}>{err}</div>}
      <form className="panel form" onSubmit={add} style={{ marginBottom: "1.5rem" }}>
        <div className="grid2">
          <label className="field">{t("الشقة", "Apartment")}<select required value={f.apartment} onChange={(e) => setF({ ...f, apartment: e.target.value })}>
            <option value="" />{apts?.results.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
          <label className="field">{t("البيان", "Description")}<input required value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} /></label>
          <label className="field">{t("المبلغ ($)", "Amount ($)")}<input required type="number" step="0.01" value={f.amount} onChange={(e) => setF({ ...f, amount: e.target.value })} /></label>
          <label className="field">{t("يتحمله", "Paid by")}<select value={f.paid_by} onChange={(e) => setF({ ...f, paid_by: e.target.value })}>
            <option value="owner">{t("المالك", "Owner")}</option><option value="company">{t("الشركة", "Company")}</option></select></label>
          <label className="field">{t("التاريخ", "Date")}<input type="date" value={f.date} onChange={(e) => setF({ ...f, date: e.target.value })} /></label>
        </div>
        <button className="btn">{t("سجّل المصروف", "Record expense")}</button>
      </form>
      <div className="table-wrap">
        <table className="data">
          <thead><tr><th>{t("التاريخ", "Date")}</th><th>{t("الشقة", "Apartment")}</th><th>{t("البيان", "Description")}</th><th>{t("يتحمله", "Paid by")}</th><th>{t("المبلغ", "Amount")}</th></tr></thead>
          <tbody>{data?.results.map((x) => (
            <tr key={x.id}><td className="num">{x.date}</td><td>{x.apartment_name}</td><td>{x.description}</td>
              <td>{x.paid_by === "owner" ? t("المالك", "Owner") : t("الشركة", "Company")}</td><td className="num">{money(x.amount)}</td></tr>
          ))}</tbody>
        </table>
      </div>
    </>
  );
}
