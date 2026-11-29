// 讲解组件共用底座。
// 约定：纯函数、状态只由 d（距本组件触发的秒数）算；不用 Math.random/Date.now/定时器/CSS 动画；
// 只动 transform / opacity / stroke-dashoffset；兄弟元素错峰 ≥0.07s；一屏一个焦点，只有 pal.hi 一处强调色。
// 坐标一律是 1080×1920 竖屏像素；字幕区在底部 SAFE.bottom 以下，别往里放东西。
import React from "react";
import { fontStack, serifStack } from "../lib/fonts";
import { chartPalFor, type ChartPal } from "../lib/kitcharts";

export { chartPalFor };
export type { ChartPal };
export const W = 1080, H = 1920;
/** 安全区：上 200 留给平台顶栏，下 560 起是字幕和平台按钮区 */
export const SAFE = { top: 200, bottom: 1360, left: 72, right: 1008 } as const;
/** 字号阶梯：一屏最多用三档 */
export const FS = { hero: 112, title: 72, body: 46, label: 36, note: 30 } as const;

export const cl = (v: number) => Math.max(0, Math.min(1, v));
export const ramp = (d: number, a: number, b: number) => cl((d - a) / (b - a));
export const eo = (p: number) => 1 - Math.pow(1 - p, 3);
export const eio = (p: number) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
/** 进场 0→1（缓出，默认 0.45 秒） */
export const enter = (d: number, at = 0, dur = 0.45) => eo(ramp(d, at, at + dur));
/** 离场 1→0；out 为空表示不离场 */
export const leave = (d: number, out?: number, dur = 0.35) => (out == null ? 1 : 1 - eio(ramp(d, out, out + dur)));
/** 错峰：第 i 个元素的开始时间 */
export const stag = (i: number, gap = 0.09, at = 0) => at + i * gap;
/** 确定性伪随机（同 kit.rnd） */
export const rnd = (i: number) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;

export type Base = { d: number; pal?: ChartPal; out?: number };
export const fontOf = (pal?: ChartPal) => pal?.font ?? serifStack;
export { fontStack, serifStack };

/** SVG 文本：缺省居中、等宽数字 */
export const T: React.FC<React.SVGProps<SVGTextElement> & { pal?: ChartPal; size?: number; w?: number; sans?: boolean }> =
  ({ pal, size = FS.body, w = 500, sans, children, style, ...rest }) => (
    <text fontFamily={sans ? fontStack : fontOf(pal)} fontSize={size} fontWeight={w} fill={pal?.ink ?? "#EDE3CF"} textAnchor="middle"
      style={{ fontVariantNumeric: "tabular-nums", ...style }} {...rest}>{children}</text>
  );

/** 整屏 SVG 画布（1080×1920），所有讲解组件都画在它里面或它的 <g> 里 */
export const Stage: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ position: "absolute", inset: 0 }}>{children}</svg>
);

/** 描边绘出：返回 strokeDasharray/strokeDashoffset，len 为路径近似长度 */
export const draw = (p: number, len: number) => ({ strokeDasharray: len, strokeDashoffset: len * (1 - cl(p)) });
