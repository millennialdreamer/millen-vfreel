import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "../lib/theme";
import { pop, springIn, enterOpacity } from "../lib/anim";

export type CompareSide = { title: string; value: string; sub?: string; color?: string; bullets?: string[] };

type Props = { left: CompareSide; right: CompareSide; theme: Theme; vs?: string; delay?: number; width?: number };

/** 左右对比卡：两边从两侧轻微滑入（不出画面），中间 VS 徽章弹出 */
// 2026-11-06 验收：原来滑 120px，入场前几帧卡片半出画面，审核注意力被入场动作带走
const SLIDE = 30;
export const CompareCard: React.FC<Props> = ({ left, right, theme, vs = "VS", delay = 0, width = 936 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sL = springIn(frame, fps, delay), sR = springIn(frame, fps, delay + 6), sV = pop(frame, fps, delay + 14);
  const card = (side: CompareSide, s: number, dir: number, fallback: string) => (
    <div style={{ flex: 1, background: theme.surface, borderRadius: theme.radius, padding: "44px 32px", display: "flex", flexDirection: "column", gap: 18,
      alignItems: "center", textAlign: "center", opacity: enterOpacity(s), translate: `${dir * (1 - s) * SLIDE}px 0px`,
      border: `2px solid ${(side.color ?? fallback)}44` }}>
      <div style={{ fontSize: 40, fontWeight: 600, color: theme.muted }}>{side.title}</div>
      <div style={{ fontSize: 84, fontWeight: 900, color: side.color ?? fallback, lineHeight: 1.05, fontVariantNumeric: "tabular-nums" }}>{side.value}</div>
      {side.sub ? <div style={{ fontSize: 32, color: theme.muted }}>{side.sub}</div> : null}
      {side.bullets?.map((b, i) => <div key={i} style={{ fontSize: 34, color: theme.fg }}>· {b}</div>)}
    </div>
  );
  return (
    <div style={{ position: "relative", display: "flex", gap: 28, width, alignItems: "stretch" }}>
      {card(left, sL, -1, theme.accent2)}
      {card(right, sR, 1, theme.accent)}
      <div style={{ position: "absolute", left: "50%", top: "50%", translate: "-50% -50%", scale: `${sV}`,
        width: 120, height: 120, borderRadius: 60, background: theme.fg, color: theme.bg, display: "flex", alignItems: "center",
        justifyContent: "center", fontSize: 44, fontWeight: 900, boxShadow: "0 12px 40px rgba(0,0,0,0.35)" }}>{vs}</div>
    </div>
  );
};
