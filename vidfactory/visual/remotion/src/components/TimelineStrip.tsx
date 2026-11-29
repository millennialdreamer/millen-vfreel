import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "../lib/theme";
import { fadeIn, pop, progress, enterOpacity } from "../lib/anim";

export type TimelineEvent = { label: string; sub?: string; value?: string };

type Props = { events: TimelineEvent[]; theme: Theme; delay?: number; durationSec?: number; width?: number };

/** 竖向时间线：竖脊逐渐点亮，经过的节点弹出并显示标签 */
export const TimelineStrip: React.FC<Props> = ({ events, theme, delay = 0, durationSec = 2.0, width = 936 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = progress(frame, delay, durationSec * fps);
  const rowH = 150;
  const n = events.length;
  const spineH = rowH * (n - 1);
  return (
    <div style={{ position: "relative", width, height: rowH * n, opacity: fadeIn(frame, fps, delay, 0.3) }}>
      <div style={{ position: "absolute", left: 60, top: rowH / 2, width: 8, height: spineH, background: theme.surface, borderRadius: 4 }}>
        <div style={{ width: "100%", height: spineH * p, background: theme.accent, borderRadius: 4 }} />
      </div>
      {events.map((e, i) => {
        const at = n > 1 ? i / (n - 1) : 0;
        const s = p >= at - 0.001 ? pop(frame, fps, delay + at * durationSec * fps) : 0;
        return (
          <div key={i} style={{ position: "absolute", left: 0, top: rowH * i, height: rowH, display: "flex", alignItems: "center", gap: 36 }}>
            <div style={{ width: 128, display: "flex", justifyContent: "center" }}>
              <div style={{ width: 40, height: 40, borderRadius: 20, background: theme.accent, border: `6px solid ${theme.bg}`,
                boxShadow: `0 0 0 4px ${theme.accent}`, scale: `${s}` }} />
            </div>
            <div style={{ opacity: enterOpacity(s), translate: `${(1 - s) * 30}px 0px`, display: "flex", alignItems: "baseline", gap: 24 }}>
              <div style={{ fontSize: 52, fontWeight: 800, color: theme.fg }}>{e.label}</div>
              {e.value ? <div style={{ fontSize: 56, fontWeight: 900, color: theme.accent, fontVariantNumeric: "tabular-nums" }}>{e.value}</div> : null}
              {e.sub ? <div style={{ fontSize: 34, color: theme.muted }}>{e.sub}</div> : null}
            </div>
          </div>
        );
      })}
    </div>
  );
};
