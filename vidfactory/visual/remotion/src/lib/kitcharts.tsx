// 图表 / 论证组件（2026-11-19）。时间轴与尺寸参数来自 motion-prompt（MIT, showheyohtaki/motion-prompt）各元素的 spec，
// 用 SVG 重写成 Remotion 组件；不含其代码。 A 节。
// 约定（Remocn Craft 禁令）：纯函数、只由 d 算状态、不用 Math.random/Date.now/timeout、只动 transform/opacity/路径长度、
// 兄弟元素错峰（本文件所有 stagger 间隔 ≥0.06s，约 2 帧以上），一个强调色（pal.hi 只给"重点"一处）。
// 用法：<Pyramid d={frame/fps - tStart} x={90} y={700} s={1.8} labels={[...]} />   d<0 时什么都不画。
// 设计坐标系 539×208（与 motion-prompt 一致），s 为放大倍数：s=1.8 ≈ 970 宽，适合 1080 竖屏。
import React from "react";
import { fontStack, serifStack } from "./fonts";
import { ARCHIVE } from "./kit";

export type ChartPal = {
  ink: string; mute: string; soft: string; mid: string; deep: string; hi: string; line: string;
  onDeep?: string; // 压在"深"色块上的字色（缺省 #120e0a）
  base?: string;   // 堆叠条第 4 段（最淡）
  font?: string;   // 字体栈（缺省宋体）
};
/** 「档案」配色（无蓝紫）：浅=象牙淡影，中=半透金，深=香槟金，重点=印章红 */
export const CHART_ARCHIVE: ChartPal = { ink: ARCHIVE.ink, mute: ARCHIVE.muted, soft: "rgba(237,227,207,0.20)", mid: "rgba(217,178,106,0.50)", deep: ARCHIVE.gold, hi: ARCHIVE.red, line: "rgba(237,227,207,0.45)" };
/** ①「纸面编辑」：墨色深浅三档 + 唯一信号红做重点 */
export const CHART_EDITORIAL: ChartPal = { ink: "#111111", mute: "rgba(17,17,17,0.58)", soft: "rgba(17,17,17,0.10)", mid: "rgba(17,17,17,0.32)", deep: "#111111", hi: "#E30613", line: "rgba(17,17,17,0.55)", onDeep: "#EAE9E5", base: "rgba(17,17,17,0.05)", font: fontStack };
/** ②「数据新闻」：青为主序列、红为重点/反向（发散色两极），深墨字 */
export const CHART_DATANEWS: ChartPal = { ink: "#1F1A17", mute: "rgba(31,26,23,0.60)", soft: "rgba(22,112,122,0.30)", mid: "rgba(22,112,122,0.60)", deep: "#16707A", hi: "#B2182B", line: "rgba(31,26,23,0.45)", onDeep: "#F3EBDD", base: "rgba(31,26,23,0.08)", font: fontStack };
/** ③「黑板」：粉笔白淡影 / 半透粉笔黄 / 粉笔黄 / 珊瑚重点 */
export const CHART_CHALK: ChartPal = { ink: "#F2EFE4", mute: "rgba(242,239,228,0.66)", soft: "rgba(242,239,228,0.24)", mid: "rgba(244,211,94,0.42)", deep: "#F4D35E", hi: "#F08A7E", line: "rgba(242,239,228,0.6)", onDeep: "#22382B", base: "rgba(242,239,228,0.07)", font: fontStack };
export const CHART_PALETTES: Record<string, ChartPal> = { archive: CHART_ARCHIVE, editorial: CHART_EDITORIAL, datanews: CHART_DATANEWS, chalk: CHART_CHALK };
export const chartPalFor = (name?: string): ChartPal => (name && CHART_PALETTES[name]) || CHART_ARCHIVE;
const FontCtx = React.createContext<string>(serifStack);

const cl = (v: number) => Math.max(0, Math.min(1, v));
export const ramp = (d: number, a: number, b: number) => cl((d - a) / (b - a));
const eo = (p: number) => 1 - Math.pow(1 - p, 3);
const eio = (p: number) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
const backOut = (p: number, s = 1.7) => 1 + (s + 1) * Math.pow(p - 1, 3) + s * Math.pow(p - 1, 2);
/** 阻尼弹簧过冲：1-e^(-k t)·cos(w t)（仪表盘针 k3.2 w7.5） */
const damp = (t: number, k: number, w: number) => (t <= 0 ? 0 : 1 - Math.exp(-k * t) * Math.cos(w * t));
const fo = (d: number, out?: number) => (out == null ? 1 : 1 - ramp(d, out, out + 0.4));

