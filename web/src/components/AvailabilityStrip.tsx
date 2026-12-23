import { addDays, today } from "../hooks";
import { useI18n } from "../i18n";

interface Props {
  busy: { check_in: string; check_out: string }[];
  checkIn: string; checkOut: string;
  onChange: (checkIn: string, checkOut: string) => void;
  days?: number;
}

// كل مربع = ليلة. الليلة محجوزة إذا كانت ضمن [check_in, check_out) لأي حجز نشط (BR-02).
export default function AvailabilityStrip({ busy, checkIn, checkOut, onChange, days = 60 }: Props) {
  const { t, lang } = useI18n();
  const start = today();
  const isBusy = (d: string) => busy.some((b) => d >= b.check_in && d < b.check_out);
  const nights = Array.from({ length: days }, (_, i) => addDays(start, i));

  function pick(d: string) {
    if (isBusy(d)) return;
    if (!checkIn || checkOut || d <= checkIn) return onChange(d, "");
    // لا نسمح بنطاق يقطع ليلة محجوزة
    for (let x = checkIn; x < d; x = addDays(x, 1)) if (isBusy(x)) return onChange(d, "");
    onChange(checkIn, addDays(d, 1));
  }

  return (
    <div>
      <div className="strip" role="group" aria-label={t("اختر الليالي", "Choose nights")}>
        {nights.map((d) => {
          const date = new Date(d + "T00:00:00");
          const wd = date.getDay();
          const inRange = !!(checkIn && checkOut && d >= checkIn && d < checkOut);
          const edge = d === checkIn || (!!checkOut && d === addDays(checkOut, -1));
          const cls = ["night", (wd === 5 || wd === 6) && "weekend", isBusy(d) && "busy", inRange && "picked", edge && "edge"]
            .filter(Boolean).join(" ");
          return (
            <button key={d} type="button" className={cls} disabled={isBusy(d)} onClick={() => pick(d)}
              aria-pressed={inRange} title={d}>
              {date.toLocaleDateString(lang === "ar" ? "ar-SY" : "en-GB", { weekday: "narrow" })}
              <b className="num">{date.getDate()}</b>
            </button>
          );
        })}
      </div>
      <div className="legend">
        <span><i style={{ background: "var(--paper)" }} />{t("متاحة", "Available")}</span>
        <span><i style={{ background: "repeating-linear-gradient(135deg,#F4F6F3 0 3px,#DCE2DE 3px 4px)" }} />{t("محجوزة", "Booked")}</span>
        <span><i style={{ background: "var(--brass)" }} />{t("اختيارك", "Your stay")}</span>
      </div>
    </div>
  );
}
