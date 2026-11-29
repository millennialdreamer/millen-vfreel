import React from "react";
import { interpolate, random, useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "../lib/theme";
import { clampBoth, pop } from "../lib/anim";

type Props = { icon: string; theme: Theme; size?: number; delay?: number; particles?: number; seed?: string; color?: string };

/** 图标（emoji 或短文字）弹出 + 光环扩散 + 粒子四散；粒子用 remotion 的确定性 random */
export const IconBurst: React.FC<Props> = ({ icon, theme, size = 220, delay = 0, particles = 10, seed = "burst", color }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = pop(frame, fps, delay);
  const ring = interpolate(frame, [delay, delay + 0.8 * fps], [0, 1], clampBoth);
  const c = color ?? theme.accent;
  return (
    <div style={{ position: "relative", width: size * 2, height: size * 2, display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div style={{ position: "absolute", width: size * 1.1 * (1 + ring * 1.2), height: size * 1.1 * (1 + ring * 1.2), borderRadius: "50%",
        border: `6px solid ${c}`, opacity: (1 - ring) * 0.8 }} />
      {Array.from({ length: particles }, (_, i) => {
        const a = (i / particles) * Math.PI * 2 + random(`${seed}-a${i}`) * 0.5;
        const dist = size * (0.7 + random(`${seed}-d${i}`) * 0.6) * ring;
        return (
          <div key={i} style={{ position: "absolute", width: 18, height: 18, borderRadius: 9, background: i % 2 ? c : theme.accent2,
            translate: `${Math.cos(a) * dist}px ${Math.sin(a) * dist}px`, opacity: 1 - ring, scale: `${1 - ring * 0.5}` }} />
        );
      })}
      <div style={{ width: size * 1.1, height: size * 1.1, borderRadius: "50%", background: theme.surface, display: "flex", alignItems: "center",
        justifyContent: "center", fontSize: size * 0.6, scale: `${s}`, boxShadow: `0 20px 60px ${c}33` }}>{icon}</div>
    </div>
  );
};