type Base = { d: number; x?: number; y?: number; s?: number; out?: number; pal?: ChartPal };
const Frame: React.FC<Base & { children: React.ReactNode }> = ({ d, x = 0, y = 0, s = 1.8, out, pal, children }) =>
  d < 0 ? null : <FontCtx.Provider value={pal?.font ?? serifStack}><g transform={`translate(${x} ${y}) scale(${s})`} opacity={fo(d, out)}>{children}</g></FontCtx.Provider>;
const T: React.FC<{ x: number; y: number; size?: number; fill: string; anchor?: "start" | "middle" | "end"; op?: number; w?: number; children: React.ReactNode }> = ({ x, y, size = 14, fill, anchor = "middle", op = 1, w = 600, children }) => (
  <text x={x} y={y} fill={fill} fontSize={size} fontWeight={w} textAnchor={anchor} opacity={op} style={{ fontFamily: React.useContext(FontCtx) }}>{children}</text>
);

/** 金字塔（#220）：自底向上每层 0.32s 间隔，下落 34px 渐入；labels 自底到顶 */
export const Pyramid: React.FC<Base & { labels?: string[] }> = ({ labels = ["", "", "", ""], pal = CHART_ARCHIVE, ...b }) => {
  const cx = 269.5, top = 16, bot = 192, h = (bot - top - 18) / 4, W = (y: number) => (336 * (y - top)) / (bot - top);
  const cols = [pal.soft, pal.soft, pal.mid, pal.deep];
  return (
    <Frame {...b} pal={pal}>
      {[0, 1, 2, 3].map((i) => {
        const y1 = bot - i * (h + 6), y0 = y1 - h, t0 = 0.4 + 0.32 * i, p = eo(ramp(b.d, t0, t0 + 0.4));
        return (
          <g key={i} opacity={p} transform={`translate(0 ${-34 * (1 - p)})`}>
            <polygon points={`${cx - W(y0) / 2},${y0} ${cx + W(y0) / 2},${y0} ${cx + W(y1) / 2},${y1} ${cx - W(y1) / 2},${y1}`} fill={cols[i]} stroke={pal.line} strokeWidth={0.8} />
            <T x={cx} y={(y0 + y1) / 2 + 5} fill={i === 3 ? pal.onDeep ?? "#120e0a" : pal.ink} size={i === 3 ? 12 : 14}>{labels[i]}</T>
          </g>
        );
      })}
    </Frame>
  );
};

/** 2×2 矩阵（#218）：轴 0.4–1.0 从中心长出；象限 TR→TL→BL→BR 每 0.08s 渐入；7 个点从 1.45s 每 0.1s 弹出，右上点为重点色 */
export const Matrix2x2: React.FC<Base & { quads?: [string, string, string, string]; xLabel?: string; yLabel?: string }> = ({ quads = ["", "", "", ""], xLabel = "", yLabel = "", pal = CHART_ARCHIVE, ...b }) => {
  const cx = 269.5, cy = 104, g = eio(ramp(b.d, 0.4, 1.0));
  const boxes: [number, number, number][] = [[cx + 8, cy - 86, 1], [cx - 162, cy - 86, 0], [cx - 162, cy + 8, 2], [cx + 8, cy + 8, 3]]; // TR,TL,BL,BR → quads 索引
  const dots: [number, number][] = [[cx + 90, cy - 50], [cx + 40, cy - 30], [cx + 120, cy - 20], [cx - 70, cy - 55], [cx - 110, cy - 25], [cx - 60, cy + 40], [cx + 80, cy + 50]];
  return (
    <Frame {...b} pal={pal}>
      <line x1={cx - 168 * g} x2={cx + 168 * g} y1={cy} y2={cy} stroke={pal.ink} strokeWidth={1.6} opacity={0.7} />
      <line x1={cx} x2={cx} y1={cy - 86 * g} y2={cy + 86 * g} stroke={pal.ink} strokeWidth={1.6} opacity={0.7} />
      {boxes.map(([bx, by, qi], i) => {
        const p = ramp(b.d, 1.0 + 0.08 * i, 1.35 + 0.08 * i);
        return <g key={i} opacity={p}><rect x={bx} y={by} width={154} height={78} rx={10} fill={i === 0 ? pal.mid : pal.soft} /><T x={bx + 77} y={by + 20} size={13} fill={pal.mute}>{quads[qi]}</T></g>;
      })}
      {dots.map(([px, py], i) => { const p = backOut(ramp(b.d, 1.45 + 0.1 * i, 1.75 + 0.1 * i)); return <circle key={i} cx={px} cy={py} r={(i === 0 ? 12 : 8) * Math.max(0, p)} fill={i === 0 ? pal.hi : pal.ink} opacity={i === 0 ? 1 : 0.6} />; })}
      <T x={cx + 168} y={cy + 16} anchor="end" size={11} fill={pal.mute} op={g}>{xLabel}</T>
      <T x={cx + 8} y={cy - 90} anchor="start" size={11} fill={pal.mute} op={g}>{yLabel}</T>
    </Frame>
  );
};

