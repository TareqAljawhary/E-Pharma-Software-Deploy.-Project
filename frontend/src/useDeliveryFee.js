import { useEffect, useState } from "react";
import { deliveryFee } from "./api";

// Default until the backend answers (same as the backend's default). The admin can change both in the panel.
let cache = null;
const FALLBACK = { fee: 49.9, free_over: 500 };

// The delivery fee and the cart amount from which delivery is free: { fee, free_over } as numbers.
export default function useDeliveryFee() {
  const [value, setValue] = useState(cache || FALLBACK);
  useEffect(() => {
    if (cache) return;
    deliveryFee().then((d) => { cache = { fee: Number(d.fee), free_over: Number(d.free_over) }; setValue(cache); }).catch(() => {});
  }, []);
  return value;
}
