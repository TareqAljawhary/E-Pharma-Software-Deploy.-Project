import { useEffect, useState } from "react";
import { listProducts } from "./api";

// Orders only store product ids, so we load the catalogue once to show names and pictures.
// Returns name(id); name.product(id) gives the whole product (or a stub).
export default function useProductNames() {
  const [byId, setById] = useState({});
  useEffect(() => {
    listProducts({ limit: 100 })
      .then((list) => setById(Object.fromEntries(list.map((p) => [p.id, p]))))
      .catch(() => {});
  }, []);
  const name = (id) => byId[id]?.name || `Product #${id}`;
  name.product = (id) => byId[id] || { id, name: name(id) };
  return name;
}
