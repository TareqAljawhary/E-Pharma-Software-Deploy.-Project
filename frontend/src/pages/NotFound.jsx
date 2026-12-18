import { Link } from "react-router-dom";
import { t } from "../i18n";

export default function NotFound() {
  return <div className="empty"><h1>{t("Page not found")}</h1><Link to="/">{t("Back to medicines")}</Link></div>;
}
