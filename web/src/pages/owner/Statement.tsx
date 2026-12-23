import { useState } from "react";
import { api, money } from "../../api";
import { useFetch } from "../../hooks";
import { useI18n } from "../../i18n";

interface Row { apartment_id: number; apartment: string; income: number; company_share: number; owner_expenses: number; owner_net: number; booked_nights: number; occupancy: number }
interface Statement { owner: string; year: number; month: number; apartments: Row[]; totals: Record<string, number> }

export default function OwnerStatement() {
  const { t } = useI18n();
  const now = new Date();
  const [period, setPeriod] = useState(`${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`);
  const [y, m] = period.split("-").map(Number);
  const { data } = useFetch<Statement>(`/owners/me/statement/?year=${y}&month=${m}`);

  async function pdf() {
    const res = await api<Response>(`/owners/me/statement/?year=${y}&month=${m}&format_type=pdf`, { raw: true });
    const url = URL.createObjectURL(await res.blob());
    const a = document.createElement("a"); a.href = url; a.download = `statement-${period}.pdf`; a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <>
      <header>
        <h1 style={{ fontSize: "1.75rem", margin: 0 }}>{t("كشف الحساب الشهري", "Monthly statement")}</h1>
        <div className="row">
          <input type="month" value={period} onChange={(e) => setPeriod(e.target.value)} style={{ width: "auto" }} />
          <button className="btn" onClick={pdf}>{t("نزّل PDF", "Download PDF")}</button>
        </div>
      </header>
      {data && <>
        <div className="kpis">
          <div className="kpi"><span className="muted">{t("الدخل", "Income")}</span><b className="num">{money(data.totals.income)}</b></div>
          <div className="kpi"><span className="muted">{t("نسبة الشركة", "Company share")}</span><b className="num">{money(data.totals.company_share)}</b></div>
          <div className="kpi"><span className="muted">{t("مصاريف عليك", "Your expenses")}</span><b className="num">{money(data.totals.owner_expenses)}</b></div>
          <div className="kpi" style={{ borderColor: "var(--brass)" }}><span className="muted">{t("صافي حصتك", "Your net")}</span><b className="num" style={{ color: "var(--brass)" }}>{money(data.totals.owner_net)}</b></div>
        </div>
        <div className="table-wrap">
          <table className="data">
            <thead><tr><th>{t("الشقة", "Apartment")}</th><th>{t("ليالٍ محجوزة", "Nights booked")}</th><th>{t("الإشغال", "Occupancy")}</th><th>{t("الدخل", "Income")}</th><th>{t("نسبة الشركة", "Company share")}</th><th>{t("المصاريف", "Expenses")}</th><th>{t("الصافي", "Net")}</th></tr></thead>
            <tbody>{data.apartments.map((r) => (
              <tr key={r.apartment_id}><td>{r.apartment}</td><td className="num">{r.booked_nights}</td><td className="num">{Math.round(r.occupancy * 100)}%</td>
                <td className="num">{money(r.income)}</td><td className="num">{money(r.company_share)}</td><td className="num">{money(r.owner_expenses)}</td><td className="num"><b>{money(r.owner_net)}</b></td></tr>
            ))}</tbody>
          </table>
        </div>
        <p className="muted small" style={{ marginTop: "1rem" }}>{t("الصافي = الدخل − نسبة الشركة − المصاريف التي يتحملها المالك. يُحتسب دخل الحجز في شهر المغادرة.",
          "Net = income − company share − expenses paid by the owner. A booking counts in the month the guest checks out.")}</p>
      </>}
    </>
  );
}
