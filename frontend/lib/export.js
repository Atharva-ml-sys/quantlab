// Client-side exports of a finished backtest: equity curve CSV and PDF report.

import { fmtNum, fmtPct } from "@/lib/format";
import { timeInMarketPct } from "@/lib/trades";
import { describeDsr, verdictChecks, verdictLabel } from "@/lib/verdict";

/** e.g. "RELIANCE.NS_sma_crossover_20-50_2014-01-01_2024-12-31.csv" */
function exportFilename(result, extension) {
  const parts = [
    result.symbol,
    result.strategy,
    result.run.params.map((p) => p.value).join("-"),
    result.equity_curve[0]?.date,
    result.equity_curve.at(-1)?.date,
  ];
  // Tickers can hold characters that are awkward in filenames (^NSEI, EURUSD=X).
  const stem = parts.filter(Boolean).join("_").replace(/[^\w.-]+/g, "-");
  return `${stem}.${extension}`;
}

export function buildEquityCsv(result) {
  const benchmarkByDate = new Map(result.benchmark_curve.map((p) => [p.date, p.equity]));
  const rows = result.equity_curve.map((p) => {
    const benchmark = benchmarkByDate.get(p.date);
    return [p.date, p.equity.toFixed(2), benchmark === undefined ? "" : benchmark.toFixed(2)].join(",");
  });
  return ["date,strategy_equity,benchmark_equity", ...rows].join("\r\n") + "\r\n";
}

