import { Link } from "react-router-dom";
import { Apartment, money } from "../api";
import { useI18n } from "../i18n";
import { ArchPlaceholder } from "./Logo";

export default function ApartmentCard({ a, query = "" }: { a: Apartment; query?: string }) {
  const { t } = useI18n();
  const img = a.images.find((i) => i.is_main) || a.images[0];
  return (
    <Link to={`/apartments/${a.id}${query}`} className="card">
      <div className="photo">{img ? <img src={img.image} alt={a.name} loading="lazy" /> : <ArchPlaceholder seed={a.id} />}</div>
      <div className="meta"><span>{a.city}</span>{a.rating && <span className="num">★ {a.rating.toFixed(1)}</span>}</div>
      <h3>{a.name}</h3>
      <div className="meta">
        <span>{t(`${a.bedrooms} غرف، حتى ${a.capacity} أشخاص`, `${a.bedrooms} bedrooms, up to ${a.capacity} guests`)}</span>
        <span className="price"><strong className="num">{money(a.base_price)}</strong> {t("/ ليلة", "/ night")}</span>
      </div>
    </Link>
  );
}
