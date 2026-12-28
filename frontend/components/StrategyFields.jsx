"use client";

import Dropdown from "./Dropdown";

/**
 * Strategy picker plus one number input per parameter of the selected
 * strategy, as described by /api/strategies. Renders bare fields (no wrapper)
 * so the parent's row layout — the backtest command bar or the paper create
 * panel — decides how they sit.
 */
export default function StrategyFields({
  strategies,
  strategyKey,
  onStrategyChange,
  strategy,
  params,
  onParamChange,
  disabled,
}) {
  return (
    <>
      <Dropdown
        label="STRAT"
        value={strategyKey}
        options={strategies}
        onChange={onStrategyChange}
        getKey={(o) => o.key}
        getLabel={(o) => o.name}
        disabled={disabled}
      />
      {strategy?.parameters?.map((p) => (
        <label className="field" key={p.key} title={p.label}>
          <span className="label">{p.label.split(" ")[0]}</span>
          <input
            type="number"
            min={p.min_value}
            max={p.max_value}
            value={params[p.key] ?? p.default}
            disabled={disabled}
            onChange={(e) => onParamChange(p.key, Number(e.target.value))}
          />
        </label>
      ))}
    </>
  );
}
