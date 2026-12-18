import { createContext, useContext, useEffect, useState } from "react";
import TR from "./i18n-tr";

// English is written in the code. Turkish comes from i18n-tr.js, looked up by the English text.
// A text that has no Turkish entry stays in English, so nothing ever disappears.
const KEY = "epharma_lang";
let current = (() => { try { return localStorage.getItem(KEY) === "tr" ? "tr" : "en"; } catch { return "en"; } })();

export const lang = () => current;
export const locale = () => (current === "tr" ? "tr-TR" : "en-GB");

// t("Only {n} left", { n: 3 })
export function t(text, vars) {
  let s = current === "tr" && TR[text] !== undefined ? TR[text] : text;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.split(`{${k}}`).join(String(v));
  return s;
}

// The delivery explanation comes from the server in English, built from a few fixed pieces.
// "Includes 2-3 working days by courier to Ankara (zone 2: Near (Marmara and big cities)). Sundays ..."
const ZONE_TR = { "İstanbul": "İstanbul", "Near (Marmara and big cities)": "Yakın (Marmara ve büyük şehirler)", "Standard": "Standart", "Far (East and South-east)": "Uzak (Doğu ve Güneydoğu)" };
export function explainDelivery(text) {
  if (current !== "tr" || !text) return text;
  const m = text.match(/^Includes (.*)\. Sundays and public holidays are not counted\.$/);
  if (!m) return text;
  const days = (d) => d.replace(/working days?/, "iş günü");
  const parts = m[1].split(" + ").map((p) => {
    if (p.startsWith("about 1 working day for the pharmacist")) return "reçetenin eczacı kontrolü için yaklaşık 1 iş günü";
    if (p.startsWith("10-20 working days to bring")) return "ilacın tedarikçiden getirilmesi için 10-20 iş günü";
    const c = p.match(/^(.+?) by courier to (.+?) \(zone (\d): (.+)\)$/);
    if (!c) return p;
    const city = c[2] === "your city" ? "ilinize" : c[2];
    return `${city} için kargoyla ${days(c[1])} (bölge ${c[3]}: ${ZONE_TR[c[4]] || c[4]})`;
  });
  return `Şunları içerir: ${parts.join(" + ")}. Pazar günleri ve resmî tatiller sayılmaz.`;
}

const LangContext = createContext({ lang: "en", setLang: () => {} });
export const useLang = () => useContext(LangContext);

// Changing the language re-draws the whole app (the cart, login and chat are kept).
export function LangProvider({ children }) {
  const [value, setValue] = useState(current);
  useEffect(() => { document.documentElement.lang = value; }, [value]);
  const setLang = (l) => {
    current = l === "tr" ? "tr" : "en";
    try { localStorage.setItem(KEY, current); } catch { /* ignore */ }
    setValue(current);
  };
  return <LangContext.Provider value={{ lang: value, setLang }}>{children(value)}</LangContext.Provider>;
}

// The EN / TR switch in the top bar.
export function LangSwitch() {
  const { lang: l, setLang } = useLang();
  return (
    <div className="lang-switch" role="group" aria-label={t("Language")}>
      <button type="button" className={l === "en" ? "active" : undefined} aria-pressed={l === "en"} onClick={() => setLang("en")} lang="en">EN</button>
      <button type="button" className={l === "tr" ? "active" : undefined} aria-pressed={l === "tr"} onClick={() => setLang("tr")} lang="tr">TR</button>
    </div>
  );
}