/** 韦恩图（#217）：两圆 r78 淡入，圆心 ±150→±44（0.5–1.6s），只有交集填深色 */
export const Venn: React.FC<Base & { a?: string; b?: string; both?: string }> = ({ a = "A", b: bl = "B", both = "", pal = CHART_ARCHIVE, ...b }) => {
  const cx = 269.5, cy = 104, k = eio(ramp(b.d, 0.5, 1.6)), off = 150 + (44 - 150) * k, op = eo(ramp(b.d, 0.3, 0.7));
  return (
    <Frame {...b} pal={pal}>
      <defs><clipPath id="venn-a"><circle cx={cx - off} cy={cy} r={78} /></clipPath></defs>
      <g opacity={op}>
        <circle cx={cx - off} cy={cy} r={78} fill={pal.mid} stroke={pal.deep} strokeWidth={1.5} />
        <circle cx={cx + off} cy={cy} r={78} fill={pal.soft} stroke={pal.line} strokeWidth={1.5} />
        <circle cx={cx + off} cy={cy} r={78} fill={pal.hi} opacity={0.55} clipPath="url(#venn-a)" />
        <T x={cx - off - 38} y={cy - 84} fill={pal.ink} size={22}>{a}</T>
        <T x={cx + off + 38} y={cy - 84} fill={pal.ink} size={22}>{bl}</T>
        <T x={cx} y={cy + 6} fill={pal.ink} size={14} op={ramp(b.d, 1.5, 1.9)}>{both}</T>
      </g>
    </Frame>
  );
};

/** 流程图（#222）：起点→步骤→判断→步骤→终点，箭头逐个画出，回路下探后一个点走完全程。labels=[起,步1,判断,步2,终] */
export const Flow: React.FC<Base & { labels?: string[] }> = ({ labels = ["开始", "", "?", "", "结束"], pal = CHART_ARCHIVE, ...b }) => {
  const xs = [64, 158, 262, 364, 460], y = 80, pops = [0.4, 0.8, 1.2, 1.6, 1.95], arrows = [0.6, 1.0, 1.4, 1.75];
  const path = [[xs[0], y], [xs[1], y], [xs[2], y], [xs[3], y], [xs[4], y]];
  const tp = eio(ramp(b.d, 2.6, 3.8)) * 4, seg = Math.min(3, Math.floor(tp)), f = tp - seg;
  const dot = [path[seg][0] + (path[seg + 1][0] - path[seg][0]) * f, y];
  const loop = eio(ramp(b.d, 2.0, 2.45));
  return (
    <Frame {...b} pal={pal}>
      {arrows.map((t, i) => { const p = ramp(b.d, t, t + 0.22), x0 = xs[i] + (i === 2 ? 46 : 38), x1 = xs[i + 1] - (i + 1 === 2 ? 46 : 38); return <g key={i}><line x1={x0} x2={x0 + (x1 - x0) * p} y1={y} y2={y} stroke={pal.ink} strokeWidth={2} opacity={0.7} />{p > 0.95 ? <polygon points={`${x1},${y} ${x1 - 7},${y - 4} ${x1 - 7},${y + 4}`} fill={pal.ink} opacity={0.7} /> : null}</g>; })}
      <polyline points={`${xs[2]},${y + 36} ${xs[2]},${y + 36 + 56 * loop} ${xs[2] - (xs[2] - xs[1]) * loop},${y + 92}`} fill="none" stroke={pal.mute} strokeWidth={2} strokeDasharray="4 4" opacity={loop > 0 ? 0.8 : 0} />
      {labels.map((lb, i) => {
        const p = backOut(ramp(b.d, pops[i], pops[i] + 0.3)); const fill = i === 2 ? pal.mid : i === 0 || i === 4 ? pal.deep : pal.soft;
        return (
          <g key={i} transform={`translate(${xs[i]} ${y}) scale(${Math.max(0, p)})`}>
            {i === 2 ? <polygon points="0,-36 46,0 0,36 -46,0" fill={fill} stroke={pal.line} /> : <rect x={i === 0 || i === 4 ? -33 : -36} y={i === 0 || i === 4 ? -18 : -20} width={i === 0 || i === 4 ? 66 : 72} height={i === 0 || i === 4 ? 36 : 40} rx={i === 0 || i === 4 ? 18 : 6} fill={fill} stroke={pal.line} />}
            <T x={0} y={5} fill={i === 0 || i === 4 ? pal.onDeep ?? "#120e0a" : pal.ink} size={13}>{lb}</T>
          </g>
        );
      })}
      {b.d > 2.6 ? <circle cx={dot[0]} cy={dot[1]} r={8} fill={pal.hi} /> : null}
    </Frame>
  );
};

