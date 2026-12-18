import { useEffect, useState } from "react";
import { imageSrc } from "../api";

// Drawn product pictures (SVG), so every medicine has a realistic-looking package without
// using any real brand's photos. The package type comes from the product name:
//   syrup -> bottle, spray -> nasal spray, cream/gel -> tube, effervescent -> tube of tablets,
//   vitamins/supplements -> jar, capsules/tablets/other -> carton box with a blister strip.
// Colours come from the category, so products in the same category look like one range.

const PALETTES = [
  ["#0a8a5f", "#d9f3e8"], // green
  ["#2563eb", "#dbe7ff"], // blue
  ["#e0533d", "#ffe3dc"], // coral
  ["#7c3aed", "#ece4ff"], // purple
  ["#d97706", "#fff0d6"], // amber
  ["#0e7490", "#d6f1f6"], // teal
  ["#be185d", "#fde2ef"], // pink
  ["#4d7c0f", "#ebf5d6"], // olive
];

function hash(s) {
  let h = 0;
  for (const ch of String(s)) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return h;
}

export function productForm(name = "") {
  const n = name.toLowerCase();
  if (/syrup|şurup|suspension|solution|drops/.test(n)) return "bottle";
  if (/spray/.test(n)) return "spray";
  if (/effervescent/.test(n)) return "fizz";
  if (/cream|gel|ointment|krem|pomad/.test(n)) return "tube";
  if (/vitamin|magnesium|zinc|omega|iron|calcium|probiotic|\biu\b/.test(n)) return "jar";
  return "box";
}

const FORM_LABEL = {
  bottle: "Oral solution", spray: "Nasal spray", fizz: "Effervescent tablets",
  tube: "Cream", jar: "Food supplement", box: "Tablets",
};

const FORM_WORDS = /\b(syrup|oral solution|suspension|nasal spray|spray|cream|gel|ointment|effervescent|film-coated|tablets?|capsules?|lozenges?|drops)\b/gi;

// "Paracetamol 120 mg/5 ml Syrup (sample)" -> ["Paracetamol", "120 mg/5 ml"]
export function splitName(name = "") {
  const clean = name.replace(/\(.*?\)/g, "").trim();
  const m = clean.match(/\d[\d.,]*\s*(?:mg|mcg|µg|g|ml|iu|%)(?:\s*\/\s*\d+\s*ml)?/i);
  const strength = m ? m[0] : "";
  const title = (m ? clean.replace(m[0], " ") : clean).replace(FORM_WORDS, " ").replace(/\s+/g, " ").trim();
  return [title || clean, strength];
}

function boxLabel(name) {
  if (/capsule/i.test(name)) return "Capsules";
  if (/lozenge/i.test(name)) return "Lozenges";
  return "Tablets";
}

// Split a long title into two lines at the space closest to the middle.
function lines(title, max) {
  if (title.length <= max || !title.includes(" ")) return [title];
  const mid = title.length / 2;
  let best = -1;
  for (let i = 0; i < title.length; i++) if (title[i] === " " && (best < 0 || Math.abs(i - mid) < Math.abs(best - mid))) best = i;
  return [title.slice(0, best), title.slice(best + 1)];
}

function Label({ x, y, w, title, sub, color, size = 15 }) {
  const tx = x + w / 2;
  const max = Math.floor(w / (size * 0.62));
  const ls = lines(title, max);
  const fs = ls.length > 1 ? size * 0.82 : title.length > max ? size * 0.8 : size;
  const top = ls.length > 1 ? y - fs * 0.55 : y;
  const font = "'Plus Jakarta Sans','Segoe UI',Arial,sans-serif";
  return (
    <>
      {ls.map((l, i) => (
        <text key={i} x={tx} y={top + i * fs * 1.1} textAnchor="middle" fontSize={fs} fontWeight="800" fill="#13302a"
          fontFamily={font} {...(l.length > max ? { textLength: w - 10, lengthAdjust: "spacingAndGlyphs" } : {})}>{l}</text>
      ))}
      {sub && (
        <text x={tx} y={top + (ls.length - 1) * fs * 1.1 + size + 2} textAnchor="middle" fontSize={size * 0.8}
          fontWeight="700" fill={color} fontFamily={font}>{sub}</text>
      )}
    </>
  );
}

// Shows the product's real photo when it has one; if there is no photo (or it can't load,
// e.g. no internet) it falls back to a drawn package.
export default function ProductImage({ product, categoryName = "", className = "" }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [product?.image_url]); // a new photo gets a new chance to load
  if (product?.image_url && !failed) {
    return (
      <div className={`photo-frame ${className}`}>
        <img src={imageSrc(product.image_url)} alt={product.name} loading="lazy" onError={() => setFailed(true)} />
        {product.is_controlled && <span className="photo-rx">Rx</span>}
      </div>
    );
  }
  return <DrawnPackage product={product} categoryName={categoryName} className={className} />;
}

