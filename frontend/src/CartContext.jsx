import { createContext, useContext, useEffect, useState } from "react";

// The cart lives in the browser (the backend only sees it at checkout).
const CartContext = createContext(null);
const KEY = "epharma_cart";

function load() {
  try {
    return JSON.parse(localStorage.getItem(KEY)) || [];
  } catch {
    return [];
  }
}

export function CartProvider({ children }) {
  // each item: { product: {...}, quantity }
  const [items, setItems] = useState(load);

  useEffect(() => {
    try {
      localStorage.setItem(KEY, JSON.stringify(items));
    } catch {
      /* ignore */
    }
  }, [items]);

  const add = (product, quantity = 1) => {
    // Tell the header to show a short "Added to cart" message.
    window.dispatchEvent(new CustomEvent("epharma:added", { detail: product.name }));
    setItems((prev) => {
      const found = prev.find((i) => i.product.id === product.id);
      if (found) {
        return prev.map((i) =>
          i.product.id === product.id ? { ...i, quantity: Math.min(i.quantity + quantity, 100) } : i
        );
      }
      return [...prev, { product, quantity }];
    });
  };

  const setQuantity = (productId, quantity) =>
    setItems((prev) =>
      prev.map((i) => (i.product.id === productId ? { ...i, quantity: Math.max(1, Math.min(quantity, 100)) } : i))
    );

  const remove = (productId) => setItems((prev) => prev.filter((i) => i.product.id !== productId));
  const clear = () => setItems([]);

  const count = items.reduce((n, i) => n + i.quantity, 0);
  const total = items.reduce((sum, i) => sum + Number(i.product.price) * i.quantity, 0);
  const needsPrescription = items.some((i) => i.product.is_controlled);

  return (
    <CartContext.Provider value={{ items, add, setQuantity, remove, clear, count, total, needsPrescription }}>
      {children}
    </CartContext.Provider>
  );
}

export const useCart = () => useContext(CartContext);
