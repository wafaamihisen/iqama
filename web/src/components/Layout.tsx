import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { homeFor, useAuth } from "../auth";
import { useI18n } from "../i18n";
import { Logo } from "./Logo";

export function SiteLayout() {
  const { user, logout } = useAuth();
  const { t, toggle, lang } = useI18n();
  const nav = useNavigate();
  return (
    <>
      <header className="topbar">
        <div className="wrap">
          <NavLink to="/" className="brand"><Logo />{t("إقامة", "Iqama")}</NavLink>
          <nav>
            <NavLink to="/" end>{t("الشقق", "Apartments")}</NavLink>
            {user ? (
              <>
                <NavLink to={homeFor(user.role)}>{user.role === "guest" ? t("حجوزاتي", "My bookings") : t("لوحة التحكم", "Dashboard")}</NavLink>
                <button className="btn ghost sm" onClick={() => { logout(); nav("/"); }}>{t("خروج", "Log out")}</button>
              </>
            ) : (
              <NavLink to="/login" className="btn sm">{t("دخول", "Log in")}</NavLink>
            )}
            <button className="lang" onClick={toggle}>{lang === "ar" ? "EN" : "عربي"}</button>
          </nav>
        </div>
      </header>
      <Outlet />
    </>
  );
}

export function AdminLayout({ owner = false }: { owner?: boolean }) {
  const { user, logout } = useAuth();
  const { t, toggle, lang } = useI18n();
  const nav = useNavigate();
  const links = owner
    ? [["/owner", t("كشف الحساب", "Statement")]]
    : [["/admin", t("اليوم", "Today")], ["/admin/bookings", t("الحجوزات", "Bookings")],
       ["/admin/apartments", t("الشقق", "Apartments")], ["/admin/places", t("المدن والمرافق", "Cities & amenities")], ["/admin/tasks", t("المهام", "Tasks")],
       ["/admin/expenses", t("المصاريف", "Expenses")], ["/admin/staff", t("الموظفون", "Staff")]];
  return (
    <div className="admin">
      <aside className="side">
        <NavLink to="/" className="brand"><Logo />{t("إقامة", "Iqama")}</NavLink>
        {links.map(([to, label]) => <NavLink key={to} to={to} end={to === "/admin" || to === "/owner"}>{label}</NavLink>)}
        <div className="foot">
          <span>{user?.first_name || user?.username}</span>
          <button className="lang" onClick={toggle}>{lang === "ar" ? "English" : "العربية"}</button>
          <button className="btn ghost sm" onClick={() => { logout(); nav("/login"); }}>{t("خروج", "Log out")}</button>
        </div>
      </aside>
      <main className="main"><Outlet /></main>
    </div>
  );
}
