import { FormEvent, useState } from "react";
import { api, Apartment, Page, Task, User } from "../../api";
import { today, useFetch } from "../../hooks";
import { formatDate, statusLabel, useI18n } from "../../i18n";

export default function Tasks() {
  const { t, lang } = useI18n();
  const [status, setStatus] = useState("open");
  const { data, reload } = useFetch<Page<Task>>(`/tasks/?status=${status}&page_size=100`);
  const { data: workers } = useFetch<Page<User>>("/staff/?role=worker&page_size=100");
  const { data: apts } = useFetch<Page<Apartment>>("/apartments/?page_size=200");
  const [f, setF] = useState({ apartment: "", kind: "cleaning", title: "", due_date: today(), worker: "" });
  const [err, setErr] = useState("");

  const assign = (task: Task, worker: string) =>
    api(`/tasks/${task.id}/`, { method: "PATCH", body: { worker: worker ? Number(worker) : null } }).then(reload).catch((e) => setErr(e.message));

  async function add(e: FormEvent) {
    e.preventDefault();
    try {
      await api("/tasks/", { body: { ...f, apartment: Number(f.apartment), worker: f.worker ? Number(f.worker) : null } });
      setF({ ...f, title: "" }); reload();
    } catch (e: any) { setErr(e.message); }
  }

  return (
    <>
      <header>
        <h1 style={{ fontSize: "1.75rem", margin: 0 }}>{t("المهام", "Tasks")}</h1>
        <select style={{ width: "auto" }} value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="open">{t("المفتوحة", "Open")}</option><option value="done">{t("المنجزة", "Done")}</option>
        </select>
      </header>
      {err && <div className="alert" style={{ marginBottom: "1rem" }}>{err}</div>}
      <div className="table-wrap" style={{ marginBottom: "1.5rem" }}>
        <table className="data">
          <thead><tr><th>{t("المهمة", "Task")}</th><th>{t("الشقة", "Apartment")}</th><th>{t("الموعد", "Due")}</th><th>{t("العامل", "Worker")}</th><th>{t("الحالة", "Status")}</th><th>{t("الإثبات", "Proof")}</th></tr></thead>
          <tbody>
            {data?.results.map((task) => (
              <tr key={task.id}>
                <td>{task.title} <span className="muted small">({task.kind === "cleaning" ? t("تنظيف", "Cleaning") : t("صيانة", "Repair")})</span></td>
                <td>{task.apartment_name}</td>
                <td className="num" style={{ color: task.status === "open" && task.due_date < today() ? "var(--danger)" : undefined }}>{formatDate(task.due_date, lang)}</td>
                <td>
                  {task.status === "open" ? (
                    <select value={task.worker ?? ""} onChange={(e) => assign(task, e.target.value)}>
                      <option value="">{t("غير مسندة", "Unassigned")}</option>
                      {workers?.results.map((w) => <option key={w.id} value={w.id}>{w.first_name || w.username}</option>)}
                    </select>
                  ) : task.worker_name}
                </td>
                <td><span className={`badge ${task.status}`}>{statusLabel(task.status, t)}</span></td>
                <td>{task.photo ? <a href={task.photo} target="_blank" rel="noreferrer">{t("عرض الصورة", "View photo")}</a> : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {data?.count === 0 && <div className="empty">{t("لا مهام هنا.", "No tasks here.")}</div>}
      </div>

      <form className="panel form" onSubmit={add} style={{ maxWidth: 640 }}>
        <h3>{t("مهمة جديدة", "New task")}</h3>
        <div className="grid2">
          <label className="field">{t("الشقة", "Apartment")}<select required value={f.apartment} onChange={(e) => setF({ ...f, apartment: e.target.value })}>
            <option value="" />{apts?.results.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
          <label className="field">{t("النوع", "Type")}<select value={f.kind} onChange={(e) => setF({ ...f, kind: e.target.value })}>
            <option value="cleaning">{t("تنظيف", "Cleaning")}</option><option value="repair">{t("صيانة", "Repair")}</option></select></label>
          <label className="field">{t("الوصف", "Title")}<input required value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} /></label>
          <label className="field">{t("الموعد", "Due")}<input type="date" required value={f.due_date} onChange={(e) => setF({ ...f, due_date: e.target.value })} /></label>
          <label className="field">{t("العامل", "Worker")}<select value={f.worker} onChange={(e) => setF({ ...f, worker: e.target.value })}>
            <option value="">{t("لاحقاً", "Later")}</option>{workers?.results.map((w) => <option key={w.id} value={w.id}>{w.first_name || w.username}</option>)}</select></label>
        </div>
        <button className="btn">{t("أضف المهمة", "Add task")}</button>
      </form>
    </>
  );
}
