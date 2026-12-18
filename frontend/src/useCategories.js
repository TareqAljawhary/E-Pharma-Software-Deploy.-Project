import { useEffect, useState } from "react";
import { listCategories } from "./api";

let cache = null;

// Categories are used on many pages (header, cards, filters); load them once.
export default function useCategories() {
  const [cats, setCats] = useState(cache || []);
  useEffect(() => {
    if (cache) return;
    listCategories().then((c) => { cache = c; setCats(c); }).catch(() => {});
  }, []);
  const nameOf = (id) => cats.find((c) => c.id === id)?.name || "";
  return { categories: cats, nameOf };
}
