import Image from "next/image";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import HeroVideo from "@/components/HeroVideo";
import "./backtest.css";
import "./landing.css";

const GITHUB_URL = "https://github.com/Atharva-ml-sys/quantlab";

// Hero backdrop: one known past, several possible futures. Illustration, not data.
const PAST_PATH =
  "M0 500 L12 485 L24 484 L36 489 L48 481 L60 465 L72 460 L84 460 L96 466 L108 451 L120 436 L132 438 L144 438 L156 448 L168 453 L180 448 L192 442 L204 461 L216 454 L228 443 L240 429 L252 426 L264 423 L276 416 L288 411 L300 410 L312 412 L324 418 L336 416 L348 396 L360 398 L372 381 L384 376 L396 358 L408 354 L420 343 L432 341 L444 367 L456 363 L468 366 L480 350 L492 344 L504 346 L516 341 L528 340 L540 337 L552 324 L564 325 L576 314 L588 327 L600 318 L612 320 L624 316 L636 321 L648 311 L660 316 L672 311 L684 319 L696 320 L708 318 L720 307 L732 310 L744 310";
const FUTURE_PATHS = [
  "M744 310 L756 322 L768 314 L780 315 L792 316 L804 315 L816 313 L828 310 L840 300 L852 286 L864 278 L876 279 L888 290 L900 296 L912 302 L924 306 L936 309 L948 306 L960 310 L972 323 L984 316 L996 305 L1008 320 L1020 318 L1032 324 L1044 328 L1056 313 L1068 333 L1080 346 L1092 344 L1104 347 L1116 344 L1128 331 L1140 326 L1152 326 L1164 333 L1176 335 L1188 332 L1200 341",
  "M744 310 L756 300 L768 306 L780 315 L792 309 L804 289 L816 278 L828 278 L840 281 L852 295 L864 282 L876 280 L888 284 L900 281 L912 255 L924 261 L936 282 L948 289 L960 278 L972 272 L984 272 L996 294 L1008 298 L1020 297 L1032 311 L1044 308 L1056 324 L1068 315 L1080 308 L1092 313 L1104 325 L1116 330 L1128 330 L1140 310 L1152 301 L1164 292 L1176 285 L1188 288 L1200 283",
  "M744 310 L756 317 L768 318 L780 314 L792 315 L804 319 L816 327 L828 322 L840 319 L852 305 L864 320 L876 335 L888 332 L900 327 L912 314 L924 316 L936 317 L948 339 L960 341 L972 333 L984 308 L996 322 L1008 323 L1020 307 L1032 308 L1044 291 L1056 326 L1068 337 L1080 342 L1092 340 L1104 318 L1116 316 L1128 300 L1140 306 L1152 284 L1164 275 L1176 287 L1188 303 L1200 290",
  "M744 310 L756 296 L768 306 L780 315 L792 307 L804 301 L816 295 L828 284 L840 279 L852 293 L864 301 L876 322 L888 323 L900 323 L912 314 L924 314 L936 302 L948 285 L960 294 L972 309 L984 319 L996 333 L1008 337 L1020 331 L1032 333 L1044 331 L1056 321 L1068 305 L1080 291 L1092 292 L1104 295 L1116 292 L1128 307 L1140 310 L1152 317 L1164 331 L1176 324 L1188 305 L1200 314",
  "M744 310 L756 306 L768 322 L780 329 L792 342 L804 353 L816 335 L828 346 L840 342 L852 338 L864 337 L876 348 L888 360 L900 373 L912 360 L924 357 L936 336 L948 339 L960 348 L972 343 L984 349 L996 354 L1008 368 L1020 363 L1032 358 L1044 353 L1056 374 L1068 388 L1080 390 L1092 395 L1104 400 L1116 405 L1128 406 L1140 406 L1152 397 L1164 393 L1176 413 L1188 422 L1200 426",
  "M744 310 L756 313 L768 319 L780 329 L792 328 L804 335 L816 343 L828 341 L840 339 L852 335 L864 330 L876 344 L888 326 L900 329 L912 329 L924 328 L936 335 L948 351 L960 358 L972 362 L984 361 L996 366 L1008 380 L1020 382 L1032 376 L1044 369 L1056 364 L1068 355 L1080 372 L1092 381 L1104 384 L1116 405 L1128 404 L1140 417 L1152 430 L1164 421 L1176 411 L1188 407 L1200 422",
];

