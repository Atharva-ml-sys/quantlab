/** Share of candles spent holding a position, or null if there were no trades. */
export function timeInMarketPct(trades, equityCurve) {
  if (!trades?.length || !equityCurve?.length) return null;
  const indexByDate = new Map(equityCurve.map((p, i) => [p.date, i]));
  const lastIndex = equityCurve.length - 1;

  let daysInMarket = 0;
  let entryIndex = null;
  for (const t of trades) {
    const idx = indexByDate.get(t.date);
    if (idx === undefined) continue;
    if (t.side === "buy") {
      entryIndex = idx;
    } else if (t.side === "sell" && entryIndex !== null) {
      daysInMarket += idx - entryIndex;
      entryIndex = null;
    }
  }
  if (entryIndex !== null) daysInMarket += lastIndex - entryIndex;

  return (daysInMarket / lastIndex) * 100;
}
