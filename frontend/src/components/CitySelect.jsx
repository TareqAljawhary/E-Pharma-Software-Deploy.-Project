import { useEffect, useState } from "react";
import { deliveryCities } from "../api";
import { t } from "../i18n";

let cache = null; // load the 81 provinces once

export default function CitySelect({ value, onChange, required, id }) {
  const [cities, setCities] = useState(cache || []);
  useEffect(() => {
    if (cache) return;
    deliveryCities().then((c) => { cache = c; setCities(c); }).catch(() => {});
  }, []);
  return (
    <select id={id} value={value} onChange={(e) => onChange(e.target.value)} required={required}>
      <option value="">{t("Choose your city (il)")}</option>
      {cities.map((c) => <option key={c} value={c}>{c}</option>)}
    </select>
  );
}
