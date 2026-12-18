import { useState } from "react";
import { t } from "../i18n";

// A password box with a Show / Hide button.
export default function PasswordInput(props) {
  const [show, setShow] = useState(false);
  return (
    <span className="password-box">
      <input {...props} type={show ? "text" : "password"} />
      <button type="button" className="show-pw" onClick={() => setShow((s) => !s)} aria-label={show ? t("Hide password") : t("Show password")}>
        {show ? t("Hide") : t("Show")}
      </button>
    </span>
  );
}
