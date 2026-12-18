// Small line icons (stroke uses the current text colour).
const base = { width: 20, height: 20, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
  strokeWidth: 2, strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": true };
const I = (paths) => function Icon({ size = 20, ...p }) {
  return <svg aria-hidden="true" {...base} width={size} height={size} {...p}>{paths}</svg>;
};

export const SearchIcon = I(<><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></>);
export const CartIcon = I(<><circle cx="9" cy="20" r="1.4" /><circle cx="18" cy="20" r="1.4" /><path d="M2 3h3l2.6 12.2a2 2 0 0 0 2 1.6h8.2a2 2 0 0 0 2-1.5L22 8H6" /></>);
export const UserIcon = I(<><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></>);
export const TruckIcon = I(<><path d="M1 4h13v12H1z" /><path d="M14 9h4l4 4v3h-8z" /><circle cx="5.5" cy="18.5" r="2" /><circle cx="17.5" cy="18.5" r="2" /></>);
export const ShieldIcon = I(<><path d="M12 2 4 5v6c0 5 3.4 9.4 8 11 4.6-1.6 8-6 8-11V5z" /><path d="m9 12 2 2 4-4" /></>);
export const ChatIcon = I(<><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" /><path d="M8 9h8M8 13h5" /></>);
export const BoxIcon = I(<><path d="M21 8 12 3 3 8v8l9 5 9-5z" /><path d="m3 8 9 5 9-5M12 13v8" /></>);
export const ClockIcon = I(<><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>);
export const LockIcon = I(<><rect x="4" y="11" width="16" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" /></>);
export const PillIcon = I(<><rect x="2" y="8" width="20" height="8" rx="4" transform="rotate(-45 12 12)" /><path d="m8.5 8.5 7 7" /></>);
export const LogoutIcon = I(<><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><path d="m16 17 5-5-5-5M21 12H9" /></>);
export const CheckIcon = I(<path d="m5 12 5 5L20 7" />);
export const RxIcon = I(<><path d="M6 20V4h6a4 4 0 0 1 0 8H6" /><path d="m11 12 8 8M19 13l-6 6" /></>);
export const ArrowIcon = I(<path d="M5 12h14M13 6l6 6-6 6" />);
export const MailIcon = I(<><rect x="3" y="5" width="18" height="14" rx="2" /><path d="m3 7 9 6 9-6" /></>);
export const StoreIcon = I(<><path d="M4 21V9M20 21V9M2 21h20" /><path d="M3 9l1.5-5h15L21 9a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0" /><path d="M10 21v-5h4v5" /></>);
