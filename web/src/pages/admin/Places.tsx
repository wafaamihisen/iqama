import { FormEvent, useState } from "react";
import { api, Amenity } from "../../api";
import { useFetch } from "../../hooks";
import { useI18n } from "../../i18n";

interface CityRow { name: string; count: number; active: number }

// صفحة المدن والمرافق: المدينة الجديدة تُضاف من نموذج الشقة، وهنا تُعدَّل أسماء المدن والمرافق
export default function Places() {
  const { t } = useI18n();
  const { data: cities, reload: reloadCities } = useFetch<CityRow[]>("/apartments/cities/?all=1");
  const { data: amenities, reload: reloadAmenities } = useFetch<Amenity[] | { results: Amenity[] }>("/amenities/?page_size=200");
  const amenityList = Array.isArray(amenities) ? amenities : amenities?.results || [];
  const [renames, setRenames] = useState<Record<string, string>>({});
  const [edits, setEdits] = useState<Record<number, Amenity>>({});
  const [fresh, setFresh] = useState({ name_ar: "", name_en: "" });
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  async function run(fn: () => Promise<unknown>, ok: string, after: () => void) {
    try { await fn(); setMsg({ ok: true, text: ok }); after(); } catch (e: any) { setMsg({ ok: false, text: e.message }); }
  }
  const renameCity = (old: string) => {
    const name = (renames[old] || "").trim();
    if (!name || name === old) return;
    run(() => api("/apartments/rename_city/", { body: { old, new: name } }),
      t(`أصبحت «${old}» «${name}» في كل شققها.`, `"${old}" is now "${name}" in all its apartments.`),
      () => { setRenames({ ...renames, [old]: "" }); reloadCities(); });
  };
  const saveAmenity = (a: Amenity) =>
    run(() => api(`/amenities/${a.id}/`, { method: "PATCH", body: { name_ar: a.name_ar, name_en: a.name_en } }),
      t("حُفظ المرفق.", "Amenity saved."), () => { const e = { ...edits }; delete e[a.id]; setEdits(e); reloadAmenities(); });
  const deleteAmenity = (a: Amenity) => confirm(t(`حذف «${a.name_ar}» من كل الشقق؟`, `Delete "${a.name_en}" from all apartments?`)) &&
    run(() => api(`/amenities/${a.id}/`, { method: "DELETE" }), t("حُذف المرفق.", "Amenity deleted."), reloadAmenities);
  function addAmenity(e: FormEvent) {
    e.preventDefault();
    run(() => api("/amenities/", { body: fresh }), t("أُضيف المرفق، ويمكن اختياره الآن في نموذج أي شقة.", "Amenity added; pick it in any apartment form."),
      () => { setFresh({ name_ar: "", name_en: "" }); reloadAmenities(); });
  }

  return (
    <>
      <header><h1 style={{ fontSize: "1.75rem", margin: 0 }}>{t("المدن والمرافق", "Cities and amenities")}</h1></header>
      {msg && <div className={`alert ${msg.ok ? "ok" : ""}`} style={{ marginBottom: "1rem" }}>{msg.text}</div>}

      <div style={{ display: "grid", gap: "1.5rem", gridTemplateColumns: "repeat(auto-fit, minmax(340px, 1fr))", alignItems: "start" }}>
        <section className="panel">
          <h2>{t("المدن", "Cities")}</h2>
          <p className="muted small">{t("لإضافة مدينة جديدة: افتح أي شقة واكتب اسم المدينة في حقل «المدينة». وهنا تغيّر اسم مدينة في كل شققها دفعة واحدة، أو تدمج مدينتين بكتابة اسم موجود.",
            "To add a city, type it in an apartment's City field. Here you rename a city across all its apartments, or merge two by typing an existing name.")}</p>
          <div className="table-wrap">
            <table className="data">
              <thead><tr><th>{t("المدينة", "City")}</th><th>{t("الشقق", "Apartments")}</th><th>{t("اسم جديد", "New name")}</th><th /></tr></thead>
              <tbody>{(cities || []).map((c) => (
                <tr key={c.name}>
                  <td><b>{c.name}</b></td>
                  <td className="num">{c.count}{c.active < c.count && <span className="muted small"> ({t(`${c.count - c.active} موقوفة`, `${c.count - c.active} paused`)})</span>}</td>
                  <td><input value={renames[c.name] || ""} placeholder={c.name} onChange={(e) => setRenames({ ...renames, [c.name]: e.target.value })} /></td>
                  <td><button className="btn sm" disabled={!(renames[c.name] || "").trim()} onClick={() => renameCity(c.name)}>{t("غيّر", "Rename")}</button></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </section>

        <section className="panel">
          <h2>{t("المرافق", "Amenities")}</h2>
          <p className="muted small">{t("المرافق التي يختار منها المدير في نموذج الشقة، وتظهر للضيف في صفحتها.", "The amenities you tick in the apartment form, shown to guests on its page.")}</p>
          <div className="table-wrap">
            <table className="data">
              <thead><tr><th>{t("بالعربية", "Arabic")}</th><th>{t("بالإنجليزية", "English")}</th><th /></tr></thead>
              <tbody>{amenityList.map((a) => {
                const cur = edits[a.id] || a;
                const changed = !!edits[a.id];
                return (
                  <tr key={a.id}>
                    <td><input value={cur.name_ar} onChange={(e) => setEdits({ ...edits, [a.id]: { ...cur, name_ar: e.target.value } })} /></td>
                    <td><input value={cur.name_en} dir="ltr" onChange={(e) => setEdits({ ...edits, [a.id]: { ...cur, name_en: e.target.value } })} /></td>
                    <td><div className="row" style={{ flexWrap: "nowrap" }}>
                      <button className="btn sm" disabled={!changed} onClick={() => saveAmenity(cur)}>{t("احفظ", "Save")}</button>
                      <button className="btn danger sm" onClick={() => deleteAmenity(a)}>{t("حذف", "Delete")}</button>
                    </div></td>
                  </tr>
                );
              })}</tbody>
            </table>
          </div>
          <form className="row" style={{ marginTop: "1rem" }} onSubmit={addAmenity}>
            <input required placeholder={t("مثال: مسبح", "e.g. مسبح")} value={fresh.name_ar} onChange={(e) => setFresh({ ...fresh, name_ar: e.target.value })} style={{ flex: 1 }} />
            <input required dir="ltr" placeholder="e.g. Pool" value={fresh.name_en} onChange={(e) => setFresh({ ...fresh, name_en: e.target.value })} style={{ flex: 1 }} />
            <button className="btn">{t("أضف مرفقاً", "Add amenity")}</button>
          </form>
        </section>
      </div>
    </>
  );
}