function DrawnPackage({ product, categoryName = "", className = "" }) {
  const name = product?.name || "Medicine";
  const form = productForm(name);
  const [c, soft] = PALETTES[hash(categoryName || product?.category_id || name) % PALETTES.length];
  const [title, strength] = splitName(name);
  const rx = product?.is_controlled;
  const id = `p${product?.id ?? hash(name)}`;

  return (
    <svg viewBox="0 0 240 200" className={`product-image ${className}`} role="img" aria-label={`${name} package`}>
      <defs>
        <linearGradient id={`${id}-bg`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={soft} />
          <stop offset="1" stopColor="#ffffff" />
        </linearGradient>
        <linearGradient id={`${id}-shine`} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#fff" stopOpacity="0" />
          <stop offset="0.5" stopColor="#fff" stopOpacity="0.55" />
          <stop offset="1" stopColor="#fff" stopOpacity="0" />
        </linearGradient>
        <linearGradient id={`${id}-glass`} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#7a4a1d" />
          <stop offset="0.35" stopColor="#b9772f" />
          <stop offset="1" stopColor="#6b3f17" />
        </linearGradient>
        <linearGradient id={`${id}-metal`} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#9aa4ab" />
          <stop offset="0.5" stopColor="#eef1f3" />
          <stop offset="1" stopColor="#8c969d" />
        </linearGradient>
        <filter id={`${id}-sh`} x="-20%" y="-20%" width="140%" height="140%">
          <feDropShadow dx="0" dy="4" stdDeviation="4" floodColor="#0b3b2e" floodOpacity="0.18" />
        </filter>
      </defs>
      <rect width="240" height="200" fill={`url(#${id}-bg)`} />
      <ellipse cx="120" cy="178" rx="78" ry="8" fill="#0b3b2e" opacity="0.1" />

      {form === "box" && (
        <g filter={`url(#${id}-sh)`}>
          {/* blister strip peeking out behind the box */}
          <g transform="rotate(-12 170 80)">
            <rect x="140" y="44" width="62" height="96" rx="6" fill={`url(#${id}-metal)`} />
            {[0, 1, 2, 3].map((r) => [0, 1].map((col) => (
              <ellipse key={`${r}${col}`} cx={157 + col * 28} cy={60 + r * 22} rx="9" ry="7" fill="#fff" stroke="#c9d0d5" />
            )))}
          </g>
          {/* carton: top, side, front */}
          <path d="M44 58 L58 44 L176 44 L162 58 Z" fill={soft} stroke="#d5ddd9" />
          <path d="M162 58 L176 44 L176 158 L162 172 Z" fill={c} opacity="0.85" />
          <rect x="44" y="58" width="118" height="114" fill="#fff" stroke="#dfe5e2" />
          <rect x="44" y="58" width="118" height="22" fill={c} />
          <text x="52" y="73" fontSize="9" fontWeight="800" fill="#fff" letterSpacing="1.5" fontFamily="Arial,sans-serif">E-PHARMA</text>
          <path d="M44 150 Q103 132 162 150 L162 172 L44 172 Z" fill={c} opacity="0.9" />
          <Label x={44} y={104} w={118} title={title} sub={strength} color={c} />
          <text x="103" y="140" textAnchor="middle" fontSize="8.5" fill="#5b6b67" fontFamily="Arial,sans-serif">{boxLabel(name)}</text>
          <rect x="44" y="58" width="30" height="114" fill={`url(#${id}-shine)`} opacity="0.5" />
        </g>
      )}

      {form === "jar" && (
        <g filter={`url(#${id}-sh)`}>
          <rect x="78" y="34" width="84" height="26" rx="5" fill={c} />
          {[0, 1, 2, 3, 4, 5, 6].map((i) => <rect key={i} x={82 + i * 11} y="36" width="4" height="22" fill="#000" opacity="0.08" />)}
          <rect x="70" y="58" width="100" height="114" rx="16" fill="#fff" stroke="#dfe5e2" />
          <rect x="70" y="80" width="100" height="70" fill={soft} />
          <rect x="70" y="80" width="100" height="6" fill={c} />
          <Label x={70} y={108} w={100} title={title} sub={strength} color={c} size={14} />
          <text x="120" y="142" textAnchor="middle" fontSize="8" fill="#5b6b67" fontFamily="Arial,sans-serif">{FORM_LABEL.jar}</text>
          <rect x="76" y="62" width="16" height="104" rx="8" fill={`url(#${id}-shine)`} opacity="0.7" />
        </g>
      )}

      {form === "bottle" && (
        <g filter={`url(#${id}-sh)`}>
          <rect x="100" y="22" width="40" height="22" rx="4" fill="#f4f6f5" stroke="#cfd6d3" />
          <rect x="106" y="44" width="28" height="12" fill={`url(#${id}-glass)`} />
          <path d="M106 56 Q84 62 84 82 L84 164 Q84 174 94 174 L146 174 Q156 174 156 164 L156 82 Q156 62 134 56 Z" fill={`url(#${id}-glass)`} />
          <rect x="88" y="92" width="64" height="66" rx="4" fill="#fff" />
          <rect x="88" y="92" width="64" height="12" fill={c} />
          <Label x={88} y={124} w={64} title={title} sub={strength} color={c} size={11} />
          <rect x="92" y="66" width="10" height="100" rx="5" fill="#fff" opacity="0.18" />
          {/* measuring cup */}
          <path d="M160 140 L188 140 L184 174 L164 174 Z" fill="#fff" opacity="0.85" stroke="#cfd6d3" />
          <line x1="166" y1="152" x2="182" y2="152" stroke="#cfd6d3" />
          <line x1="167" y1="162" x2="181" y2="162" stroke="#cfd6d3" />
        </g>
      )}

      {form === "spray" && (
        <g filter={`url(#${id}-sh)`}>
          <path d="M112 16 Q120 8 128 16 L130 48 L110 48 Z" fill="#f4f6f5" stroke="#cfd6d3" />
          <rect x="100" y="48" width="40" height="14" rx="4" fill={c} />
          <rect x="88" y="62" width="64" height="112" rx="14" fill="#fff" stroke="#dfe5e2" />
          <rect x="88" y="84" width="64" height="70" fill={soft} />
          <Label x={88} y={112} w={64} title={title} sub={strength} color={c} size={11} />
          <text x="120" y="146" textAnchor="middle" fontSize="7.5" fill="#5b6b67" fontFamily="Arial,sans-serif">Nasal spray</text>
          <rect x="94" y="66" width="10" height="104" rx="5" fill={`url(#${id}-shine)`} opacity="0.8" />
        </g>
      )}

      {form === "tube" && (
        <g filter={`url(#${id}-sh)`} transform="rotate(-14 120 110)">
          <rect x="44" y="92" width="22" height="34" rx="4" fill={c} />
          <path d="M66 88 L82 80 L196 80 L196 138 L82 138 L66 130 Z" fill="#fff" stroke="#dfe5e2" />
          <rect x="186" y="78" width="12" height="62" fill={`url(#${id}-metal)`} />
          <rect x="82" y="80" width="104" height="10" fill={c} />
          <Label x={86} y={110} w={96} title={title} sub={strength} color={c} size={12} />
          <path d="M82 84 L186 84" stroke="#fff" strokeWidth="6" opacity="0.5" />
        </g>
      )}

      {form === "fizz" && (
        <g filter={`url(#${id}-sh)`}>
          <rect x="104" y="20" width="32" height="18" rx="4" fill={c} />
          <rect x="98" y="38" width="44" height="136" rx="6" fill={`url(#${id}-metal)`} />
          <rect x="98" y="62" width="44" height="88" fill={soft} />
          <rect x="98" y="62" width="44" height="8" fill={c} />
          <text x="120" y="108" textAnchor="middle" fontSize="10" fontWeight="800" fill="#13302a"
            fontFamily="'Plus Jakarta Sans',Arial,sans-serif" transform="rotate(-90 120 108)">{title}</text>
          <text x="134" y="108" textAnchor="middle" fontSize="7" fontWeight="700" fill={c}
            fontFamily="Arial,sans-serif" transform="rotate(-90 134 108)">{strength}</text>
          {/* one tablet lying in front */}
          <ellipse cx="166" cy="166" rx="18" ry="7" fill="#fff" stroke="#d6dcd9" />
          <ellipse cx="166" cy="164" rx="18" ry="7" fill="#fafcfb" stroke="#d6dcd9" />
        </g>
      )}

      {rx && (
        <g>
          <rect x="10" y="10" width="34" height="20" rx="5" fill="#e23b41" />
          <text x="27" y="24" textAnchor="middle" fontSize="11" fontWeight="800" fill="#fff" fontFamily="Arial,sans-serif">Rx</text>
        </g>
      )}
    </svg>
  );
}
