import { deliveryWindow } from "../format";
import { TruckIcon } from "./Icons";
import { explainDelivery, t } from "../i18n";

// Shows "Expected delivery: Thu 3 Dec - Mon 7 Dec" with the explanation underneath.
export default function DeliveryEstimate({ estimate, label, compact = false }) {
  if (!estimate) return null;
  if (compact) return <span>{deliveryWindow(estimate)}</span>;
  return (
    <div className="delivery-box">
      <span className="truck"><TruckIcon size={22} /></span>
      <div>
        <div><span className="muted">{label || t("Expected delivery")}:</span> <strong>{deliveryWindow(estimate)}</strong></div>
        <div className="muted small-text">{explainDelivery(estimate.explanation)}</div>
      </div>
    </div>
  );
}
