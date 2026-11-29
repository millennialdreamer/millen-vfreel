import React from "react";
import { evolvePath, getLength, getPointAtLength } from "@remotion/paths";
import { useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "../lib/theme";
import { fadeIn, formatNumber, progress } from "../lib/anim";

export type Point = { x: number; y: number; label?: string };

type Props = {
  points: Point[]; theme: Theme;
  width?: number; height?: number; drawSec?: number; delay?: number;
  color?: string; area?: boolean; yFormat?: (v: number) => string; xFormat?: (v: number) => string;
  title?: string; yTicks?: number; smooth?: boolean;
};

/** 折线图：路径随时间描出，末端圆点脉冲，可选面积填充 */
export const LineChart: React.FC<Props> = ({
  points, theme, width = 936, height = 640, drawSec = 1.8, delay = 0, color, area = true,
  yFormat = (v) => formatNumber(v), xFormat = (v) => String(v), title, yTicks = 4, smooth = true,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const c = color ?? theme.accent;
  const padL = 150, padR = 60, padT = 50, padB = 80;
  const xs = points.map((p) => p.x), ys = points.map((p) => p.y);
  const xMin = Math.min(...xs), xMax = Math.max(...xs);
  const yMin = 0, yMaxRaw = Math.max(...ys);
  const yMax = niceCeil(yMaxRaw);
  const sx = (x: number) => padL + ((x - xMin) / (xMax - xMin || 1)) * (width - padL - padR);
  const sy = (y: number) => padT + (1 - (y - yMin) / (yMax - yMin || 1)) * (height - padT - padB);
  const pts = points.map((p) => [sx(p.x), sy(p.y)] as const);
  const d = smooth ? smoothPath(pts) : pts.map(([x, y], i) => `${i ? "L" : "M"}${x} ${y}`).join(" ");
  const p = progress(frame, delay, drawSec * fps);
  const evolved = evolvePath(p, d);
  const tip = (p > 0 ? getPointAtLength(d, getLength(d) * p) : null) ?? { x: pts[0][0], y: pts[0][1] };
  const clipId = `lc-clip-${Math.round(width)}-${Math.round(height)}-${points.length}`;
  const last = pts[pts.length - 1];
  const pulse = 1 + 0.25 * Math.sin((frame / fps) * Math.PI * 2);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20, alignItems: "center", opacity: fadeIn(frame, fps, delay, 0.3) }}>
      {title ? <div style={{ fontSize: 40, color: theme.muted, fontWeight: 500 }}>{title}</div> : null}
      <svg width={width} height={height} style={{ overflow: "visible" }}>
        {Array.from({ length: yTicks + 1 }, (_, i) => {
          const v = yMin + ((yMax - yMin) * i) / yTicks;
          return (
            <g key={i}>
              <line x1={padL} x2={width - padR} y1={sy(v)} y2={sy(v)} stroke={theme.fg} strokeOpacity={0.12} strokeDasharray="6 10" />
              <text x={padL - 18} y={sy(v) + 11} fill={theme.muted} fontSize={30} textAnchor="end" fontWeight={500}>{yFormat(v)}</text>
            </g>
          );
        })}
        {points.map((pt, i) => (
          <text key={i} x={sx(pt.x)} y={height - padB + 48} fill={theme.muted} fontSize={30} textAnchor="middle" fontWeight={500}>
            {pt.label ?? xFormat(pt.x)}
          </text>
        ))}
        {area ? (
          <>
            {/* 填充只铺到曲线已经画到的位置（2026-11-06 验收：填充先铺满会在右上角多出一块三角） */}
            <clipPath id={clipId}>
              <rect x={0} y={0} width={Math.max(0, tip.x)} height={height} />
            </clipPath>
            <path d={`${d} L${last[0]} ${sy(yMin)} L${pts[0][0]} ${sy(yMin)} Z`} fill={c} opacity={0.12} clipPath={`url(#${clipId})`} />
          </>
        ) : null}
        <path d={d} fill="none" stroke={c} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round"
          strokeDasharray={evolved.strokeDasharray} strokeDashoffset={evolved.strokeDashoffset} />
        {p >= 0.999 ? (
          <>
            <circle cx={last[0]} cy={last[1]} r={26 * pulse} fill={c} opacity={0.25} />
            <circle cx={last[0]} cy={last[1]} r={14} fill={theme.fg} stroke={c} strokeWidth={6} />
          </>
        ) : null}
      </svg>
    </div>
  );
};

const niceCeil = (v: number) => {
  if (v <= 0) return 1;
  const mag = 10 ** Math.floor(Math.log10(v));
  const n = v / mag;
  const step = n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10;
  return step * mag;
};

/** Catmull-Rom → 三次贝塞尔，平滑折线 */
const smoothPath = (pts: ReadonlyArray<readonly [number, number]>) => {
  if (pts.length < 3) return pts.map(([x, y], i) => `${i ? "L" : "M"}${x} ${y}`).join(" ");
  let d = `M${pts[0][0]} ${pts[0][1]}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
    const c1x = p1[0] + (p2[0] - p0[0]) / 6, c1y = p1[1] + (p2[1] - p0[1]) / 6;
    const c2x = p2[0] - (p3[0] - p1[0]) / 6, c2y = p2[1] - (p3[1] - p1[1]) / 6;
    d += ` C${c1x} ${c1y} ${c2x} ${c2y} ${p2[0]} ${p2[1]}`;
  }
  return d;
};
