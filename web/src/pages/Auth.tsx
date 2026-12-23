import { FormEvent, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api";
import { homeFor, useAuth } from "../auth";
import { useI18n } from "../i18n";

export function Login() {
  const { t } = useI18n();
  const { login } = useAuth();
  const nav = useNavigate();
  const [params] = useSearchParams();
  const [f, setF] = useState({ username: "", password: "" });
  const [err, setErr] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault(); setErr("");
    try {
      const me = await login(f.username, f.password);
      nav(params.get("next") || homeFor(me.role));
    } catch { setErr(t("اسم المستخدم أو كلمة المرور غير صحيحة.", "Wrong username or password.")); }
  }
  return (
    <div className="wrap" style={{ maxWidth: 420, padding: "3rem 0" }}>
      <h1 style={{ fontSize: "2rem" }}>{t("تسجيل الدخول", "Log in")}</h1>
      <form className="form panel" onSubmit={submit}>
        {err && <div className="alert">{err}</div>}
        <label className="field">{t("اسم المستخدم", "Username")}<input required autoComplete="username" value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} /></label>
        <label className="field">{t("كلمة المرور", "Password")}<input required type="password" autoComplete="current-password" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></label>
        <button className="btn">{t("دخول", "Log in")}</button>
        <p className="small muted">{t("ليس لديك حساب؟", "No account?")} <Link to={`/register?${params}`}>{t("أنشئ حساباً", "Create one")}</Link></p>
      </form>
    </div>
  );
}

export function Register() {
  const { t } = useI18n();
  const { login } = useAuth();
  const nav = useNavigate();
  const [params] = useSearchParams();
  const [f, setF] = useState({ username: "", first_name: "", last_name: "", email: "", phone: "", password: "" });
  const [err, setErr] = useState("");
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault(); setErr("");
    try {
      await api("/auth/register/", { body: f });
      await login(f.username, f.password);
      nav(params.get("next") || "/my-bookings");
    } catch (e: any) { setErr(e.message); }
  }
  return (
    <div className="wrap" style={{ maxWidth: 480, padding: "3rem 0" }}>
      <h1 style={{ fontSize: "2rem" }}>{t("حساب جديد", "Create account")}</h1>
      <form className="form panel" onSubmit={submit}>
        {err && <div className="alert">{err}</div>}
        <div className="grid2">
          <label className="field">{t("الاسم", "First name")}<input required value={f.first_name} onChange={set("first_name")} /></label>
          <label className="field">{t("الكنية", "Last name")}<input value={f.last_name} onChange={set("last_name")} /></label>
        </div>
        <label className="field">{t("اسم المستخدم", "Username")}<input required value={f.username} onChange={set("username")} /></label>
        <label className="field">{t("البريد الإلكتروني", "Email")}<input type="email" required value={f.email} onChange={set("email")} /></label>
        <label className="field">{t("الهاتف", "Phone")}<input value={f.phone} onChange={set("phone")} /></label>
        <label className="field">{t("كلمة المرور (8 أحرف على الأقل)", "Password (8+ characters)")}<input type="password" required minLength={8} value={f.password} onChange={set("password")} /></label>
        <button className="btn">{t("أنشئ الحساب", "Create account")}</button>
      </form>
    </div>
  );
}
