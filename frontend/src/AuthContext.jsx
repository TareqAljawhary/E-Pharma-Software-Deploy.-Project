import { createContext, useCallback, useContext, useEffect, useState } from "react";
import * as api from "./api";

// Keeps the logged-in user (or null) and offers login / logout to every page.
// The login is saved in the browser, so a page refresh keeps you logged in.
// The shop and the E-Pharma Panel each wrap their app in this, with the roles allowed there:
//   shop:  <AuthProvider portal="shop" roles={["customer"]}>
//   panel: <AuthProvider portal="panel" roles={["pharmacist", "admin"]}>
// A saved login of another role (for example an old one from before the split) is simply forgotten.
const AuthContext = createContext(null);

export function AuthProvider({ children, portal, roles }) {
  const allowed = useCallback((u) => !roles || roles.includes(u.role), [roles]);
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(api.getToken()));
  // true right after the user pressed "Log out" (so private pages send them home, not to the login page)
  const [loggedOut, setLoggedOut] = useState(false);

  // On page load: if a token was saved, ask the backend who we are.
  useEffect(() => {
    if (!api.getToken()) return;
    api.me()
      .then((u) => { if (allowed(u)) setUser(u); else api.setToken(null); })
      .catch((e) => { if (e.status === 401) api.setToken(null); }) // expired; keep it if the backend was just off
      .finally(() => setLoading(false));
  }, []);

  // The backend said the token expired (any 401): log out everywhere.
  useEffect(() => {
    const onLogout = () => setUser(null);
    window.addEventListener("epharma:logout", onLogout);
    return () => window.removeEventListener("epharma:logout", onLogout);
  }, []);

  // Logging in or out in another tab updates this tab too.
  useEffect(() => {
    const onStorage = (e) => {
      if (e.key !== "epharma_token") return;
      if (!e.newValue) setUser(null);
      else api.me().then((u) => setUser(allowed(u) ? u : null)).catch(() => setUser(null));
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  const login = useCallback(async (email, password, remember = true) => {
    const { access_token } = await api.login(email, password, remember, portal);
    api.setToken(access_token, remember);
    const u = await api.me();
    if (!allowed(u)) { // only happens with an old backend that ignores "portal"
      api.setToken(null);
      throw new Error("This account can't log in here.");
    }
    setLoggedOut(false);
    setUser(u);
    return u;
  }, [portal, allowed]);

  const logout = useCallback(() => {
    api.setToken(null);
    setLoggedOut(true);
    setTimeout(() => setLoggedOut(false), 1000); // only for the page we were on when logging out
    setUser(null);
    window.dispatchEvent(new CustomEvent("epharma:toast", { detail: "You are logged out. See you soon!" }));
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, loggedOut, login, logout, setUser }}>{children}</AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
