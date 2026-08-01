"use client";

export default function ViewToggle({ view, onChange }) {
  return (
    <div className="view-toggle">
      <button
        type="button"
        className={`view-toggle-item ${view === "backtest" ? "active" : ""}`}
        onClick={() => onChange("backtest")}
      >
        Backtest
      </button>
      <button
        type="button"
        className={`view-toggle-item ${view === "paper" ? "active" : ""}`}
        onClick={() => onChange("paper")}
      >
        Paper
      </button>
    </div>
  );
}
