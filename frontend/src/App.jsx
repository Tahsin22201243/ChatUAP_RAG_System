import { useEffect, useRef, useState } from "react";

// Empty in local dev (Vite proxies /api to Django). On Vercel set VITE_API_URL
// to the backend project's URL, e.g. https://chatuap-api.vercel.app
const API = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

const WELCOME =
  "Hi! I'm ChatUap. Ask me about UAP courses, exams, attendance, grading, hostel or student life. " +
  "You can write in English, Bangla or Banglish.";

// Same five themes as cse.uap-bd.edu (colour values are in App.css)
const THEMES = [
  { id: "daylight", label: "Daylight Blue" },
  { id: "ocean", label: "Durjoy's Ocean Blue" },
  { id: "lavender", label: "Soft Lavender" },
  { id: "midnight", label: "UAP Midnight Lavender" },
  { id: "mono", label: "Boring Monochrome" },
];

// Logo: looks for /logo.png in frontend/public first (optional, add your own copy),
// then falls back to the logo hosted on the UAP CSE site, then to a text badge.
const LOGO_LIGHT = ["/logo.png", "https://cse.uap-bd.edu/static/images/logo.png"];
const LOGO_DARK = [
  "/logo-dark.png",
  "https://cse.uap-bd.edu/static/images/dark%20theme%20logo.png",
];

function Logo({ dark, className }) {
  const sources = dark ? LOGO_DARK : LOGO_LIGHT;
  const [idx, setIdx] = useState(0);
  useEffect(() => setIdx(0), [dark]);
  if (idx >= sources.length) return <span className="logo-badge">UAP</span>;
  return (
    <img
      className={className}
      src={sources[idx]}
      alt="University of Asia Pacific logo"
      onError={() => setIdx((i) => i + 1)}
    />
  );
}

const UTILITY_LINKS = [
  ["Apply Now", "https://admission.uap-bd.edu/Admission/Home.aspx"],
  ["UAP Website", "https://uap-bd.edu/"],
  ["Student Portal", "https://ucam.uap-bd.edu/"],
  ["Faculty Portal", "https://ucam.uap-bd.edu/"],
  ["Alumni Portal", "https://www.cseaa.uap-bd.edu/"],
];

function readTheme() {
  try {
    const saved = localStorage.getItem("chatuap-theme");
    if (THEMES.some((t) => t.id === saved)) return saved;
  } catch (e) {
    /* storage unavailable: use default */
  }
  return "daylight";
}

export default function App() {
  const [messages, setMessages] = useState([
    { id: 0, role: "bot", text: WELCOME },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const [theme, setTheme] = useState(readTheme);
  const endRef = useRef(null);
  const nextId = useRef(1);

  // Apply + remember the theme
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("chatuap-theme", theme);
    } catch (e) {
      /* ignore */
    }
  }, [theme]);

  // Example questions for the welcome screen
  useEffect(() => {
    fetch(`${API}/api/suggestions/`)
      .then((r) => r.json())
      .then((d) => setSuggestions(d.questions || []))
      .catch(() => {});
  }, []);

  // Keep the newest message in view
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, loading]);

  const addMessage = (msg) =>
    setMessages((prev) => [...prev, { id: nextId.current++, ...msg }]);

  async function send(text) {
    const question = text.trim();
    if (!question || loading) return;

    addMessage({ role: "user", text: question });
    setInput("");
    setLoading(true);

    try {
      const res = await fetch(`${API}/api/chat/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: question }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Server error");

      addMessage({
        role: "bot",
        text: data.answer,
        found: data.found,
        matched: data.matched_question,
        score: data.score,
        links: data.links || [],
      });
    } catch (err) {
      addMessage({
        role: "bot",
        error: true,
        text: "Could not reach the server. Please try again in a moment.",
      });
    } finally {
      setLoading(false);
    }
  }

  const handleSubmit = (e) => {
    e.preventDefault();
    send(input);
  };

  return (
    <div className="page">
      {/* top utility bar, like cse.uap-bd.edu */}
      <div className="utility">
        <div className="utility-inner">
          <span className="utility-title">University of Asia Pacific</span>
          <nav>
            {UTILITY_LINKS.map(([label, url]) => (
              <a key={label} href={url} target="_blank" rel="noopener noreferrer">
                {label}
              </a>
            ))}
          </nav>
        </div>
      </div>

      <header className="navbar">
        <div className="navbar-inner">
          <a className="brand" href="https://www.uap-bd.edu/" target="_blank" rel="noopener noreferrer">
            <Logo dark={theme === "midnight"} className="brand-logo" />
            <span className="brand-name">
              Chat<span>Uap</span>
            </span>
          </a>
          <label className="theme-picker">
            <span className="sr-only">Theme</span>
            <select value={theme} onChange={(e) => setTheme(e.target.value)} aria-label="Theme">
              {THEMES.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.label}
                </option>
              ))}
            </select>
          </label>
        </div>
      </header>

      <main className="main">
        <section className="hero">
          <h1>Ask ChatUap</h1>
          <p>Your UAP student assistant · English / বাংলা / Banglish</p>
        </section>

        <section className="chatcard">
          <div className="chat" aria-live="polite">
            {messages.map((m) => (
              <div key={m.id} className={`row ${m.role}`}>
                <div
                  className={
                    "bubble " +
                    (m.role === "user" ? "user" : "bot") +
                    (m.found === false ? " notfound" : "") +
                    (m.error ? " error" : "")
                  }
                >
                  <div className="text">{m.text}</div>

                  {m.found && m.matched && (
                    <div className="meta">
                      Matched question: {m.matched} · {Math.round(m.score * 100)}% match
                    </div>
                  )}

                  {m.found === false && m.links && m.links.length > 0 && (
                    <div className="links">
                      {m.links.map((l) => (
                        <a
                          key={l.url}
                          className="linkbtn"
                          href={l.url}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          {l.label} <span aria-hidden="true">↗</span>
                        </a>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {messages.length === 1 && suggestions.length > 0 && (
              <div className="chips">
                <span className="chips-label">Try asking:</span>
                {suggestions.map((s) => (
                  <button key={s} className="chip" onClick={() => send(s)}>
                    {s}
                  </button>
                ))}
              </div>
            )}

            {loading && (
              <div className="row bot">
                <div className="bubble bot typing" aria-label="ChatUap is typing">
                  <span></span><span></span><span></span>
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>

          <form className="composer" onSubmit={handleSubmit}>
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Type your question… e.g. BIE301 e pass mark koto"
              maxLength={500}
              autoFocus
            />
            <button type="submit" disabled={loading || !input.trim()}>
              Send
            </button>
          </form>
        </section>
      </main>

      <footer className="footer">
        <div className="footer-inner">
          <div className="footer-brand">
            <Logo dark={theme === "midnight"} className="footer-logo" />
            <div>
              <strong>ChatUap</strong>
              <div>University of Asia Pacific · 74/A, Green Road, Dhaka-1205</div>
            </div>
          </div>
          <div className="footer-copy">
            <div>© 2026 H. M. Tahsin Sheikh. All rights reserved.</div>
            <div className="footer-note">
              ChatUap is an independent student project and is not an official
              service of the University of Asia Pacific.
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
