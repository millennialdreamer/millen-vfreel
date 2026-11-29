import React from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "../lib/theme";
import { clampBoth, fadeIn, formatNumber, progress } from "../lib/anim";

type Props = {
  from?: number; to: number; theme: Theme;
  decimals?: number; prefix?: string; suffix?: string; label?: string;
  size?: number; durationSec?: number; delay?: number; color?: string;
  /** 给了就按进度 p(0→1，与 progress() 同一缓动) 算显示值，用来和折线描出进度同步 */
  valueAt?: (p: number) => number;
};

/** 数字滚动：from→to，缓出；label 在下方淡入 */
export const CountUp: React.FC<Props> = ({
  from = 0, to, theme, decimals = 0, prefix = "", suffix = "", label, size = 200, durationSec = 1.4, delay = 0, color,
  valueAt,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const v = valueAt
    ? valueAt(progress(frame, delay, durationSec * fps))
    : interpolate(frame, [delay, delay + durationSec * fps], [from, to], { ...clampBoth, easing: Easing.out(Easing.cubic) });
  const settled = interpolate(frame, [delay + durationSec * fps, delay + durationSec * fps + 8], [0, 1], clampBoth);
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 18, opacity: fadeIn(frame, fps, delay, 0.3) }}>
      <div style={{ fontSize: size, fontWeight: 900, lineHeight: 1, color: color ?? theme.accent, fontVariantNumeric: "tabular-nums",
        scale: `${1 + settled * 0.04}`, textShadow: `0 0 ${40 * settled}px ${(color ?? theme.accent)}55` }}>
        <span style={{ fontSize: size * 0.5, fontWeight: 700, marginRight: 8 }}>{prefix}</span>
        {formatNumber(v, decimals)}
        <span style={{ fontSize: size * 0.45, fontWeight: 700, marginLeft: 10 }}>{suffix}</span>
      </div>
      {label ? <div style={{ fontSize: 44, color: theme.muted, fontWeight: 500, opacity: fadeIn(frame, fps, delay + 10, 0.4) }}>{label}</div> : null}
    </div>
  );
};