/** 循环图（#223）：四点在椭圆上依次弹出并连成闭环，之后高亮每 0.4s 转一格 */
export const Cycle: React.FC<Base & { labels?: string[] }> = ({ labels = ["", "", "", ""], pal = CHART_ARCHIVE, ...b }) => {
  const cx = 269.5, cy = 104, RX = 128, RY = 70, ang = [-90, 0, 90, 180].map((a) => (a * Math.PI) / 180);
  const P = ang.map((a) => [cx + RX * Math.cos(a), cy + RY * Math.sin(a)] as const);
  const hi = b.d >= 2.2 ? Math.floor((b.d - 2.2) / 0.4) % 4 : -1;
  return (
    <Frame {...b} pal={pal}>
      {P.map((p, i) => {
        const q = P[(i + 1) % 4], t = 0.7 + 0.32 * i, k = ramp(b.d, t, t + 0.28), a0 = ang[i], a1 = i === 3 ? ang[0] + 2 * Math.PI : ang[i + 1];
        const e = a0 + (a1 - a0) * k, ex = cx + RX * Math.cos(e), ey = cy + RY * Math.sin(e), sx = cx + RX * Math.cos(a0), sy = cy + RY * Math.sin(a0);
        return k > 0 ? <path key={i} d={`M${sx} ${sy} A${RX} ${RY} 0 0 1 ${ex} ${ey}`} fill="none" stroke={pal.ink} strokeWidth={2} opacity={0.6} /> : <g key={i} />;
      })}
      {P.map((p, i) => { const s = backOut(ramp(b.d, 0.4 + 0.32 * i, 0.68 + 0.32 * i)); return (
        <g key={i} transform={`translate(${p[0]} ${p[1]}) scale(${Math.max(0, s)})`}>
          <circle r={26} fill={hi === i ? pal.hi : pal.mid} stroke={pal.line} /><T x={0} y={5} fill={pal.ink} size={13}>{labels[i]}</T>
        </g>); })}
    </Frame>
  );
};

/** 漏斗（#235）：四层自中心向两侧长出，间隔 0.36s；梯形连接；数字晚 0.3s 渐入。values 与 labels 各 4 个 */
export const Funnel: React.FC<Base & { values?: (string | number)[]; labels?: string[] }> = ({ values = [100, 58, 27, 9], labels = ["", "", "", ""], pal = CHART_ARCHIVE, ...b }) => {
  const ws = [470, 350, 236, 132], cx = 269.5, cols = [pal.soft, pal.mid, pal.mid, pal.deep];
  return (
    <Frame {...b} pal={pal}>
      {ws.map((w, i) => {
        const t0 = 0.4 + 0.36 * i, g = eo(ramp(b.d, t0, t0 + 0.45)), y = 21 + i * 44, cw = w * g;
        const next = ws[i + 1] ?? null;
        return (
          <g key={i}>
            {next != null && g > 0.99 ? <polygon points={`${cx - w / 2},${y + 34} ${cx + w / 2},${y + 34} ${cx + next / 2},${y + 44} ${cx - next / 2},${y + 44}`} fill={pal.soft} opacity={0.8 * ramp(b.d, t0 + 0.4, t0 + 0.6)} /> : null}
            <rect x={cx - cw / 2} y={y} width={cw} height={34} rx={7} fill={cols[i]} stroke={pal.line} />
            <T x={cx} y={y + 24} size={18} fill={i === 3 ? pal.onDeep ?? "#120e0a" : pal.ink} op={ramp(b.d, t0 + 0.3, t0 + 0.55)}>{`${labels[i] ? labels[i] + " " : ""}${values[i]}`}</T>
          </g>
        );
      })}
    </Frame>
  );
};

