import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "../lib/theme";
import { fadeIn, formatNumber, progress } from "../lib/anim";

export type Bar = { label: string; value: number; color?: string };

type Props = {
  bars: Bar[]; theme: Theme; max?: number; width?: number; barHeight?: number;
  valueFormat?: (v: number) => string; delay?: number; growSec?: number; stagger?: number; title?: string;
  instantCount?: number;   // 前几根一出现就是满格（上一句已经讲过的数据），后面的才生长
};

/** 横向柱状图（竖屏更合适）：依次生长，数值跟随 */
export const BarChart: React.FC<Props> = ({
  bars, theme, max, width = 936, barHeight = 84, valueFormat = (v) => formatNumber(v), delay = 0, growSec = 1.0, stagger = 6, title,
  instantCount = 0,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const m = max ?? Math.max(...bars.map((b) => b.value));
  const labelW = 200, valueW = 220;
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 28, width, opacity: fadeIn(frame, fps, delay, 0.3) }}>
      {title ? <div style={{ fontSize: 40, color: theme.muted, fontWeight: 500, textAlign: "center", marginBottom: 8 }}>{title}</div> : null}
      {bars.map((b, i) => {
        const p = i < instantCount ? 1 : progress(frame, delay + (i - instantCount) * stagger, growSec * fps);
        const c = b.color ?? (i % 2 ? theme.accent2 : theme.accent);
        const w = (b.value / (m || 1)) * (width - labelW - valueW - 24);
        return (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 24, height: barHeight }}>
            <div style={{ width: labelW, textAlign: "right", fontSize: 40, fontWeight: 600, color: theme.fg }}>{b.label}</div>
            <div style={{ position: "relative", flex: 1, height: barHeight, borderRadius: barHeight / 2, background: theme.surface }}>
              <div style={{ width: Math.max(barHeight, w * p), height: barHeight, borderRadius: barHeight / 2, background: c }} />
              <div style={{ position: "absolute", left: Math.max(barHeight, w * p) + 18, top: 0, height: barHeight, display: "flex", alignItems: "center",
                fontSize: 44, fontWeight: 800, color: c, fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap", opacity: p > 0 ? 1 : 0 }}>
                {valueFormat(b.value * p)}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
};
