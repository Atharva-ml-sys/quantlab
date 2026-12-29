"use client";

import { useEffect, useState } from "react";

const DURATION_MS = 800;

/**
 * Counts from zero to `value` once, on mount, then shows it exactly.
 * `format` turns a number into text and handles missing values.
 */
export default function CountUp({ value, format }) {
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let start;
    let frame = requestAnimationFrame(function tick(now) {
      start ??= now;
      const t = reduced ? 1 : Math.min(1, (now - start) / DURATION_MS);
      setProgress(t);
      if (t < 1) frame = requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(frame);
  }, []);

  if (progress >= 1 || typeof value !== "number") return format(value);
  return format(value * (1 - (1 - progress) ** 3));
}