/** 仪表盘（#229）：半圆 R120，针 0.5s 起按阻尼弹簧 1-e^(-3.2t)·cos(7.5t) 冲过头再回落到 value */
export const Gauge: React.FC<Base & { value?: number; label?: string; format?: (v: number) => string }> = ({ value = 0.72, label = "", format = (v) => `${Math.round(v * 100)}%`, pal = CHART_ARCHIVE, ...b }) => {
  const cx = 269.5, cy = 152, R = 120, f = Math.max(0, damp(b.d - 0.5, 3.2, 7.5)) * value, A = (f: number) => Math.PI + Math.PI * Math.max(0, Math.min(1, f));
  const arc = (f0: number, f1: number, r: number) => `M${cx + r * Math.cos(A(f0))} ${cy + r * Math.sin(A(f0))} A${r} ${r} 0 0 1 ${cx + r * Math.cos(A(f1))} ${cy + r * Math.sin(A(f1))}`;
  return (
    <Frame {...b} pal={pal}>
      <path d={arc(0, 1, R - 15)} fill="none" stroke={pal.soft} strokeWidth={30} />
      {f > 0.001 ? <path d={arc(0, Math.min(1, f), R - 15)} fill="none" stroke={pal.deep} strokeWidth={30} /> : null}
      {Array.from({ length: 11 }, (_, i) => { const a = A(i / 10), L = i % 5 === 0 ? 14 : 8; return <line key={i} x1={cx + (R + 4) * Math.cos(a)} y1={cy + (R + 4) * Math.sin(a)} x2={cx + (R + 4 + L) * Math.cos(a)} y2={cy + (R + 4 + L) * Math.sin(a)} stroke={pal.mute} strokeWidth={1.5} />; })}
      <line x1={cx} y1={cy} x2={cx + (R - 8) * Math.cos(A(f))} y2={cy + (R - 8) * Math.sin(A(f))} stroke={pal.hi} strokeWidth={4} strokeLinecap="round" />
      <circle cx={cx} cy={cy} r={8} fill={pal.hi} />
      <T x={cx} y={cy + 34} size={26} fill={pal.ink}>{format(Math.max(0, f))}</T>
      <T x={cx} y={cy + 52} size={12} fill={pal.mute}>{label}</T>
    </Frame>
  );
};

/** 象形图（#231）：10 个小人每 0.06s 弹出，前 hi 个在 1.25s 起每 0.22s 由灰转重点色，数字同步数到 hi/count */
export const Pictogram: React.FC<Base & { count?: number; hi?: number; label?: string }> = ({ count = 10, hi = 3, label = "", pal = CHART_ARCHIVE, ...b }) => {
  const sp = 32, x0 = 269.5 - ((count - 1) * sp) / 2, foot = 158;
  const pct = Math.round((hi / count) * 100 * eio(ramp(b.d, 1.25, 1.94)));
  return (
    <Frame {...b} pal={pal}>
      {Array.from({ length: count }, (_, i) => {
        const p = backOut(ramp(b.d, 0.35 + 0.06 * i, 0.65 + 0.06 * i)), c = i < hi ? ramp(b.d, 1.25 + 0.22 * i, 1.5 + 0.22 * i) : 0, x = x0 + i * sp;
        return (
          <g key={i} transform={`translate(${x} ${foot}) scale(${Math.max(0, p)})`}>
            <circle cy={-70} r={9} fill={c > 0.5 ? pal.hi : pal.mute} /><rect x={-11} y={-58} width={22} height={58} rx={9} fill={c > 0.5 ? pal.hi : pal.mute} opacity={c > 0.5 ? 1 : 0.7} />
          </g>
        );
      })}
      <T x={269.5} y={26} size={30} fill={pal.ink} w={700}>{`${pct}%`}</T>
      <T x={269.5} y={190} size={12} fill={pal.mute}>{label}</T>
    </Frame>
  );
};

