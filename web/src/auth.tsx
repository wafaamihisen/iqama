import { createContext, ReactNode, useContext, useEffect, useState } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { api, hasToken, login as apiLogin, logout as apiLogout, Role, User } from "./api";

interface AuthState { user: User | null; ready: boolean; login: (u: string, p: string) => Promise<User>; logout: () => void }
const Ctx = createContext<AuthState>(null!);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(!hasToken());
  useEffect(() => {
    if (hasToken()) api<User>("/auth/me/").then(setUser).catch(apiLogout).finally(() => setReady(true));
  }, []);
  const login = async (u: string, p: string) => { const me = await apiLogin(u, p); setUser(me); return me; };
  const logout = () => { apiLogout(); setUser(null); };
  return <Ctx.Provider value={{ user, ready, login, logout }}>{children}</Ctx.Provider>;
}
export const useAuth = () => useContext(Ctx);

export function RequireRole({ roles, children }: { roles: Role[]; children: ReactNode }) {
  const { user, ready } = useAuth();
  const loc = useLocation();
  if (!ready) return null;
  if (!user) return <Navigate to={`/login?next=${encodeURIComponent(loc.pathname)}`} replace />;
  if (!roles.includes(user.role)) return <Navigate to="/" replace />;
  return <>{children}</>;
}

export const homeFor = (role: Role) => ({ admin: "/admin", owner: "/owner", worker: "/", guest: "/my-bookings" }[role]);
