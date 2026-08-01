export function fmtPct(value, decimals = 2) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toFixed(decimals)}%`;
}

export function fmtNum(value, decimals = 2) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toFixed(decimals)}`;
}

export function fmtPlain(value, decimals = 2) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return value.toFixed(decimals);
}

export function fmtCurrency(value, decimals = 0) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return `₹${value.toLocaleString("en-IN", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })}`;
}

export function fmtDateRange(start, end) {
  if (!start || !end) return "";
  const y1 = new Date(start).getFullYear();
  const y2 = new Date(end).getFullYear();
  return y1 === y2 ? `${y1}` : `${y1}–${String(y2).slice(2)}`;
}

export function signClass(value) {
  if (value === null || value === undefined || Number.isNaN(value)) return "";
  return value > 0 ? "pos" : value < 0 ? "neg" : "";
}
