# QuantLab UI Redesign v2 — Build Brief for Claude Code

The dashboard already works and looks good, but I want to push it to a bolder,
more premium "institutional trading terminal" look — inspired by QuantConnect,
but with our own teal identity. This is a **restyle only** — do NOT change any
data wiring, API calls, or component logic. Only CSS / presentational changes,
plus the new logo. A reference mockup (`final-mockup.html`) is included — open
it and match its look closely.

**Overarching goal:** pure-black, dense, flat, sharp, bold. It should look like
a professional trading terminal a quant keeps open all day — never templated or
"AI-generated". Favor restraint and craft.

---

## 1. Palette — move to PURE BLACK + TEAL

Change the base tokens in globals.css to:

```
--black:   #000000;   /* app background — pure black now, not near-black */
--panel:   #0a0a0a;   /* panels */
--raised:  #111111;   /* hover / raised */
--hair:    #1c1c1c;   /* hairline dividers */
--hair-hi: #262626;   /* emphasized hairlines */
--tx-hi:   #ffffff;   /* headings, key numbers — pure white */
--tx:      #a0a0a0;   /* body */
--tx-dim:  #5a5a5a;   /* labels */
--tx-ghost:#333333;   /* faint axis text */
--teal:    #4fe0cb;   /* PRIMARY accent — strategy line, positives, highlights */
--teal-dim:#2a9d8f;
--green:   #4caf72;   /* profit */
--red:     #e5533c;   /* loss */
--orange:  #f7a03c;   /* used ONLY in the logo tail — nowhere else */
```

Remove any remaining ambient glows / gradient backgrounds / dot-grid. Background is flat pure black.

## 2. The New Logo (replace the current one)

Replace the logo mark AND wordmark in the CommandBar with this. The mark is a bold "Q"-style monogram outline in white with a single orange diagonal tail; the wordmark is "QUANTLAB" in bold, wide-tracked uppercase (white), and you may tint just "LAB" teal.

Inline SVG for the mark:
```html
<svg width="26" height="26" viewBox="0 0 32 32">
  <path d="M7 6 L22 6 L26 10 L26 24 L11 24 L7 20 Z" fill="none" stroke="#ffffff" stroke-width="2.4" stroke-linejoin="round"/>
  <path d="M16 16 L23 27" stroke="#f7a03c" stroke-width="3" stroke-linecap="round"/>
</svg>
```
Wordmark: `QUANT` in white + `LAB` in teal, `font-weight: 800; letter-spacing: 2.5px; text-transform: uppercase; font-size: 15px`.
(The orange tail is the ONLY orange in the whole UI — it's the brand pop. Everything else uses teal.)

## 3. Typography — bolder, more terminal

- Section titles: uppercase, `letter-spacing: 2px`, `font-weight: 700`, size 10px, color `--tx-dim`, with a small **teal vertical bar** (3px wide, 11px tall) before the title. The subject after the title (e.g. the symbol) in teal mono.
- All numbers/prices/metrics: JetBrains Mono, `tabular-nums`. Metric values large (~26px), `font-weight: 600`, `letter-spacing: -1px`, pure white; color only for +/- (green/red).
- Metric sub-labels and table headers: uppercase, tracked, tiny, `--tx-dim`.
- Command bar field labels (SYM/STRAT/SHORT/LONG): uppercase, `letter-spacing: 1.5px`, `--tx-dim`, `font-weight: 700`.

## 4. Layout — keep it dense & connected (as it already is)

- Panels share 1px hairline dividers (`--hair`), no gaps, no rounded floating cards. Corners 0–3px max.
- Command bar: ~52px, pure black, fields as flush cells separated by vertical hairlines. The Run button: solid teal, dark text, uppercase, `letter-spacing: 0.8px`, subtle glow-pulse.
- Performance metrics: one flat row divided by vertical hairlines (no card borders).
- Right sidebar = robustness verdict, separated by a vertical hairline.

## 5. Chart

- Strategy line: teal, ~1.8px, with a subtle teal→transparent area fill underneath, and a soft glow (`drop-shadow`).
- Benchmark: thin dashed line in muted grey (`--tx-dim`), not amber.
- Gridlines: extremely subtle (#111). Y-axis price tags in faint mono (`--tx-ghost`).
- Keep the trade markers.

## 6. Verdict panel

- Circular progress ring showing score/4 — teal if strong (4/4), amber-less... actually keep the ring **teal** for pass-heavy and use `--red`/muted for fails; the score number colored teal (strong) or a warm muted tone (mixed). Keep it consistent with the teal identity — avoid orange here.
- PASS badges: green tint. FAIL badges: red/muted tint (not orange).
- The insight note: left border teal, faint teal background wash.

## 7. Micro-interactions (subtle)

- Panels fade-up on mount, staggered.
- Command cells + table rows: subtle `--raised` background on hover.
- Metric values: keep readable, no bouncy animations.
- Heatmap cells: slight scale on hover with a tooltip (already there).
- All transitions 0.15s ease.

---

## Deliverable

Restyle the existing frontend to match `final-mockup.html`: pure-black background, teal accent, the new QUANTLAB logo (with its single orange tail), bold uppercase terminal typography, flat connected panels. Do not touch data/logic. Test in the browser at localhost:3000 (backend at localhost:8000) and show me the result with a backtest run so I can see the populated dashboard.