export function downloadCsv(result) {
  const blob = new Blob([buildEquityCsv(result)], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = exportFilename(result, "csv");
  document.body.appendChild(link);
  link.click();
  link.remove();
  // Revoking straight away can cancel the download in some browsers.
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// ---------------------------------------------------------------------------
// PDF report: one A4 page, light background, app teal darkened to read on paper
// ---------------------------------------------------------------------------

const INK = "#111111";
const MUTED = "#666666";
const RULE = "#d4d4d4";
const TEAL = "#0f766e";
const GREEN = "#2e7d4f";
const RED = "#b93a26";
const AMBER = "#a85f00";

const LEFT = 18;
const RIGHT = 192; // A4 is 210mm wide
const WIDTH = RIGHT - LEFT;

// jsPDF's built-in fonts only cover Latin-1, so swap typographic dashes and
// drop anything else they can't draw.
const latin = (text) =>
  String(text).replace(/[\u2012-\u2015\u2212]/g, "-").replace(/[^\x20-\xff]/g, "?");

const signColor = (value) => (value > 0 ? GREEN : value < 0 ? RED : INK);

/** `validation` may be null (it failed); the report then says so. */
export async function downloadPdf(result, validation, validationError) {
  const { jsPDF } = await import("jspdf"); // large, so only loaded on use
  const doc = new jsPDF({ unit: "mm", format: "a4" });
  let y = 20;

  const text = (value, x, { size = 9, color = INK, bold = false, font = "helvetica", align = "left", dy = 0 } = {}) => {
    doc.setFont(font, bold ? "bold" : "normal").setFontSize(size).setTextColor(color);
    doc.text(latin(value), x, y + dy, { align });
  };
  const rule = (color = RULE, dy = 0) => {
    doc.setDrawColor(color).setLineWidth(0.2).line(LEFT, y + dy, RIGHT, y + dy);
  };
  const section = (title) => {
    y += 11;
    doc.setFillColor(TEAL).rect(LEFT, y - 3, 1, 3.8, "F");
    text(title.toUpperCase(), LEFT + 3.5, { bold: true, color: TEAL });
    rule(RULE, 2.5);
    y += 9;
  };

  const { metrics, comparison, run } = result;

  // Header
  text("QUANT", LEFT, { size: 15, bold: true });
  const logoWidth = doc.getTextWidth("QUANT");
  text("LAB", LEFT + logoWidth, { size: 15, bold: true, color: TEAL });
  text("Backtest report", RIGHT, { size: 10, color: MUTED, align: "right" });
  rule(TEAL, 4);
  y += 14;

  // What was run
  text(result.symbol, LEFT, { size: 18, bold: true });
  y += 6.5;
  const params = run.params.map((p) => `${p.label} ${p.value}`).join(", ");
  text([run.strategyName, params].filter(Boolean).join("  ·  "), LEFT, { size: 10.5 });
  y += 5.5;
  text(
    `${result.period}  ·  ${result.n_candles.toLocaleString("en-US")} candles  ·  ` +
      `Initial capital INR ${run.initialCash.toLocaleString("en-IN")}  ·  after Indian costs`,
    LEFT,
    { color: MUTED },
  );

  // Metrics: 3 x 2 grid
  section("Performance");
  const cells = [
    ["Total return", fmtPct(metrics.total_return_pct), signColor(metrics.total_return_pct)],
    ["CAGR", fmtPct(metrics.cagr_pct), signColor(metrics.cagr_pct)],
    ["Alpha vs buy & hold", `${fmtNum(comparison.alpha_pct)}pp`, signColor(comparison.alpha_pct)],
    ["Sharpe", fmtNum(metrics.sharpe), INK],
    ["Sortino", fmtNum(metrics.sortino), INK],
    [`Max drawdown (longest ${metrics.max_drawdown_duration_days} days)`, fmtPct(metrics.max_drawdown_pct), RED],
  ];
  cells.forEach(([label, value, color], i) => {
    const x = LEFT + (i % 3) * (WIDTH / 3);
    text(label, x, { size: 8, color: MUTED });
    text(value, x, { size: 15, bold: true, font: "courier", color, dy: 6.5 });
    if (i % 3 === 2) y += 14.5;
  });
  y -= 6;

  // Versus benchmark
  section("Versus benchmark");
  const COL_STRATEGY = 142;
  const row = (label, strategy, benchmark, header = false) => {
    const style = header ? { size: 8, color: MUTED, bold: true } : { font: "courier", size: 10 };
    text(label, LEFT, header ? style : {});
    text(strategy, COL_STRATEGY, { ...style, align: "right", ...(header ? {} : { bold: true, color: TEAL }) });
    text(benchmark, RIGHT, { ...style, align: "right" });
    rule(RULE, 2.2);
    y += 6.5;
  };
  row("Metric", run.strategyName, "Buy & hold", true);
  row("Total return", fmtPct(comparison.strategy_return), fmtPct(comparison.benchmark_return));
  row("Sharpe", fmtNum(comparison.strategy_sharpe), fmtNum(comparison.benchmark_sharpe));
  row("Max drawdown", fmtPct(comparison.strategy_max_dd), fmtPct(comparison.benchmark_max_dd));
  const inMarket = timeInMarketPct(result.trades, result.equity_curve);
  if (inMarket !== null) row("Time in market", `${inMarket.toFixed(1)}%`, "100.0%");
  y -= 4;

  // Verdict
  section("Robustness verdict");
  if (!validation) {
    text("Not available: validation did not complete for this run.", LEFT, { color: AMBER });
    if (validationError) {
      y += 5;
      doc.setFontSize(8);
      text(doc.splitTextToSize(latin(validationError), WIDTH)[0], LEFT, { size: 8, color: MUTED });
    }
  } else {
    const label = verdictLabel(validation.verdict_score, validation.verdict_beats_benchmark);
    y += 2;
    text(`${validation.verdict_score} / 4`, LEFT, { size: 18, bold: true, font: "courier" });
    text(label.text, LEFT + 30, { size: 11, bold: true, dy: -2.5 });
    text(label.sub, LEFT + 30, { size: 8.5, color: MUTED, dy: 1.8 });
    y += 9.5;

    const verdictRow = (mark, color, title, detail) => {
      text(mark, LEFT, { font: "courier", bold: true, color });
      text(title, LEFT + 16, { bold: true });
      text(detail, RIGHT, { size: 8.5, color: MUTED, align: "right" });
      rule(RULE, 2.2);
      y += 6.5;
    };
    for (const c of verdictChecks(validation)) {
      verdictRow(c.pass ? "PASS" : "FAIL", c.pass ? GREEN : RED, c.label, c.sub);
    }

    // Context outside the 0-4 score, as in the app.
    y += 2;
    text("Not part of the score", LEFT, { size: 8, color: MUTED });
    y += 5.5;
    const beats = validation.verdict_beats_benchmark;
    verdictRow(
      beats ? "YES" : "NO",
      beats ? GREEN : RED,
      "Beats buy & hold",
      `${fmtNum(validation.verdict_alpha_pct)}pp alpha`,
    );
    const dsr = describeDsr(validation.verdict_deflated_sharpe, validation.verdict_dsr_trials);
    if (dsr) {
      verdictRow(dsr.significant ? "OK" : "WARN", dsr.significant ? GREEN : AMBER, "Deflated Sharpe", `${dsr.value}, ${dsr.sub}`);
    }

    y += 1;
    for (const note of validation.verdict_notes || []) {
      doc.setFont("helvetica", "normal").setFontSize(8);
      for (const [i, line] of doc.splitTextToSize(latin(note), WIDTH - 8).entries()) {
        if (i === 0) text("-", LEFT, { size: 8, color: MUTED });
        text(line, LEFT + 4, { size: 8, color: MUTED });
        y += 3.8;
      }
    }
  }

  // Footer
  y = 284;
  rule(RULE, -4);
  text("Past performance does not guarantee future results.", LEFT, { size: 7.5, color: MUTED });
  text(`Generated ${new Date().toLocaleDateString("en-CA")}`, RIGHT, { size: 7.5, color: MUTED, align: "right" });

  doc.setProperties({ title: latin(`QuantLab backtest: ${result.symbol} ${run.strategyName}`) });
  await doc.save(exportFilename(result, "pdf"), { returnPromise: true });
}
