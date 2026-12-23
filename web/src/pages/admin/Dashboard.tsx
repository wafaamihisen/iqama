import { Link } from "react-router-dom";
import { money } from "../../api";
import { useFetch } from "../../hooks";
import { statusLabel, useI18n } from "../../i18n";

interface Dash {
  apartments: { id: number; name: string; city: string; status: string; occupied: boolean }[];
  arrivals_today: number; departures_today: number; open_tasks: number;
  series: { month: string; income: number; company_profit: number; occupancy: number }[];
}

export default function Dashboard() {
  const { t } = useI18n();
  const { data } = useFetch<Dash>("/reports/dashboard/");
  if (!data) return null;
  const occupied = data.apartments.filter((a) => a.occupied).length;
  const max = Math.max(1, ...data.series.map((s) => s.income));
  const last = data.series[data.series.length - 1];

  return (
    <>
      <header><h1 style={{ fontSize: "1.75rem", margin: 0 }}>{t("اليوم", "Today")}</h1></header>
      <div className="kpis">
        <div className="kpi"><span className="muted">{t("شقق مشغولة الآن", "Occupied now")}</span><b className="num">{occupied} / {data.apartments.length}</b></div>
        <div className="kpi"><span className="muted">{t("وصول اليوم", "Arrivals today")}</span><b className="num">{data.arrivals_today}</b></div>
        <div className="kpi"><span className="muted">{t("مغادرة اليوم", "Departures today")}</span><b className="num">{data.departures_today}</b></div>
        <div className="kpi"><span className="muted">{t("مهام مفتوحة", "Open tasks")}</span><b className="num">{data.open_tasks}</b></div>
      </div>

      <h2>{t("حالة الشقق", "Apartment status")}</h2>
      <div className="board" style={{ marginBottom: "2rem" }}>
        {data.apartments.map((a) => (
          <Link key={a.id} to={`/admin/apartments/${a.id}`} className={`unit ${a.occupied ? "occupied" : a.status}`} style={{ textDecoration: "none", color: "inherit" }}>
            <b>{a.name}</b>
            <div className="small muted">{a.city}</div>
            <div className="small">{a.occupied ? t("فيها ضيف", "Guest staying") : statusLabel(a.status, t)}</div>
          </Link>
        ))}
      </div>

      <div className="panel">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <h2 style={{ margin: 0 }}>{t("الدخل الشهري", "Monthly income")}</h2>
          <span className="muted small">{t("ربح الشركة هذا الشهر", "Company profit this month")}: <b className="num">{money(last?.company_profit)}</b></span>
        </div>
        <div className="bars">
          {data.series.map((s) => (
            <div key={s.month}>
              <span className="num">{money(s.income)}</span>
              <span className="bar" style={{ height: `${(s.income / max) * 120}px` }} title={`${t("إشغال", "Occupancy")} ${Math.round(s.occupancy * 100)}%`} />
              <span className="num">{s.month.slice(5)}/{s.month.slice(2, 4)}</span>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
