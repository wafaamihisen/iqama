import { FormEvent, useState } from "react";
import { api, Page, User } from "../../api";
import { useFetch } from "../../hooks";
import { useI18n } from "../../i18n";

export default function Staff() {
  const { t } = useI18n();
  const { data, reload } = useFetch<Page<User>>("/staff/?page_size=200");
  const [f, setF] = useState({ username: "", first_name: "", phone: "", email: "", role: "worker", password: "" });
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const roles: Record<string, string> = { admin: t("مدير", "Admin"), owner: t("مالك", "Owner"), worker: t("عامل", "Worker") };

  async function add(e: FormEvent) {
    e.preventDefault();
    try { await api("/staff/", { body: f }); setMsg({ ok: true, text: t("أُنشئ الحساب.", "Account created.") }); setF({ ...f, username: "", first_name: "", phone: "", email: "", password: "" }); reload(); }
    catch (e: any) { setMsg({ ok: false, text: e.message }); }
  }
  return (
    <>
      <header><h1 style={{ fontSize: "1.75rem", margin: 0 }}>{t("الموظفون والمالكون", "Staff and owners")}</h1></header>
      {msg && <div className={`alert ${msg.ok ? "ok" : ""}`} style={{ marginBottom: "1rem" }}>{msg.text}</div>}
      <div className="table-wrap" style={{ marginBottom: "1.5rem" }}>
        <table className="data">
          <thead><tr><th>{t("الاسم", "Name")}</th><th>{t("اسم المستخدم", "Username")}</th><th>{t("الدور", "Role")}</th><th>{t("الهاتف", "Phone")}</th></tr></thead>
          <tbody>{data?.results.map((u) => <tr key={u.id}><td>{u.first_name}</td><td>{u.username}</td><td>{roles[u.role]}</td><td className="num">{u.phone}</td></tr>)}</tbody>
        </table>
      </div>
      <form className="panel form" onSubmit={add} style={{ maxWidth: 640 }}>
        <h3>{t("حساب جديد", "New account")}</h3>
        <div className="grid2">
          <label className="field">{t("الاسم", "Name")}<input required value={f.first_name} onChange={(e) => setF({ ...f, first_name: e.target.value })} /></label>
          <label className="field">{t("اسم المستخدم", "Username")}<input required value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} /></label>
          <label className="field">{t("الدور", "Role")}<select value={f.role} onChange={(e) => setF({ ...f, role: e.target.value })}>
            {Object.entries(roles).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          <label className="field">{t("الهاتف", "Phone")}<input value={f.phone} onChange={(e) => setF({ ...f, phone: e.target.value })} /></label>
          <label className="field">{t("البريد", "Email")}<input type="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></label>
          <label className="field">{t("كلمة المرور", "Password")}<input required type="password" minLength={8} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></label>
        </div>
        <button className="btn">{t("أنشئ الحساب", "Create account")}</button>
      </form>
    </>
  );
}
