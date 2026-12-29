"use client";

import { useEffect, useRef, useState } from "react";
import { ChevronDown, Download } from "lucide-react";
import { downloadCsv, downloadPdf } from "@/lib/export";

/** Export dropdown; disabled until `result` holds a finished backtest. */
export default function ExportMenu({ result, validation, validationLoading, validationError }) {
  const [open, setOpen] = useState(false);
  const [error, setError] = useState(null);
  const ref = useRef(null);

  useEffect(() => {
    if (!open) return;
    function onMouseDown(e) {
      if (!ref.current?.contains(e.target)) setOpen(false);
    }
    function onKeyDown(e) {
      if (e.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", onMouseDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onMouseDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  async function run(exportFn) {
    setError(null);
    try {
      await exportFn();
      setOpen(false);
    } catch (e) {
      console.error(e);
      setError("Export failed. Please try again.");
    }
  }

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        className="export-btn"
        disabled={!result}
        title={result ? undefined : "Run a backtest first"}
        aria-expanded={open && !!result}
        onClick={() => {
          setError(null);
          setOpen((v) => !v);
        }}
      >
        <Download size={12} strokeWidth={2.5} />
        Export
        <ChevronDown size={12} strokeWidth={2.5} />
      </button>
      {open && result && (
        <div className="menu-pop absolute top-[calc(100%+6px)] right-0 min-w-[210px] z-50 py-1.5 rounded-[3px] border border-border-hi bg-bg-elevated shadow-[0_6px_16px_rgba(0,0,0,0.4)] animate-[fadeUp_0.15s_ease_both]">
          <button type="button" className="export-item" onClick={() => run(() => downloadCsv(result))}>
            Download CSV
            <span className="sub">equity curve + benchmark</span>
          </button>
          {/* The report includes the verdict, so wait for validation to settle. */}
          <button
            type="button"
            className="export-item"
            disabled={validationLoading}
            onClick={() => run(() => downloadPdf(result, validation, validationError))}
          >
            Download PDF
            <span className="sub">{validationLoading ? "waiting for validation…" : "one-page report"}</span>
          </button>
          {error && (
            <div className="export-error" role="alert">
              {error}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
