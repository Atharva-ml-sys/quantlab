"use client";

import { useEffect, useRef, useState } from "react";

/** Decorative hero background. It stays invisible until frames are playing, so a
    missing file or blocked autoplay just leaves the CSS backdrop behind it. */
export default function HeroVideo({ src }) {
  const ref = useRef(null);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    const video = ref.current;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reducedMotion || navigator.connection?.saveData) return;

    // Started here rather than with autoPlay: React leaves `muted` out of the
    // server HTML, and browsers block autoplay for unmuted video.
    video.muted = true;
    video.src = src;
    video.play().catch(() => {});
    return () => video.pause();
  }, [src]);

  return (
    <video
      ref={ref}
      className={`lp-video ${playing ? "playing" : ""}`}
      muted
      loop
      playsInline
      preload="none"
      aria-hidden="true"
      tabIndex={-1}
      onPlaying={() => setPlaying(true)}
      onError={() => setPlaying(false)}
    />
  );
}
