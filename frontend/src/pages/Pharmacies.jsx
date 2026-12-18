import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { listPharmacies } from "../api";
import { ErrorBox } from "../components/ui";
import PharmacyMap from "../components/PharmacyMap";
import { distanceKm, km, useMyLocation } from "../geo";
import { t } from "../i18n";

// All verified pharmacies on a map, nearest first when we know where you are.
export default function Pharmacies() {
  const [list, setList] = useState(null);
  const [error, setError] = useState(null);
  const [selected, setSelected] = useState(null);
  const { location, locate, setLocation, clear, busy, error: locError } = useMyLocation();

  useEffect(() => { listPharmacies().then(setList).catch(setError); }, []);

  const ranked = useMemo(() => (list || [])
    .map((p) => ({ ...p, distance: distanceKm(location, { lat: p.latitude, lng: p.longitude }) }))
    .sort((a, b) => (location ? a.distance - b.distance : 0) || a.name.localeCompare(b.name)), [list, location]);

  const choose = (id) => {
    setSelected(id);
    document.getElementById(`pharmacy-${id}`)?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  };

  return (
    <>
      <nav className="breadcrumb" aria-label={t("Breadcrumb")}>
        <Link to="/">{t("Home")}</Link><span>/</span><span aria-current="page">{t("Pharmacies")}</span>
      </nav>
      <div className="title-row">
        <div>
          <h1 className="page-title">{t("Pharmacies near you")}</h1>
          <p className="muted">{t("Every pharmacy here was checked by our team: pharmacist diploma, licence and address.")}</p>
        </div>
        <div className="actions">
          {location ? (
            <button className="btn outline small" onClick={clear}>{t("Forget my location")}</button>
          ) : (
            <button className="btn small" onClick={locate} disabled={busy}>{busy ? t("Finding you…") : t("Use my location")}</button>
          )}
        </div>
      </div>
      {locError && <p className="alert warn">{t("We couldn't get your location. Click the map where you are instead.")}</p>}
      <ErrorBox error={error} />

      <div className="pharmacy-layout">
        <div className="pharmacy-list">
          {list === null ? <p className="muted">{t("Loading…")}</p> : ranked.length === 0 ? (
            <div className="empty"><p>{t("No verified pharmacies yet.")}</p></div>
          ) : ranked.map((p, i) => (
            <article key={p.id} id={`pharmacy-${p.id}`} className={`card pharmacy-item${selected === p.id ? " selected" : ""}`}
              onMouseEnter={() => setSelected(p.id)}>
              <div className="title-row">
                <h2><Link to={`/pharmacies/${p.id}`}>{p.name}</Link></h2>
                {location && <span className={i === 0 ? "distance nearest" : "distance"}>{i === 0 ? t("Nearest, {d}", { d: km(p.distance) }) : km(p.distance)}</span>}
              </div>
              <p className="muted small-text">{p.address}, {p.district} / {p.city}</p>
              <p className="small-text">{p.product_count === 1 ? t("1 product") : t("{n} products", { n: p.product_count })}
                {p.owner_name && <span className="muted">, {t("pharmacist {name}", { name: p.owner_name })}</span>}</p>
              <Link to={`/pharmacies/${p.id}`} className="btn outline small">{t("Visit store")}</Link>
            </article>
          ))}
        </div>
        <div className="pharmacy-map-wrap">
          <PharmacyMap pharmacies={ranked} selectedId={selected} onSelect={choose} me={location} height={560}
            onPick={(loc) => setLocation({ ...loc, source: "map" })} />
          <p className="muted small-text">{t("Tip: click the map to set where you are.")}</p>
        </div>
      </div>
    </>
  );
}
