"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, Search, CloudDownload } from "lucide-react";
import { normalizeTicker, isKnownSymbol } from "@/lib/symbols";

/**
 * Symbol combobox. Looks like the other command-bar fields; opening it shows
 * a search box that filters the loaded symbols by ticker or name, and offers
 * any other ticker as a free entry ("TRENT" -> fetch TRENT.NS). The backend
 * fetches unknown symbols on first use, so a free entry just works.
 */
export default function SymbolPicker({ value, symbols, onChange, disabled }) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const ref = useRef(null);
  const inputRef = useRef(null);
  const listRef = useRef(null);

  useEffect(() => {
    function onClick(e) {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    }
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  const options = useMemo(() => {
    const q = query.trim().toUpperCase();
    const typed = normalizeTicker(query);

    // Loaded symbols matching the query: exact, then prefix, then substring.
    const rank = (s) =>
      s.ticker === typed ? 0 : s.ticker.startsWith(q) ? 1 : 2;
    const matches = q
      ? symbols
          .filter((s) => s.ticker.includes(q) || (s.name || "").toUpperCase().includes(q))
          .sort((a, b) => rank(a) - rank(b) || a.ticker.localeCompare(b.ticker))
      : symbols;

    const out = matches.map((s) => ({ ticker: s.ticker, name: s.name, isNew: false }));
    // Offer the typed ticker itself when it isn't loaded yet.
    if (typed && !isKnownSymbol(symbols, typed)) {
      const entry = { ticker: typed, name: null, isNew: true };
      // First if nothing else matches, otherwise after the loaded matches.
      if (out.length === 0) out.unshift(entry);
      else out.push(entry);
    }
    return out;
  }, [query, symbols]);

  // Keep the highlighted option in range and in view.
  const activeIdx = Math.min(active, Math.max(options.length - 1, 0));
  useEffect(() => {
    listRef.current?.children[activeIdx]?.scrollIntoView({ block: "nearest" });
  }, [activeIdx]);

  function choose(ticker) {
    onChange(ticker);
    setOpen(false);
    setQuery("");
    setActive(0);
  }

  function onKeyDown(e) {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActive((i) => Math.min(i + 1, options.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((i) => Math.max(i - 1, 0));
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (options[activeIdx]) choose(options[activeIdx].ticker);
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  }

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        disabled={disabled}
        onClick={() => setOpen((v) => !v)}
        className="field"
        title="Pick a loaded symbol or type any NSE ticker"
      >
        <span className="label">SYM</span>
        <span className="truncate max-w-[150px]">{value || "—"}</span>
        <ChevronDown size={12} className="chev" strokeWidth={2.5} />
      </button>

      {open && (
        <div className="symbol-menu menu-pop absolute top-[calc(100%+6px)] left-0 w-[300px] z-50 rounded-[3px] border border-border-hi bg-bg-elevated shadow-[0_6px_16px_rgba(0,0,0,0.4)] animate-[fadeUp_0.15s_ease_both]">
          <div className="symbol-search">
            <Search size={12} className="text-text-dim shrink-0" strokeWidth={2.5} />
            <input
              ref={inputRef}
              value={query}
              placeholder="Search or type a ticker…"
              spellCheck={false}
              autoComplete="off"
              onChange={(e) => {
                setQuery(e.target.value);
                setActive(0);
              }}
              onKeyDown={onKeyDown}
            />
          </div>

          <div className="max-h-[280px] overflow-y-auto py-1.5" ref={listRef}>
            {options.length === 0 ? (
              <div className="px-3 py-2 text-[11px] text-text-dim">No symbols loaded.</div>
            ) : (
              options.map((o, i) => (
                <button
                  key={`${o.isNew ? "new" : "sym"}-${o.ticker}`}
                  type="button"
                  onMouseEnter={() => setActive(i)}
                  onClick={() => choose(o.ticker)}
                  className={`w-full text-left px-3 py-2 text-[12px] font-mono flex items-center gap-2 transition-colors ${
                    i === activeIdx ? "bg-white/[0.04]" : ""
                  } ${o.ticker === value ? "text-teal" : "text-text-hi"}`}
                >
                  {o.isNew && <CloudDownload size={12} className="text-teal shrink-0" strokeWidth={2.5} />}
                  <span className="shrink-0">{o.ticker}</span>
                  <span className="truncate text-[10px] text-text-dim font-sans">
                    {o.isNew ? "fetch history on first run" : o.name}
                  </span>
                </button>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