const TESTS = [
  ["Walk-forward", "Tunes parameters on one window, then tests them on the next, unseen one."],
  ["Monte Carlo", "Reshuffles the trades to see how much depended on lucky ordering."],
  ["Parameter sensitivity", "Checks whether nearby settings also work, or just the one you picked."],
  ["Regime analysis", "Splits history into bull, bear and sideways markets."],
];

const FEATURES = [
  {
    title: "Five strategies, realistic costs",
    text: "SMA crossover, RSI, MACD, Bollinger bands, and buy & hold. Costs cover STT, exchange and SEBI charges, stamp duty, GST and slippage.",
  },
  {
    title: "Live paper trading",
    text: "Step a strategy forward on live prices with virtual money. Portfolios and their trade logs are saved to your account.",
  },
  {
    title: "Honest verdict",
    text: "Checks whether the strategy beat buy & hold, and uses a Deflated Sharpe Ratio to flag results that may be luck from trying many settings.",
  },
];

const STEPS = [
  ["Pick a symbol and strategy", "Choose an NSE stock, one of the five strategies, and its parameters."],
  ["Run the backtest", "Orders fill at the next candle\u2019s open, so a signal can\u2019t trade on a price it has already seen."],
  ["Read the robustness verdict", "See which of the four tests passed, and whether the strategy beat simply holding the stock."],
];

function LaunchButton() {
  return (
    <Link href="/app" className="run-btn lp-launch">
      Launch app
      <ArrowRight size={16} strokeWidth={2.25} aria-hidden="true" />
    </Link>
  );
}

export default function LandingPage() {
  return (
    <div className="bt lp">
      <section className="lp-hero">
        <div className="lp-backdrop" aria-hidden="true">
          <svg viewBox="0 0 1200 600" preserveAspectRatio="xMaxYMid slice">
            <path className="past" d={PAST_PATH} />
            <g className="futures">
              {FUTURE_PATHS.map((d) => (
                <path key={d} d={d} />
              ))}
            </g>
          </svg>
        </div>
        <HeroVideo src="/hero.mp4" />
        <div className="lp-shade" />

        <header className="lp-wrap lp-header">
          <div className="lp-brand">
            <Image src="/logo-mark.png" alt="" width={40} height={40} loading="eager" unoptimized />
            <span>QuantLab</span>
          </div>
          <a className="lp-link" href={GITHUB_URL}>GitHub</a>
        </header>

        <main className="lp-wrap lp-hero-copy">
          <h1>
            Skill, or luck? <span>Let&rsquo;s find out.</span>
          </h1>
          <p>
            Backtest a trading strategy on Indian equities, then find out if the edge is real or just
            overfit.
          </p>
          <LaunchButton />
        </main>
      </section>

      <section className="lp-wrap lp-section lp-about">
        <h2>A good-looking backtest is easy to get.</h2>
        <p>
          Try enough parameters and something will always fit the past. Most backtesting tools show
          you that headline return and stop there. QuantLab keeps going: it tests whether the edge
          survives on data the parameters were not tuned on, and tells you when it doesn&rsquo;t.
        </p>
      </section>

      <section className="lp-wrap lp-section">
        <h2>What it checks, and what it runs</h2>
        <div className="lp-features">
          <article className="panel lp-card lp-suite">
            <h3>Validation suite</h3>
            <p>Four tests, each looking for a different way a good result can mislead you.</p>
            <dl>
              {TESTS.map(([name, text]) => (
                <div key={name}>
                  <dt>{name}</dt>
                  <dd>{text}</dd>
                </div>
              ))}
            </dl>
          </article>
          {FEATURES.map(({ title, text }) => (
            <article className="panel lp-card" key={title}>
              <h3>{title}</h3>
              <p>{text}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="lp-wrap lp-section">
        <h2>How it works</h2>
        <ol className="lp-steps">
          {STEPS.map(([title, text], i) => (
            <li key={title}>
              <span className="mono" aria-hidden="true">{i + 1}</span>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <footer className="lp-footer">
        <div className="lp-wrap">
          <p>Skill, or luck? Let&rsquo;s find out.</p>
          <div className="lp-footer-actions">
            <LaunchButton />
            <a className="lp-link" href={GITHUB_URL}>Source on GitHub</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
