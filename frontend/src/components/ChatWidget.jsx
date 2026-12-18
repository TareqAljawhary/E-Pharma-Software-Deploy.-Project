import { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { assistantStatus, chatAssistant, imageSrc } from "../api";
import { useAuth } from "../AuthContext";
import { money } from "../format";
import { ChatIcon } from "./Icons";
import { ErrorBox } from "./ui";
import { t } from "../i18n";

// The "Ask our AI pharmacist" chat bubble in the bottom-right corner of every shop page.
// It answers general health and medicine questions and can suggest medicines we sell.
const SUGGESTIONS = [
  "I have a headache, what can I take?",
  "What helps with hay fever?",
  "Can I take ibuprofen and paracetamol together?",
  "How does ordering a prescription medicine work?",
];
const HISTORY_TURNS = 4;
const KEY = "epharma_chat";

export default function ChatWidget() {
  const { user, loading } = useAuth();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState(() => {
    try { return JSON.parse(sessionStorage.getItem(KEY)) || []; } catch { return []; }
  });
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [mode, setMode] = useState(null);
  const listRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => { assistantStatus().then((s) => setMode(s.mode)).catch(() => {}); }, []);
  // Keep the chat while moving between pages (forgotten when the browser tab closes).
  useEffect(() => { try { sessionStorage.setItem(KEY, JSON.stringify(messages.slice(-20))); } catch { /* ignore */ } }, [messages]);
  // Logging out clears the chat (but not the short moment while a refreshed page checks the login).
  useEffect(() => { if (!loading && !user) setMessages([]); }, [user, loading]);
  useEffect(() => { const el = listRef.current; if (el) el.scrollTop = el.scrollHeight; }, [messages, busy, open]);
  useEffect(() => { if (open) inputRef.current?.focus(); }, [open]);
  useEffect(() => {
    const onKey = (e) => { if (e.key === "Escape") setOpen(false); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  // Product pages have their own assistant for that medicine, and staff pages don't need one.
  const hidden = location.pathname.startsWith("/products/") || (user && user.role !== "customer");
  if (hidden) return null;

  const send = async (raw) => {
    const q = raw.trim();
    if (q.length < 2 || busy) return;
    setText(""); setError(null);
    const history = [];
    messages.forEach((m, i) => {
      const next = messages[i + 1];
      if (m.from === "user" && next && next.from === "bot") history.push({ question: m.text, answer: next.answer });
    });
    setMessages((m) => [...m, { from: "user", text: q }]);
    setBusy(true);
    try {
      const reply = await chatAssistant(q, history.slice(-HISTORY_TURNS));
      setMessages((m) => [...m, { from: "bot", ...reply }]);
    } catch (e) { setError(e); } finally { setBusy(false); }
  };

  return (
    <>
      {open && (
        <section className="chat-widget" role="dialog" aria-label={t("AI pharmacist chat")}>
          <header className="chat-widget-head">
            <div>
              <strong>{t("Ask our AI pharmacist")}</strong>
              <small>{mode === "offline" ? t("Offline mode: finds medicines by keyword") : t("Medicines, symptoms, how the shop works")}</small>
            </div>
            {messages.length > 0 && <button className="link-btn" onClick={() => { setMessages([]); setError(null); }}>{t("New chat")}</button>}
            <button className="icon-btn" onClick={() => setOpen(false)} aria-label={t("Close chat")}>✕</button>
          </header>

          {!user ? (
            <div className="chat-widget-body empty">
              <p>{t("Hi! I can answer questions about medicines and help you find the right product.")}</p>
              <p><Link to="/login" onClick={() => setOpen(false)}>{t("Log in")}</Link> {t("or")} <Link to="/register" onClick={() => setOpen(false)}>{t("create a free account")}</Link> {t("to start chatting.")}</p>
            </div>
          ) : (
            <>
              <div className="chat-widget-body" ref={listRef} aria-live="polite">
                {messages.length === 0 && (
                  <>
                    <div className="bubble bot"><p>{t("Hi {name}! What can I help you with today?", { name: user.full_name.split(" ")[0] })}</p></div>
                    <div className="suggestions left">
                      {SUGGESTIONS.map((s) => <button key={s} className="chip" onClick={() => send(t(s))}>{t(s)}</button>)}
                    </div>
                  </>
                )}
                {messages.map((m, i) => m.from === "user" ? (
                  <div key={i} className="bubble user">{m.text}</div>
                ) : (
                  <div key={i} className={`bubble bot ${m.is_emergency ? "emergency" : ""}`}>
                    <p>{m.answer}</p>
                    {m.products?.length > 0 && (
                      <div className="chat-products">
                        {m.products.map((p) => (
                          <Link key={p.id} to={`/products/${p.id}`} className="chat-product" onClick={() => setOpen(false)}>
                            {p.image_url ? <img src={imageSrc(p.image_url)} alt="" /> : <span className="chat-product-ph" />}
                            <span className="chat-product-text">
                              <strong>{p.name}</strong>
                              <span className="muted">
                                {money(p.price)}{p.is_controlled ? t(", needs prescription") : ""}{!p.in_stock ? t(", out of stock") : ""}
                              </span>
                            </span>
                          </Link>
                        ))}
                      </div>
                    )}
                    <p className="disclaimer">{t(m.disclaimer)}</p>
                  </div>
                ))}
                {busy && <div className="bubble bot typing" aria-label={t("Writing")}><span className="dot" /><span className="dot" /><span className="dot" /></div>}
              </div>
              <ErrorBox error={error} />
              <form className="ask-row chat-widget-form" onSubmit={(e) => { e.preventDefault(); send(text); }}>
                <input ref={inputRef} value={text} onChange={(e) => setText(e.target.value)} placeholder={t("Ask anything about medicines…")}
                  maxLength={1000} aria-label={t("Your message")} />
                <button className="btn" disabled={busy || text.trim().length < 2}>{t("Send")}</button>
              </form>
            </>
          )}
        </section>
      )}
      <button className={`chat-launcher ${open ? "open" : ""}`} onClick={() => setOpen((o) => !o)}
        aria-label={open ? t("Close AI chat") : t("Open AI chat")} aria-expanded={open}>
        <ChatIcon size={22} /> <span>{open ? t("Close") : t("Ask AI")}</span>
      </button>
    </>
  );
}
