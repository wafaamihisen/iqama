import { useEffect, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, Apartment, money, Quote } from "../api";
import { useAuth } from "../auth";
import AvailabilityStrip from "../components/AvailabilityStrip";
import { ArchPlaceholder } from "../components/Logo";
import { addDays, isFullDate, today, useFetch } from "../hooks";
import { formatDate, useI18n } from "../i18n";

export default function ApartmentPage() {
  const { id } = useParams();
  const [params] = useSearchParams();
  const { t, lang } = useI18n();
  const { user } = useAuth();
  const nav = useNavigate();
  const { data: a, error } = useFetch<Apartment>(`/apartments/${id}/`);
  const { data: busy } = useFetch<{ check_in: string; check_out: string }[]>(`/apartments/${id}/calendar/`);
  const { data: reviews } = useFetch<{ results: { id: number; rating: number; comment: string; guest_name: string }[] }>(`/reviews/?apartment=${id}`);
  const [range, setRange] = useState({ in: params.get("check_in") || "", out: params.get("check_out") || "" });
  const [guests, setGuests] = useState(Number(params.get("guests") || 2));
  const [quote, setQuote] = useState<Quote | null>(null);
  const [msg, setMsg] = useState("");
  const [busyBtn, setBusyBtn] = useState(false);
  const [photoIndex, setPhotoIndex] = useState(0);

  useEffect(() => {
    // كل تغيير في التاريخ يمسح السعر والرسالة القديمين
    setQuote(null);
    setMsg("");
    if (!isFullDate(range.in) || !isFullDate(range.out)) return;
    // لا نسأل الخادم قبل أن يكتمل التاريخ: أثناء كتابة السنة يمر الحقل بقيم مثل 0202
    if (range.in < today()) return setMsg(t("تاريخ الوصول يجب أن يكون اليوم أو بعده.", "Check-in must be today or later."));
    if (range.out <= range.in) return setMsg(t("تاريخ المغادرة يجب أن يكون بعد تاريخ الوصول.", "Check-out must be after check-in."));
    if ((busy || []).some((b) => range.in < b.check_out && range.out > b.check_in))
      return setMsg(t("بعض الليالي في هذه الفترة محجوزة. اختر تواريخ أخرى من شريط الليالي.", "Some nights in this range are booked. Pick other dates from the strip."));
    const timer = setTimeout(() => {
      api<Quote>(`/apartments/${id}/quote/?check_in=${range.in}&check_out=${range.out}`).then(setQuote).catch((e) => setMsg(e.message));
    }, 300);
    return () => clearTimeout(timer);
  }, [id, range.in, range.out, busy]);

  async function book() {
    if (!user) return nav(`/login?next=${encodeURIComponent(location.pathname + `?check_in=${range.in}&check_out=${range.out}`)}`);
    setBusyBtn(true); setMsg("");
    try {
      await api("/bookings/", { body: { apartment: Number(id), check_in: range.in, check_out: range.out, guests_count: guests } });
      nav("/my-bookings?new=1");
    } catch (e: any) { setMsg(e.message); } finally { setBusyBtn(false); }
  }

  if (error) return <div className="wrap"><div className="alert" style={{ marginTop: "2rem" }}>{error}</div></div>;
  if (!a) return null;
  const photos = [...a.images].sort((x, y) => Number(y.is_main) - Number(x.is_main));
  const img = photos[Math.min(photoIndex, photos.length - 1)];
  const ruleName = { season: t("موسم", "Season"), weekend: t("نهاية الأسبوع", "Weekend"), base: t("عادي", "Standard") };

  return (
    <div className="wrap apt">
      <article>
        <div className="gallery">{img ? <img src={img.image} alt={a.name} /> : <ArchPlaceholder seed={a.id} />}</div>
        {photos.length > 1 && (
          <div className="thumbs" role="group" aria-label={t("صور الشقة", "Apartment photos")}>
            {photos.map((p, i) => (
              <button key={p.id} type="button" className={i === photoIndex ? "on" : ""} onClick={() => setPhotoIndex(i)}
                aria-label={t(`الصورة ${i + 1}`, `Photo ${i + 1}`)}>
                <img src={p.image} alt="" loading="lazy" />
              </button>
            ))}
          </div>
        )}
        <p className="muted">{a.city}، {a.address}</p>
        <h1 style={{ fontSize: "2.25rem" }}>{a.name}</h1>
        <p className="muted">{t(`${a.bedrooms} غرف نوم، تتسع لـ ${a.capacity} أشخاص`, `${a.bedrooms} bedrooms, sleeps ${a.capacity}`)}
          {a.rating && <> · ★ {a.rating.toFixed(1)} ({a.reviews_count})</>}</p>
        <p>{a.description}</p>
        <ul className="chips">{a.amenities_detail.map((m) => <li key={m.id}>{lang === "ar" ? m.name_ar : m.name_en}</li>)}</ul>

        <h2 style={{ marginTop: "2rem" }}>{t("اختر ليالي إقامتك", "Pick your nights")}</h2>
        <p className="muted small">{t("اضغط ليلة الوصول ثم آخر ليلة تبيتها.", "Tap your first night, then your last night.")}</p>
        <AvailabilityStrip busy={busy || []} checkIn={range.in} checkOut={range.out} onChange={(i, o) => setRange({ in: i, out: o })} />

        {!!reviews?.results.length && <>
          <h2 style={{ marginTop: "2rem" }}>{t("آراء الضيوف", "Guest reviews")}</h2>
          {reviews.results.slice(0, 5).map((r) => (
            <div key={r.id} style={{ borderTop: "1px solid var(--line)", padding: ".75rem 0" }}>
              <b>{r.guest_name}</b> <span className="num" style={{ color: "var(--brass)" }}>{"★".repeat(r.rating)}</span>
              <p className="muted" style={{ margin: 0 }}>{r.comment}</p>
            </div>
          ))}
        </>}
      </article>

      <aside className="panel booking-box">
        <div className="price"><strong className="num" style={{ fontSize: "1.6rem" }}>{money(a.base_price)}</strong> {t("/ ليلة", "/ night")}</div>
        {a.weekend_price && <p className="muted small">{t("نهاية الأسبوع", "Weekends")}: {money(a.weekend_price)}</p>}
        <div className="grid2" style={{ marginTop: ".75rem" }}>
          <label className="field">{t("الوصول", "Check-in")}<input type="date" min={today()} value={range.in} onChange={(e) => setRange({ in: e.target.value, out: range.out > e.target.value ? range.out : "" })} /></label>
          <label className="field">{t("المغادرة", "Check-out")}<input type="date" value={range.out} min={range.in ? addDays(range.in, 1) : today()} onChange={(e) => setRange({ ...range, out: e.target.value })} /></label>
        </div>
        <label className="field" style={{ marginTop: ".75rem" }}>{t("عدد الأشخاص", "Guests")}
          <input type="number" min={1} max={a.capacity} value={guests} onChange={(e) => setGuests(Number(e.target.value))} />
        </label>

        {quote && (
          <table className="breakdown">
            <tbody>
              {quote.nights.map((n) => (
                <tr key={n.date}><td>{formatDate(n.date, lang)} <span className="muted small">{ruleName[n.rule]}</span></td><td className="num">{money(n.price)}</td></tr>
              ))}
              <tr className="total"><td>{t("المجموع", "Total")}</td><td className="num">{money(quote.total)}</td></tr>
              <tr><td>{t("العربون المطلوب الآن (30%)", "Deposit due now (30%)")}</td><td className="num" style={{ color: "var(--brass)", fontWeight: 600 }}>{money(quote.deposit)}</td></tr>
            </tbody>
          </table>
        )}
        {msg && <div className="alert" style={{ margin: ".75rem 0" }}>{msg}</div>}
        <button className="btn" style={{ width: "100%", marginTop: ".75rem" }} disabled={!quote || busyBtn} onClick={book}>
          {quote ? t("احجز وادفع العربون", "Book and pay deposit") : t("اختر التواريخ أولاً", "Choose dates first")}
        </button>
        <p className="muted small" style={{ marginTop: ".75rem" }}>
          {t("نحجز لك الشقة 15 دقيقة لتدفع العربون. الإلغاء قبل 7 أيام يسترد العربون كاملاً.",
             "We hold the apartment for 15 minutes while you pay. Cancel 7+ days ahead for a full refund.")}
        </p>
      </aside>
    </div>
  );
}