/** 100% 堆叠条（#232）：多行，从上往下每行晚 0.16s，0.7s 自左裁入；段间虚线 1.6–2.0s 渐入；首段显示百分比 */
export const StackBar: React.FC<Base & { rows?: number[][]; rowLabels?: string[] }> = ({ rows = [[38, 27, 22, 13], [30, 34, 20, 16], [46, 24, 18, 12], [25, 31, 28, 16]], rowLabels = [], pal = CHART_ARCHIVE, ...b }) => {
  const L = 390, x0 = 74.5, H = 28, gap = 16, y0 = 28, cols = [pal.deep, pal.mid, pal.soft, pal.base ?? "rgba(237,227,207,0.10)"];
  const edges = rows.map((r) => { let a = 0; return r.map((v) => (a += v)); });
  const ep = ramp(b.d, 1.6, 2.0);
  return (
    <Frame {...b} pal={pal}>
      <defs>{rows.map((_, j) => { const p = eio(ramp(b.d, 0.4 + 0.16 * j, 1.1 + 0.16 * j)); return <clipPath key={j} id={`sb-${j}`}><rect x={x0} y={y0 + j * (H + gap) - 2} width={L * p} height={H + 4} /></clipPath>; })}</defs>
      {rows.map((r, j) => {
        const y = y0 + j * (H + gap); let acc = 0;
        return (
          <g key={j}>
            <g clipPath={`url(#sb-${j})`}>{r.map((v, k) => { const w = (L * v) / 100, x = x0 + (L * acc) / 100; acc += v; return <rect key={k} x={x} y={y} width={Math.max(0, w - 2)} height={H} fill={cols[k % 4]} />; })}</g>
            <T x={x0 + (L * r[0]) / 200} y={y + 19} size={14} fill={pal.onDeep ?? "#120e0a"} op={ramp(b.d, 0.4 + 0.16 * j + 0.75, 0.4 + 0.16 * j + 1.0)}>{`${r[0]}%`}</T>
            {rowLabels[j] ? <T x={x0 - 8} y={y + 19} anchor="end" size={12} fill={pal.mute}>{rowLabels[j]}</T> : null}
          </g>
        );
      })}
      {rows.slice(0, -1).map((_, j) => edges[j].slice(0, -1).map((e, k) => <line key={`${j}-${k}`} x1={x0 + (L * e) / 100 - 1} x2={x0 + (L * edges[j + 1][k]) / 100 - 1} y1={y0 + j * (H + gap) + H} y2={y0 + (j + 1) * (H + gap)} stroke={pal.mute} strokeWidth={1.2} strokeDasharray="4 4" opacity={ep} />))}
    </Frame>
  );
};

/** 发散条（数据新闻风主力图，lemo Data Storytelling）：中轴先画出（0.3–0.7s），各行自中轴向左右长出，每行晚 0.12s；
 *  负值用 pal.hi（红），正值用 pal.deep（青/主色）；数值晚 0.25s 出现。values 取 -100..100，labels 与之等长（≤5 行适合设计坐标高 208） */
export const Diverge: React.FC<Base & { values?: number[]; labels?: string[]; unit?: string }> = ({ values = [-42, -18, 6, 27, 55], labels = [], unit = "%", pal = CHART_ARCHIVE, ...b }) => {
  const cx = 300, H = 26, gap = 12, y0 = 14, L = 200, ax = eio(ramp(b.d, 0.3, 0.7));
  const maxV = Math.max(1, ...values.map((v) => Math.abs(v)));
  return (
    <Frame {...b} pal={pal}>
      <line x1={cx} x2={cx} y1={y0 - 8 + (values.length * (H + gap) + 8) * (1 - ax) / 2} y2={y0 - 8 + (values.length * (H + gap) + 8) * (1 + ax) / 2} stroke={pal.ink} strokeWidth={1.6} />
      {values.map((v, i) => {
        const t0 = 0.7 + 0.12 * i, p = eo(ramp(b.d, t0, t0 + 0.5)), w = (L * Math.abs(v)) / maxV * p, y = y0 + i * (H + gap), neg = v < 0;
        return (
          <g key={i}>
            <rect x={neg ? cx - w : cx} y={y} width={Math.max(0, w)} height={H} fill={neg ? pal.hi : pal.deep} />
            <T x={neg ? cx - w - 6 : cx + w + 6} y={y + 18} size={14} anchor={neg ? "end" : "start"} fill={pal.ink} w={700} op={ramp(b.d, t0 + 0.25, t0 + 0.5)}>{`${v > 0 ? "+" : ""}${v}${unit}`}</T>
            {labels[i] ? <T x={neg ? cx + 8 : cx - 8} y={y + 18} size={13} anchor={neg ? "start" : "end"} fill={pal.mute}>{labels[i]}</T> : null}
          </g>
        );
      })}
    </Frame>
  );
};
