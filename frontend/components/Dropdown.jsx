"use client";

import { useEffect, useRef, useState } from "react";
import { ChevronDown } from "lucide-react";

export default function Dropdown({ label, value, options, onChange, getKey, getLabel, disabled }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    function onClick(e) {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    }
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  const current = options.find((o) => getKey(o) === value);

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        disabled={disabled}
        onClick={() => setOpen((v) => !v)}
        className="field"
      >
        <span className="label">{label}</span>
        <span className="truncate max-w-[150px]">{current ? getLabel(current) : "—"}</span>
        <ChevronDown size={12} className="chev" strokeWidth={2.5} />
      </button>
      {open && (
        <div className="menu-pop absolute top-[calc(100%+6px)] left-0 min-w-[210px] z-50 py-1.5 rounded-[3px] border border-border-hi bg-bg-elevated shadow-[0_6px_16px_rgba(0,0,0,0.4)] animate-[fadeUp_0.15s_ease_both]">
          {options.map((o) => (
            <button
              key={getKey(o)}
              type="button"
              onClick={() => {
                onChange(getKey(o));
                setOpen(false);
              }}
              className={`w-full text-left px-3 py-2 text-[12px] font-mono transition-colors ${
                getKey(o) === value
                  ? "text-teal bg-teal/[0.06]"
                  : "text-text-hi hover:bg-white/[0.03]"
              }`}
            >
              {getLabel(o)}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
