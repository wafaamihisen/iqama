import { FormEvent, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, Amenity, Apartment, money, Page, User } from "../../api";
import { useFetch } from "../../hooks";
import { useI18n } from "../../i18n";

interface Season { id: number; name: string; start_date: string; end_date: string; price_per_night: string }
interface Photo { id: number; image: string; is_main: boolean }
const EMPTY = { name: "", city: "دمشق", address: "", description: "", capacity: 2, bedrooms: 1, base_price: "", weekend_price: "",
  company_share: "0.20", owner: "", amenities: [] as number[], is_active: true, access_instructions: "" };

export default function ApartmentForm() {
  const { id } = useParams();
  const isNew = id === "new";
  const { t, lang } = useI18n();
  const nav = useNavigate();
  const [f, setF] = useState<any>(EMPTY);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const { data: owners } = useFetch<Page<User>>("/staff/?role=owner&page_size=200");
  const { data: amenities } = useFetch<Amenity[] | Page<Amenity>>("/amenities/?page_size=200");
  const { data: seasons, reload: reloadSeasons } = useFetch<Page<Season>>(isNew ? null : `/seasons/?apartment=${id}`);
  const { data: suggestion } = useFetch<{ occupancy_30d: number; suggested_price: number; current_price: string; reason: string }>(isNew ? null : `/apartments/${id}/price_suggestion/`);
  const [season, setSeason] = useState({ name: "", start_date: "", end_date: "", price_per_night: "" });
  const amenityList = Array.isArray(amenities) ? amenities : amenities?.results || [];
  const { data: cityRows } = useFetch<{ name: string }[]>("/apartments/cities/?all=1");

  useEffect(() => {
    if (!isNew) api<Apartment>(`/apartments/${id}/`).then((a) => setF({
      ...a, weekend_price: a.weekend_price || "", amenities: a.amenities_detail.map((m) => m.id),
      access_instructions: (a as any).access_instructions || "",
    }));
  }, [id, isNew]);

  const set = (k: string) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });

  async function save(e: FormEvent) {
    e.preventDefault();
    const body = { ...f, weekend_price: f.weekend_price || null, owner: Number(f.owner) };
    delete body.images; delete body.amenities_detail;
    try {
      const a = await api<Apartment>(isNew ? "/apartments/" : `/apartments/${id}/`, { method: isNew ? "POST" : "PATCH", body });
      setMsg({ ok: true, text: t("حُفظت الشقة.", "Apartment saved.") });
      if (isNew) nav(`/admin/apartments/${a.id}`, { replace: true });
    } catch (e: any) { setMsg({ ok: false, text: e.message }); }
  }

  // الصور: رفع عدة صور معاً، واختيار الرئيسية، والحذف
  const [photos, setPhotos] = useState<Photo[]>([]);
  const [uploading, setUploading] = useState(false);
  const loadPhotos = () => { if (!isNew) api<Apartment>(`/apartments/${id}/`).then((a) => setPhotos(a.images)).catch(() => null); };
  useEffect(loadPhotos, [id, isNew]);

  async function upload(files: File[]) {
    const fd = new FormData();
    files.forEach((f) => fd.append("image", f));
    setUploading(true);
    try {
      setPhotos(await api<Photo[]>(`/apartments/${id}/images/`, { body: fd }));
      setMsg({ ok: true, text: t(`رُفعت ${files.length} صورة.`, `${files.length} photo(s) uploaded.`) });
    } catch (e: any) { setMsg({ ok: false, text: e.message }); }
    finally { setUploading(false); }
  }
  async function makeMain(photo: Photo) {
    try { await api(`/apartment-images/${photo.id}/make_main/`, { method: "POST" }); loadPhotos(); }
    catch (e: any) { setMsg({ ok: false, text: e.message }); }
  }
  async function removePhoto(photo: Photo) {
    if (!confirm(t("حذف هذه الصورة نهائياً؟", "Delete this photo permanently?"))) return;
    try { await api(`/apartment-images/${photo.id}/`, { method: "DELETE" }); loadPhotos(); }
    catch (e: any) { setMsg({ ok: false, text: e.message }); }
  }

  async function addSeason(e: FormEvent) {
    e.preventDefault();
    try { await api("/seasons/", { body: { ...season, apartment: Number(id) } }); setSeason({ name: "", start_date: "", end_date: "", price_per_night: "" }); reloadSeasons(); }
    catch (e: any) { setMsg({ ok: false, text: e.message }); }
  }

  const reason = suggestion && ({ high_demand: t("طلب مرتفع", "High demand"), good_demand: t("طلب جيد", "Good demand"),
    low_demand: t("طلب منخفض", "Low demand"), stable: t("طلب مستقر", "Stable demand") } as Record<string, string>)[suggestion.reason];

  return (
    <>
      <header><h1 style={{ fontSize: "1.75rem", margin: 0 }}>{isNew ? t("شقة جديدة", "New apartment") : f.name}</h1></header>
      {msg && <div className={`alert ${msg.ok ? "ok" : ""}`} style={{ marginBottom: "1rem" }}>{msg.text}</div>}
      <div style={{ display: "grid", gap: "1.5rem", gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))", alignItems: "start" }}>
        <form className="panel form" onSubmit={save}>
          <div className="grid2">
            <label className="field">{t("الاسم", "Name")}<input required value={f.name} onChange={set("name")} /></label>
            <label className="field">{t("المدينة", "City")}
              <input required list="city-options" value={f.city} onChange={set("city")} placeholder={t("اختر مدينة أو اكتب مدينة جديدة", "Pick a city or type a new one")} />
              <datalist id="city-options">{(cityRows || []).map((c) => <option key={c.name} value={c.name} />)}</datalist>
            </label>
          </div>
          <label className="field">{t("العنوان", "Address")}<input required value={f.address} onChange={set("address")} /></label>
          <label className="field">{t("الوصف", "Description")}<textarea value={f.description} onChange={set("description")} /></label>
          <div className="grid2">
            <label className="field">{t("السعة", "Sleeps")}<input type="number" min={1} value={f.capacity} onChange={set("capacity")} /></label>
            <label className="field">{t("غرف النوم", "Bedrooms")}<input type="number" min={0} value={f.bedrooms} onChange={set("bedrooms")} /></label>
            <label className="field">{t("سعر الليلة ($)", "Nightly price ($)")}<input required type="number" step="0.01" value={f.base_price} onChange={set("base_price")} /></label>
            <label className="field">{t("سعر نهاية الأسبوع ($)", "Weekend price ($)")}<input type="number" step="0.01" value={f.weekend_price} onChange={set("weekend_price")} /></label>
            <label className="field">{t("المالك", "Owner")}
              <select required value={f.owner} onChange={set("owner")}>
                <option value="" />{owners?.results.map((o) => <option key={o.id} value={o.id}>{o.first_name || o.username}</option>)}
              </select>
            </label>
            <label className="field">{t("نسبة الشركة (0.20 = 20%)", "Company share (0.20 = 20%)")}<input type="number" step="0.01" min={0} max={1} value={f.company_share} onChange={set("company_share")} /></label>
          </div>
          <fieldset style={{ border: "1px solid var(--line)", borderRadius: 8 }}>
            <legend className="small muted">{t("المرافق", "Amenities")}</legend>
            <div className="row">{amenityList.map((m) => (
              <label key={m.id} className="row small" style={{ gap: ".3rem" }}>
                <input type="checkbox" style={{ width: "auto" }} checked={f.amenities.includes(m.id)}
                  onChange={(e) => setF({ ...f, amenities: e.target.checked ? [...f.amenities, m.id] : f.amenities.filter((x: number) => x !== m.id) })} />
                {lang === "ar" ? m.name_ar : m.name_en}
              </label>
            ))}</div>
          </fieldset>
          <label className="field">{t("تعليمات الدخول (تُرسل للضيف قبل الوصول)", "Entry instructions (sent before arrival)")}<textarea value={f.access_instructions} onChange={set("access_instructions")} /></label>
          <label className="row small"><input type="checkbox" style={{ width: "auto" }} checked={f.is_active} onChange={(e) => setF({ ...f, is_active: e.target.checked })} />{t("متاحة للحجز", "Open for booking")}</label>
          <button className="btn">{t("احفظ الشقة", "Save apartment")}</button>
        </form>

        {!isNew && (
          <div style={{ display: "grid", gap: "1.5rem" }}>
            {suggestion && (
              <div className="panel">
                <h3>{t("السعر المقترح", "Suggested price")}</h3>
                <p className="muted small">{t("بناءً على الإشغال في آخر 30 يوماً", "Based on occupancy over the last 30 days")}: <b className="num">{Math.round(suggestion.occupancy_30d * 100)}%</b> ({reason})</p>
                <div className="row">
                  <b className="num" style={{ fontSize: "1.5rem", color: "var(--brass)" }}>{money(suggestion.suggested_price)}</b>
                  <span className="muted">{t("بدلاً من", "instead of")} {money(suggestion.current_price)}</span>
                  <button className="btn ghost sm" onClick={() => setF({ ...f, base_price: String(suggestion.suggested_price) })}>{t("استخدم هذا السعر", "Use this price")}</button>
                </div>
              </div>
            )}
            <div className="panel">
              <h3>{t("صور الشقة", "Apartment photos")}</h3>
              <p className="muted small">{t("الصورة الرئيسية تظهر في البحث وأول صفحة الشقة. يمكنك اختيار عدة صور معاً.",
                "The main photo shows in search and at the top of the apartment page. You can pick several photos at once.")}</p>
              <div className="photo-grid">
                {photos.map((p) => (
                  <figure key={p.id} className={p.is_main ? "main" : ""}>
                    <img src={p.image} alt="" />
                    <figcaption className="row">
                      {p.is_main ? <span className="badge confirmed">{t("الرئيسية", "Main")}</span>
                        : <button type="button" className="btn ghost sm" onClick={() => makeMain(p)}>{t("اجعلها الرئيسية", "Make main")}</button>}
                      <button type="button" className="btn danger sm" onClick={() => removePhoto(p)}>{t("حذف", "Delete")}</button>
                    </figcaption>
                  </figure>
                ))}
              </div>
              {!photos.length && <p className="muted small">{t("لا صور بعد، فتظهر صورة الأقواس الافتراضية.", "No photos yet, so the default arches image shows.")}</p>}
              <label className="btn" style={{ marginTop: ".75rem", cursor: uploading ? "wait" : "pointer" }}>
                {uploading ? t("جارٍ الرفع...", "Uploading...") : t("أضف صوراً", "Add photos")}
                <input type="file" accept="image/*" multiple hidden disabled={uploading}
                  onChange={(e) => { const files = Array.from(e.target.files || []); e.target.value = ""; if (files.length) upload(files); }} />
              </label>
            </div>
            <div className="panel">
              <h3>{t("الأسعار الموسمية", "Seasonal prices")}</h3>
              {seasons?.results.map((s) => (
                <div key={s.id} className="row" style={{ justifyContent: "space-between", borderBottom: "1px solid var(--line)", padding: ".4rem 0" }}>
                  <span>{s.name} <span className="muted small num">{s.start_date} – {s.end_date}</span></span>
                  <span className="row"><b className="num">{money(s.price_per_night)}</b>
                    <button className="btn danger sm" onClick={() => api(`/seasons/${s.id}/`, { method: "DELETE" }).then(reloadSeasons)}>{t("حذف", "Delete")}</button></span>
                </div>
              ))}
              <form className="form" style={{ marginTop: "1rem" }} onSubmit={addSeason}>
                <div className="grid2">
                  <label className="field">{t("اسم الموسم", "Season name")}<input required value={season.name} onChange={(e) => setSeason({ ...season, name: e.target.value })} /></label>
                  <label className="field">{t("السعر ($)", "Price ($)")}<input required type="number" step="0.01" value={season.price_per_night} onChange={(e) => setSeason({ ...season, price_per_night: e.target.value })} /></label>
                  <label className="field">{t("من", "From")}<input required type="date" value={season.start_date} onChange={(e) => setSeason({ ...season, start_date: e.target.value })} /></label>
                  <label className="field">{t("إلى", "To")}<input required type="date" value={season.end_date} onChange={(e) => setSeason({ ...season, end_date: e.target.value })} /></label>
                </div>
                <button className="btn ghost">{t("أضف الموسم", "Add season")}</button>
              </form>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
