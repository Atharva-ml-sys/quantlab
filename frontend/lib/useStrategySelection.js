import { useCallback, useMemo, useState } from "react";

function defaultsFor(strategy) {
  const out = {};
  strategy?.parameters?.forEach((p) => (out[p.key] = p.default));
  return out;
}

/**
 * The selected strategy and its parameter values, driven by the strategy list
 * from /api/strategies. Switching strategy resets params to that strategy's
 * defaults; `params` always has every parameter filled in, so it can be sent
 * to the API as-is.
 */
export function useStrategySelection(strategies, defaultKey = "sma_crossover") {
  const [strategyKey, setStrategyKey] = useState(defaultKey);
  const [overrides, setOverrides] = useState({});

  const strategy = strategies.find((s) => s.key === strategyKey);

  const changeStrategy = useCallback((key) => {
    setStrategyKey(key);
    setOverrides({});
  }, []);

  const changeParam = useCallback((key, value) => {
    setOverrides((prev) => ({ ...prev, [key]: value }));
  }, []);

  const params = useMemo(() => ({ ...defaultsFor(strategy), ...overrides }), [strategy, overrides]);

  return { strategyKey, strategy, params, changeStrategy, changeParam };
}

/** Human-readable name for a strategy key, falling back to the key itself. */
export function strategyName(strategies, key) {
  return strategies?.find((s) => s.key === key)?.name || key;
}
