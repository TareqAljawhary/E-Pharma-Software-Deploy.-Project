import { createContext, useCallback, useContext, useEffect, useState } from "react";
import * as api from "@shop/api";
import { useAuth } from "@shop/AuthContext";

// The logged-in pharmacist's pharmacy (or null if they have not applied yet).
// The sidebar needs it too: until an admin verifies the pharmacy, only the application is shown.
const PharmacyContext = createContext({ pharmacy: undefined, setPharmacy: () => {} });

export function PharmacyProvider({ children }) {
  const { user } = useAuth();
  const [pharmacy, setPharmacy] = useState(undefined); // undefined = loading
  const [error, setError] = useState(null);

  const reload = useCallback(() => {
    setError(null);
    return api.sellerMe().then(setPharmacy).catch((e) => { setError(e); setPharmacy(null); });
  }, []);

  useEffect(() => {
    setPharmacy(undefined);
    if (user?.role === "pharmacist") reload();
  }, [user?.id, user?.role, reload]);

  return <PharmacyContext.Provider value={{ pharmacy, setPharmacy, reload, error }}>{children}</PharmacyContext.Provider>;
}

export const usePharmacy = () => useContext(PharmacyContext);
