import { t } from "../i18n";
// Simulated card form. Nothing is charged; the backend only checks the details look valid
// and keeps the brand and last 4 digits.

export const EMPTY_CARD = { holder_name: "", number: "", expiry: "", cvv: "" };

const groups = (digits) => digits.replace(/(\d{4})(?=\d)/g, "$1 ");

export function brandOf(number) {
  const n = number.replace(/\D/g, "");
  if (n.startsWith("9792")) return "Troy";
  if (n.startsWith("4")) return "Visa";
  if (/^5[1-5]/.test(n) || (+n.slice(0, 4) >= 2221 && +n.slice(0, 4) <= 2720)) return "Mastercard";
  if (/^3[47]/.test(n)) return "Amex";
  return "";
}

// Turn the form into what the API expects.
export function cardPayload(card) {
  const [mm, yy] = card.expiry.split("/").map((x) => parseInt(x, 10));
  return {
    holder_name: card.holder_name.trim(),
    number: card.number.replace(/\D/g, ""),
    expiry_month: mm || 0,
    expiry_year: yy || 0,
    cvv: card.cvv,
  };
}

export default function CardForm({ card, onChange }) {
  const set = (k, v) => onChange({ ...card, [k]: v });
  const brand = brandOf(card.number);

  const onExpiry = (v) => {
    let d = v.replace(/\D/g, "").slice(0, 4);
    if (d.length >= 3) d = d.slice(0, 2) + "/" + d.slice(2);
    set("expiry", d);
  };

  return (
    <div className="card-form">
      <label>{t("Name on card")}
        <input value={card.holder_name} onChange={(e) => set("holder_name", e.target.value)} required autoComplete="cc-name" />
      </label>
      <label>{t("Card number")} {brand && <span className="brand-tag">{brand}</span>}
        <input
          value={card.number}
          onChange={(e) => set("number", groups(e.target.value.replace(/\D/g, "").slice(0, 19)))}
          inputMode="numeric" placeholder="4242 4242 4242 4242" required autoComplete="cc-number"
        />
      </label>
      <div className="row-2">
        <label>{t("Expiry (MM/YY)")}
          <input value={card.expiry} onChange={(e) => onExpiry(e.target.value)} placeholder="12/28" inputMode="numeric" required autoComplete="cc-exp" />
        </label>
        <label>CVV
          <input value={card.cvv} onChange={(e) => set("cvv", e.target.value.replace(/\D/g, "").slice(0, 4))} inputMode="numeric" placeholder="123" required autoComplete="cc-csc" />
        </label>
      </div>
      <p className="muted small-text">
        {t("Demo only, no money is taken. Test card:")} <code>4242 4242 4242 4242</code>{t(", any future date, any 3-digit CVV.")}{" "}
        {t("Use")} <code>4000 0000 0000 0002</code> {t("to see a declined card.")}
      </p>
    </div>
  );
}
