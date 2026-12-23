import { Link } from "react-router-dom";
import { Apartment, money, Page } from "../../api";
import { useFetch } from "../../hooks";
import { statusLabel, useI18n } from "../../i18n";

export default function AdminApartments() {
  const { t } = useI18n();
  const { data } = useFetch<Page<Apartment>>("/apartments/?page_size=200");
  return (
    <>
      <header>
        <h1 style={{ fontSize: "1.75rem", margin: 0 }}>{t("الشقق", "Apartments")}</h1>
        <Link to="/admin/apartments/new" className="btn">{t("أضف شقة", "Add apartment")}</Link>
      </header>
      <div className="table-wrap">
        <table className="data">
          <thead><tr>
            <th>{t("الاسم", "Name")}</th><th>{t("المدينة", "City")}</th><th>{t("السعة", "Sleeps")}</th>
            <th>{t("السعر", "Price")}</th><th>{t("نهاية الأسبوع", "Weekend")}</th><th>{t("نسبة الشركة", "Company share")}</th>
            <th>{t("الحالة", "Status")}</th><th>{t("التقييم", "Rating")}</th>
          </tr></thead>
          <tbody>
            {data?.results.map((a) => (
              <tr key={a.id}>
                <td><Link to={`/admin/apartments/${a.id}`}>{a.name}</Link>{!a.is_active && <span className="badge cancelled" style={{ marginInlineStart: ".4rem" }}>{t("موقوفة", "Paused")}</span>}</td>
                <td>{a.city}</td><td className="num">{a.capacity}</td>
                <td className="num">{money(a.base_price)}</td><td className="num">{money(a.weekend_price)}</td>
                <td className="num">{Math.round(Number(a.company_share) * 100)}%</td>
                <td><span className={`badge ${a.status}`}>{statusLabel(a.status, t)}</span></td>
                <td className="num">{a.rating ? `★ ${a.rating.toFixed(1)}` : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
