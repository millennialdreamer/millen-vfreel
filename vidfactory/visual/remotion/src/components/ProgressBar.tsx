import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "../lib/theme";
import { fadeIn, formatNumber, progress } from "../lib/anim";

type Props = { label: string; percent: number; theme: Theme; color?: string; delay?: number; durationSec?: number; width?: number; showValue?: boolean };

/** 进度条：到 percent 为止，右侧百分数同步跳动 */
export const ProgressBar: React.FC<Props> = ({ label, percent, theme, color, delay = 0, durationSec = 1.2, width = 936, showValue = true }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = progress(frame, delay, durationSec * fps);
  const c = color ?? theme.accent;
  return (
    <div style={{ width, display: "flex", flexDirection: "column", gap: 20, opacity: fadeIn(frame, fps, delay, 0.3) }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
        <div style={{ fontSize: 44, fontWeight: 600, color: theme.fg }}>{label}</div>
        {showValue ? <div style={{ fontSize: 56, fontWeight: 900, color: c, fontVariantNumeric: "tabular-nums" }}>{formatNumber(percent * p, 0)}%</div> : null}
      </div>
      <div style={{ height: 36, borderRadius: 18, background: theme.surface, overflow: "hidden" }}>
        <div style={{ width: `${Math.min(100, percent) * p}%`, height: "100%", borderRadius: 18, background: `linear-gradient(90deg, ${c}, ${c}cc)` }} />
      </div>
    </div>
  );
};
