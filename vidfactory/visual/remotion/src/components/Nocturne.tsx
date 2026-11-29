import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "../lib/theme";

/**
 * 「夜曲」背景：近黑底 + 60–80 粒 1–3px 低透明度漂浮粒子 + 胶片颗粒 + 暗角 + 一团很暗的暖光。
 * 全部确定性（seed 固定的 LCG），对标 Vibe知识大赏头部作品（docs/vibe-style.md 一·4）。
 */
const lcg = (seed: number) => {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
};

type Particle = { x: number; y: number; r: number; a: number; vx: number; vy: number; ph: number };

export const NocturneBackground: React.FC<{ theme: Theme; count?: number }> = ({ theme, count = 110 }) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const parts = useMemo<Particle[]>(() => {
    const rnd = lcg(20261106);
    return Array.from({ length: count }, () => ({
      x: rnd() * width, y: rnd() * height, r: 1 + rnd() * 2, a: 0.08 + rnd() * 0.16,
      vx: (rnd() - 0.5) * 6, vy: -4 - rnd() * 8, ph: rnd() * Math.PI * 2,
    }));
  }, [count, width, height]);
  const t = frame / fps;
  const gold = theme.gold ?? theme.accent;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 38%, ${theme.bg2} 0%, ${theme.bg} 70%)` }}>
      {/* 很暗的暖光团，30 秒一个呼吸 */}
      <div style={{ position: "absolute", left: width * 0.5 - 520, top: height * 0.42 - 520, width: 1040, height: 1040, borderRadius: "50%",
        background: gold, opacity: 0.075 + 0.015 * Math.sin((t / 30) * Math.PI * 2), filter: "blur(160px)" }} />
      <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>
        {parts.map((p, i) => {
          const x = ((p.x + p.vx * t) % (width + 40) + width + 40) % (width + 40) - 20;
          const y = ((p.y + p.vy * t) % (height + 40) + height + 40) % (height + 40) - 20;
          const tw = 0.7 + 0.3 * Math.sin(t * 0.8 + p.ph);
          return <circle key={i} cx={x} cy={y} r={p.r} fill={theme.fg} opacity={p.a * tw} />;
        })}
      </svg>
      <FilmGrain opacity={0.055} />
      {/* 暗角 */}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 50%, rgba(0,0,0,0.45) 100%)" }} />
    </AbsoluteFill>
  );
};

/** 胶片颗粒：feTurbulence 噪声，每帧换 seed（4 帧一轮，避免看起来像静态贴图） */
export const FilmGrain: React.FC<{ opacity?: number }> = ({ opacity = 0.06 }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const seed = frame % 4;
  return (
    <svg width={width} height={height} style={{ position: "absolute", inset: 0, opacity, mixBlendMode: "overlay", pointerEvents: "none" }}>
      <filter id={`grain-${seed}`}>
        <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={seed} stitchTiles="stitch" />
        <feColorMatrix type="saturate" values="0" />
      </filter>
      <rect width={width} height={height} filter={`url(#grain-${seed})`} />
    </svg>
  );
};
