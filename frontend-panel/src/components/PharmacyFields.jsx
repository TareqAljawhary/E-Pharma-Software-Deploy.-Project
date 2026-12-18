import { useCallback } from "react";
import CitySelect from "@shop/components/CitySelect";
import PharmacyMap from "@shop/components/PharmacyMap";
import { t } from "@shop/i18n";

export const EMPTY_PHARMACY = {
  name: "", licence_number: "", phone: "", city: "İstanbul", district: "", address: "", latitude: null, longitude: null,
};
const DOC_TYPES = "application/pdf,image/png,image/jpeg";
const MAX_BYTES = 5 * 1024 * 1024;

export const fromPharmacy = (p) => (p ? {
  name: p.name, licence_number: p.licence_number, phone: p.phone, city: p.city, district: p.district,
  address: p.address, latitude: p.latitude, longitude: p.longitude,
} : EMPTY_PHARMACY);

// Checks the chosen files before upload (the server checks them again).
export function checkFile(f) {
  if (!f) return null;
  if (!DOC_TYPES.split(",").includes(f.type)) return t("{name}: documents must be PDF, PNG or JPG files.", { name: f.name });
  if (f.size > MAX_BYTES) return t("{name} is larger than 5 MB.", { name: f.name });
  return null;
}

/** The pharmacy details, a map to place the pharmacy, and the proof documents. */
export default function PharmacyFields({ value, onChange, files, onFiles, docsRequired = true, existingDocs = [] }) {
  const set = (k) => (e) => onChange({ ...value, [k]: e.target.value });
  const pick = useCallback((loc) => onChange((v) => ({ ...v, latitude: loc.lat, longitude: loc.lng })), [onChange]);
  const has = (kind) => existingDocs.some((d) => d.kind === kind);

  return (
    <>
      <fieldset className="card form-section">
        <legend><h2>{t("Your pharmacy")}</h2></legend>
        <div className="row-2">
          <label>{t("Pharmacy name")}<input value={value.name} onChange={set("name")} required minLength={3} maxLength={150} placeholder={t("e.g. Arslan Eczanesi")} /></label>
          <label>{t("Licence number")} <span className="muted">{t("(from your operating licence)")}</span>
            <input value={value.licence_number} onChange={set("licence_number")} required minLength={3} maxLength={60} placeholder="34-ECZ-1234" /></label>
        </div>
        <div className="row-2">
          <label>{t("Pharmacy phone")}<input value={value.phone} onChange={set("phone")} required inputMode="tel" placeholder="0212 123 45 67" /></label>
          <label>{t("City (il)")}<CitySelect value={value.city} onChange={(city) => onChange({ ...value, city })} required /></label>
        </div>
        <div className="row-2">
          <label>{t("District (ilçe)")}<input value={value.district} onChange={set("district")} required minLength={2} maxLength={60} placeholder={t("e.g. Kadıköy")} /></label>
          <label>{t("Address")}<input value={value.address} onChange={set("address")} required minLength={5} maxLength={300} placeholder={t("Street, building no")} /></label>
        </div>
        <p className="field-label">{t("Location on the map")}</p>
        <p className="muted small-text">{t("Click the map where your pharmacy is. Customers use this pin to find the nearest pharmacy.")}</p>
        <PharmacyMap height={300} onPick={pick} pick={value.latitude != null ? { lat: value.latitude, lng: value.longitude } : null}
          label={t("Click to place your pharmacy")} />
        <p className="small-text" aria-live="polite">
          {value.latitude != null
            ? t("Pin placed at {lat}, {lng}.", { lat: value.latitude.toFixed(5), lng: value.longitude.toFixed(5) })
            : <span className="field-error">{t("No pin yet: click the map.")}</span>}
        </p>
      </fieldset>

      <fieldset className="card form-section">
        <legend><h2>{t("Proof that you are a pharmacist")}</h2></legend>
        <p className="muted small-text">{t("Our team checks these before your store opens. PDF, PNG or JPG, up to 5 MB each. Only admins can see them.")}</p>
        {existingDocs.length > 0 && (
          <ul className="doc-list">
            {existingDocs.map((d) => <li key={d.id}>{d.kind === "diploma" ? t("Pharmacist diploma") : d.kind === "licence" ? t("Pharmacy licence") : t("Other document")}: {d.original_name}</li>)}
          </ul>
        )}
        <div className="row-2">
          <label>{t("Pharmacist diploma or certificate")}{docsRequired && !has("diploma") ? "" : <span className="muted"> {t("(optional, already sent)")}</span>}
            <input type="file" accept={DOC_TYPES} required={docsRequired && !has("diploma")} onChange={(e) => onFiles({ ...files, diploma: e.target.files[0] || null })} />
          </label>
          <label>{t("Pharmacy operating licence (ruhsat)")}{docsRequired && !has("licence") ? "" : <span className="muted"> {t("(optional, already sent)")}</span>}
            <input type="file" accept={DOC_TYPES} required={docsRequired && !has("licence")} onChange={(e) => onFiles({ ...files, licence: e.target.files[0] || null })} />
          </label>
        </div>
        <label>{t("Other documents")} <span className="muted">{t("(optional)")}</span>
          <input type="file" accept={DOC_TYPES} multiple onChange={(e) => onFiles({ ...files, other: [...e.target.files] })} />
        </label>
      </fieldset>
    </>
  );
}
