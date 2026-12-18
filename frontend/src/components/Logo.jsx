import { t } from "../i18n";
// E-Pharma logo, redrawn as a vector from the team's logo design:
// a green and blue medical cross with circuit lines, an "e" with a heartbeat line,
// and the word mark with a blue-to-green gradient.

export function LogoMark({ size = 44 }) {
  const plus = "M42 12 H78 V42 H108 V78 H78 V108 H42 V78 H12 V42 H42 Z";
  return (
    <svg width={size} height={size} viewBox="0 0 120 120" aria-hidden="true">
      <defs>
        <linearGradient id="lg-green" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#7cc242" /><stop offset="1" stopColor="#3f9b35" /></linearGradient>
        <linearGradient id="lg-blue" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#1f6fc4" /><stop offset="1" stopColor="#0c3f86" /></linearGradient>
        <linearGradient id="lg-e" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#1f6fc4" /><stop offset="1" stopColor="#0c3f86" /></linearGradient>
        <clipPath id="lg-left"><rect x="0" y="0" width="60" height="120" /></clipPath>
        <clipPath id="lg-right"><rect x="60" y="0" width="60" height="120" /></clipPath>
      </defs>
      {/* circuit lines */}
      <g strokeWidth="2" fill="none" strokeLinecap="round">
        <g stroke="#5aae3a">
          <path d="M30 42 V32 H20" /><path d="M24 42 V36 H10" /><path d="M30 78 V88 H20" /><path d="M24 78 V84 H10" />
        </g>
        <g stroke="#1c63b4">
          <path d="M90 42 V32 H100" /><path d="M96 42 V36 H110" /><path d="M90 78 V88 H100" /><path d="M96 78 V84 H110" />
        </g>
      </g>
      <g><circle cx="20" cy="32" r="2.6" fill="#5aae3a" /><circle cx="10" cy="36" r="2.6" fill="#5aae3a" />
        <circle cx="20" cy="88" r="2.6" fill="#5aae3a" /><circle cx="10" cy="84" r="2.6" fill="#5aae3a" />
        <circle cx="100" cy="32" r="2.6" fill="#1c63b4" /><circle cx="110" cy="36" r="2.6" fill="#1c63b4" />
        <circle cx="100" cy="88" r="2.6" fill="#1c63b4" /><circle cx="110" cy="84" r="2.6" fill="#1c63b4" /></g>
      {/* the cross: white inside, green left half, blue right half */}
      <path d={plus} fill="#fff" />
      <path d={plus} fill="none" stroke="url(#lg-green)" strokeWidth="9" strokeLinejoin="round" clipPath="url(#lg-left)" />
      <path d={plus} fill="none" stroke="url(#lg-blue)" strokeWidth="9" strokeLinejoin="round" clipPath="url(#lg-right)" />
      {/* signal arcs */}
      <g fill="none" stroke="#3f9b35" strokeWidth="2.6" strokeLinecap="round">
        <path d="M58 40 a6 6 0 0 1 6 6" /><path d="M58 34 a12 12 0 0 1 12 12" />
      </g>
      {/* the "e" */}
      <text x="24" y="82" fontSize="58" fontWeight="700" fontStyle="italic" fontFamily="Georgia, 'Times New Roman', serif" fill="url(#lg-e)">e</text>
      {/* heartbeat line */}
      <polyline points="58,66 66,66 70,56 75,76 80,58 84,66 104,66" fill="none" stroke="#3f9b35" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" />
      <circle cx="106" cy="66" r="3.6" fill="#7cc242" />
    </svg>
  );
}

export default function Logo({ size = 44, light = false, tagline = true }) {
  return (
    <span className={`logo ${light ? "light" : ""}`}>
      <LogoMark size={size} />
      <span className="logo-text">
        <span className="logo-word">E-Pharma</span>
        {tagline && <span className="logo-tag">{t("Your online healthcare partner")}</span>}
      </span>
    </span>
  );
}
