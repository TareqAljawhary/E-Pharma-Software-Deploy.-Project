import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { t } from "../i18n";

// İstanbul, where the demo pharmacies are. The map zooms to fit the pharmacies it shows.
const DEFAULT_CENTER = [41.02, 28.98];
const TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';

const pin = (cls, label) => L.divIcon({
  className: `map-pin ${cls}`,
  html: `<span aria-hidden="true"></span>${label ? `<b>${label}</b>` : ""}`,
  iconSize: [22, 22],
  iconAnchor: [11, 22],
  popupAnchor: [0, -20],
});

const escape = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/**
 * pharmacies: [{ id, name, district, latitude, longitude }]  shown as pins
 * selectedId / onSelect: highlight a pharmacy, tell the page when a pin is clicked
 * me: { lat, lng }  the customer's location (a different pin)
 * pick / onPick: picker mode, for the pharmacist sign-up: click the map to place your pharmacy
 */
export default function PharmacyMap({ pharmacies = [], selectedId, onSelect, me, pick, onPick, height = 380, label }) {
  const box = useRef(null);
  const map = useRef(null);
  const layer = useRef(null);
  const fitted = useRef(false);

  useEffect(() => {
    const m = L.map(box.current, { scrollWheelZoom: false, zoomControl: true, zoomAnimation: false, fadeAnimation: false, markerZoomAnimation: false }).setView(DEFAULT_CENTER, 11);
    L.tileLayer(TILES, { attribution: ATTRIBUTION, maxZoom: 19 }).addTo(m);
    layer.current = L.layerGroup().addTo(m);
    map.current = m;
    return () => { m.remove(); map.current = null; };
  }, []);

  // Clicking the map places the pin in picker mode.
  useEffect(() => {
    const m = map.current;
    if (!m || !onPick) return undefined;
    const click = (e) => onPick({ lat: Number(e.latlng.lat.toFixed(6)), lng: Number(e.latlng.lng.toFixed(6)) });
    m.on("click", click);
    return () => m.off("click", click);
  }, [onPick]);

  // Re-fit when the customer's location arrives.
  useEffect(() => { fitted.current = false; }, [me?.lat, me?.lng]);

  useEffect(() => {
    const m = map.current;
    if (!m) return;
    layer.current.clearLayers();
    const points = [];
    pharmacies.forEach((p) => {
      if (p.latitude == null) return;
      const ll = [p.latitude, p.longitude];
      points.push(ll);
      const mk = L.marker(ll, { icon: pin(p.id === selectedId ? "selected" : "store"), title: p.name, keyboard: true })
        .bindPopup(`<strong>${escape(p.name)}</strong><br>${escape(p.district || "")}`)
        .addTo(layer.current);
      if (onSelect) mk.on("click", () => onSelect(p.id));
      if (p.id === selectedId && pharmacies.length > 1) mk.openPopup();
    });
    if (me) {
      points.push([me.lat, me.lng]);
      L.marker([me.lat, me.lng], { icon: pin("me"), title: t("You are here"), interactive: false }).addTo(layer.current);
    }
    if (pick) {
      L.marker([pick.lat, pick.lng], { icon: pin("selected"), title: t("Your pharmacy") }).addTo(layer.current);
    }
    if (pick) {
      m.setView([pick.lat, pick.lng], Math.max(m.getZoom(), 15));
    } else if (!fitted.current && points.length) {
      fitted.current = true;
      if (points.length === 1) m.setView(points[0], 14);
      else m.fitBounds(points, { padding: [36, 36], maxZoom: 14 });
    }
  }, [pharmacies, selectedId, me, pick, onSelect]);

  return <div className="pharmacy-map" ref={box} style={{ height }} role="region" aria-label={label || t("Map of pharmacies")} />;
}
