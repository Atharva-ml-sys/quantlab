/**
 * Turn whatever the user typed into a Yahoo ticker: trim, uppercase, drop
 * spaces, and append ".NS" to a bare NSE code ("drreddy" -> "DRREDDY.NS").
 * Anything that already carries a suffix or prefix — ".NS", ".BO", "=X",
 * "^NSEI" — is left as is. Returns null for empty input.
 */
export function normalizeTicker(raw) {
  const t = (raw || "").trim().toUpperCase().replace(/\s+/g, "");
  if (!t) return null;
  if (/[.=^]/.test(t)) return t;
  return `${t}.NS`;
}

/** True if the ticker is already in the loaded symbol list. */
export function isKnownSymbol(symbols, ticker) {
  return symbols.some((s) => s.ticker === ticker);
}
