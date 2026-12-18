// The customer's location, used to sort pharmacies by distance. It stays in this browser only.
import { useEffect, useState } from "react";

const KEY = "epharma_location";

export function savedLocation() {
  try {
    const v = JSON.parse(localStorage.getItem(KEY));
    return v && typeof v.lat === "number" && typeof v.lng === "number" ? v : null;
  } catch {
    return null;
  }
}

function save(loc) {
  try {
    if (loc) localStorage.setItem(KEY, JSON.stringify(loc));
    else localStorage.removeItem(KEY);
  } catch { /* ignore */ }
  window.dispatchEvent(new Event("epharma:location"));
}

// Straight-line distance in km between two points (haversine formula).
export function distanceKm(a, b) {
  if (!a || !b || b.lat == null || b.lng == null) return null;
  const r = (d) => (d * Math.PI) / 180;
  const dLat = r(b.lat - a.lat);
  const dLng = r(b.lng - a.lng);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(r(a.lat)) * Math.cos(r(b.lat)) * Math.sin(dLng / 2) ** 2;
  return 6371 * 2 * Math.asin(Math.sqrt(h));
}

export const km = (d) => (d == null ? "" : d < 1 ? `${Math.round(d * 1000)} m` : `${d.toFixed(d < 10 ? 1 : 0)} km`);

// { location, locate(), setLocation(), clear(), busy, error }
export function useMyLocation() {
  const [location, setLoc] = useState(savedLocation);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const on = () => setLoc(savedLocation());
    window.addEventListener("epharma:location", on);
    return () => window.removeEventListener("epharma:location", on);
  }, []);

  const setLocation = (loc) => { setError(null); save(loc); };

  const locate = () => {
    if (!navigator.geolocation) return setError("no-geo");
    setBusy(true);
    setError(null);
    navigator.geolocation.getCurrentPosition(
      (pos) => { setBusy(false); save({ lat: pos.coords.latitude, lng: pos.coords.longitude, source: "gps" }); },
      () => { setBusy(false); setError("denied"); },
      { enableHighAccuracy: false, timeout: 10000, maximumAge: 600000 }
    );
  };

  return { location, locate, setLocation, clear: () => save(null), busy, error };
}

// Where a product's pharmacy is.
export const placeOf = (p) => (p && p.pharmacy_latitude != null ? { lat: p.pharmacy_latitude, lng: p.pharmacy_longitude } : null);
