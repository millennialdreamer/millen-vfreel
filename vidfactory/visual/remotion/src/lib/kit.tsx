// 公共动效组件库（2026-11-19 从 lottery-odds v2 抽出 D/E 节）
// 用法：每集 index.tsx 里 import { Backdrop, Counter, Stamp, DotField, TimeAxis, Pulse, slam, rollTo, fmt } from "../../lib/kit"
// 约束：所有状态只由 frame 算出（render(t) 纯函数）、随机一律走 rnd(seed)、不用 CSS transition。
import React from "react";
import { interpolate } from "remotion";
import { clampBoth, easeOut } from "./anim";
import { fontStack, loraStack, serifStack } from "./fonts";

export const fmt = (n: number) => Math.round(n).toLocaleString("en-US");
/** 确定性伪随机 0..1 */
export const rnd = (i: number) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

/** 砸入：1.55 → 0.94 → 1.0，共 0.17 秒（huashu 09-视频动画语法）。d=距离触发的秒数，d<0 返回 0（还没出现） */
/** 大字砸屏：d = 距触发的秒数（11-19 修：原来按帧算区间，调用方传的是秒，第一帧瞬间放大到 1.55 倍、5 秒才回到 1）。
 *  先 2 帧内放大到 1.2 再回落，不瞬移（同帧弹入检测会把瞬移当成一堆元素冒出）。fps 参数保留兼容。 */
export const slam = (d: number, _fps?: number) => (d < 0 ? 0 : interpolate(d, [0, 0.07, 0.15, 0.26], [1, 1.2, 0.97, 1], clampBoth));
/** 数字滚动到目标：t 秒内从 0 滚到 v（easeOut），t 之后定格。用于"数字说出即落定、停 0.5 秒"。 */
export const rollTo = (v: number, d: number, t = 0.9) => v * interpolate(d, [0, t], [0, 1], { ...clampBoth, easing: easeOut });
/** 闭式弹簧（xilo craft-rules）：x=距触发秒数；w 角频率、z 阻尼。四档：按钮 w24 z0.8｜卡片 w15 z0.72｜大字 w10 z0.9｜吉祥物 w18 z0.45 */
export const spring = (x: number, w = 15, z = 0.72) => {
  if (x <= 0) return 0;
  const wd = w * Math.sqrt(1 - z * z);
  return 1 - Math.exp(-z * w * x) * (Math.cos(wd * x) + ((z * w) / wd) * Math.sin(wd * x));
};

export type Palette = {
  bg0: string; bg1: string; bg2: string; ink: string; muted: string; gold: string; red: string; dust: string;
  // 2026-11-19 风格升级（全可选，缺省 = 档案外观）
  kind?: "lamp" | "paper" | "board"; // 背景：lamp=台灯光团+尘埃（档案）｜paper=平整纸面无暗角光团｜board=黑板（粉笔灰抹痕+粉笔质感滤镜）
  cool?: string;    // 发散色另一极（数据新闻：青）
  rule?: string;    // 网格/细线颜色
  font?: string;    // 中文字体栈（缺省宋体）
  numFont?: string; // 数字字体栈（缺省 Lora）
  grainOp?: number; // 颗粒不透明度（缺省 0.06）
};
/** 「档案」配色：暖棕黑 + 象牙白 + 香槟金 + 印章红。禁蓝紫/霓虹/渐变底。 */
export const ARCHIVE: Palette = { bg0: "#0d0a07", bg1: "#1a140e", bg2: "#3a2b1b", ink: "#EDE3CF", muted: "rgba(237,227,207,0.5)", gold: "#D9B26A", red: "#C2432F", dust: "#D9B26A" };
/** ①「纸面编辑」：暖白纸 #EAE9E5 + 墨 #111 + 单一信号红 #E30613（gold 和 red 都是它：全片只有这一个彩色）。docs/styles/editorial.md */
export const EDITORIAL: Palette = { kind: "paper", bg0: "#EAE9E5", bg1: "#EAE9E5", bg2: "#F1F0EC", ink: "#111111", muted: "rgba(17,17,17,0.58)", gold: "#E30613", red: "#E30613", dust: "#111111", rule: "rgba(17,17,17,0.07)", font: fontStack, numFont: fontStack, grainOp: 0.05 };
/** ②「数据新闻」：奶油纸 #F3EBDD + 深墨 #1F1A17 + 发散色 红 #B2182B / 青 #16707A。docs/styles/datanews.md */
export const DATANEWS: Palette = { kind: "paper", bg0: "#F3EBDD", bg1: "#F3EBDD", bg2: "#F7F1E6", ink: "#1F1A17", muted: "rgba(31,26,23,0.58)", gold: "#B2182B", red: "#B2182B", cool: "#16707A", dust: "#1F1A17", rule: "rgba(31,26,23,0.10)", font: fontStack, numFont: fontStack, grainOp: 0.05 };
/** ③「黑板」：深绿板 #2A4234 + 粉笔白 #F2EFE4 + 粉笔黄 #F4D35E（焦点）+ 珊瑚 #F08A7E（反例）。docs/styles/chalk.md */
export const CHALK: Palette = { kind: "board", bg0: "#22382B", bg1: "#2A4234", bg2: "#335040", ink: "#F2EFE4", muted: "rgba(242,239,228,0.62)", gold: "#F4D35E", red: "#F08A7E", cool: "#9FD3C7", dust: "#F2EFE4", rule: "rgba(242,239,228,0.06)", font: fontStack, numFont: fontStack, grainOp: 0.07 };
/** 主题名 → 配色；没登记的回到档案 */
export const PALETTES: Record<string, Palette> = { archive: ARCHIVE, editorial: EDITORIAL, datanews: DATANEWS, chalk: CHALK };
export const paletteFor = (name?: string): Palette => (name && PALETTES[name]) || ARCHIVE;

const hex3 = (hex: string) => { const n = parseInt(hex.replace("#", "").slice(0, 6), 16); return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255].map((v) => v.toFixed(3)); };

/** 背景。lamp（档案，默认）：台灯光团 + 上浮尘埃 + 胶片颗粒 + 全局极慢呼吸缩放——与 2026-11-19 前逐像素一致。
 *  paper：平整纸面（无光团、无暗角、无尘埃、不呼吸），极淡纸纹 + 版式网格（editorial 竖栏 / datanews 横格）。
 *  board：黑板底 + 低频粉笔灰抹痕 + 少量粉笔末；children 套粉笔质感滤镜（笔画缺粉、边缘微抖）。
 *  把画面内容作为 children 放进来。 */
export const Backdrop: React.FC<{ frame: number; fps: number; pal?: Palette; dust?: number; children?: React.ReactNode }> = ({ frame, fps, pal = ARCHIVE, dust = 80, children }) => {
  const t = frame / fps;
  const kind = pal.kind ?? "lamp";
  if (kind === "paper") {
    const [r, g, b] = hex3(pal.ink); const swiss = pal === EDITORIAL || !pal.cool;
    return (
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <defs><filter id="kit-paper"><feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves={2} seed={11} /><feColorMatrix values={`0 0 0 0 ${r}  0 0 0 0 ${g}  0 0 0 0 ${b}  0 0 0 ${pal.grainOp ?? 0.05} 0`} /></filter></defs>
        <rect width={1080} height={1920} fill={pal.bg1} />
        {swiss
          ? Array.from({ length: 7 }, (_, i) => <line key={i} x1={96 + i * 148} x2={96 + i * 148} y1={0} y2={1920} stroke={pal.rule} strokeWidth={1} />)   // 6 栏网格：左右边距 96，栏宽 148
          : Array.from({ length: 16 }, (_, i) => <line key={i} x1={0} x2={1080} y1={120 * i} y2={120 * i} stroke={pal.rule} strokeWidth={1} />)}        // 数据新闻：120px 横格
        <g>{children}</g>
        <rect width={1080} height={1920} filter="url(#kit-paper)" />
      </svg>
    );
  }
  if (kind === "board") {
    return (
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <filter id="kit-smudge"><feTurbulence type="fractalNoise" baseFrequency="0.0035 0.009" numOctaves={3} seed={5} /><feColorMatrix values="0 0 0 0 0.95  0 0 0 0 0.94  0 0 0 0 0.89  0.9 0 0 0 -0.38" /></filter>
          <filter id="kit-chalk" x="-2%" y="-2%" width="104%" height="104%">
            <feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves={1} seed={3} result="n" />
            <feColorMatrix in="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -2.4 0 0 0 1.85" result="m" />
            <feComposite in="SourceGraphic" in2="m" operator="in" result="c" />
            <feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves={2} seed={9} result="w" />
            <feDisplacementMap in="c" in2="w" scale={3} xChannelSelector="R" yChannelSelector="G" />
          </filter>
          <filter id="kit-grain-b"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={7} /><feColorMatrix values={`0 0 0 0 0.95  0 0 0 0 0.94  0 0 0 0 0.9  0 0 0 ${pal.grainOp ?? 0.07} 0`} /></filter>
        </defs>
        <rect width={1080} height={1920} fill={pal.bg1} />
        <rect width={1080} height={1920} filter="url(#kit-smudge)" opacity={0.42} />
        {/* 板槽：底部一条深色木框，粉笔灰沿边 */}
        <rect y={1880} width={1080} height={40} fill={pal.bg0} />
        {Array.from({ length: Math.min(dust, 30) }, (_, i) => {
          const x = rnd(i + 90) * 1080, y = ((rnd(i + 17) * 1960 + t * (6 + rnd(i) * 10)) % 1960) - 20;
          return <circle key={i} cx={x} cy={y} r={0.8 + rnd(i + 2) * 1.6} fill={pal.dust} opacity={0.18 + rnd(i + 4) * 0.2} />;
        })}
        <g filter="url(#kit-chalk)">{children}</g>
        <rect width={1080} height={1920} filter="url(#kit-grain-b)" />
      </svg>
    );
  }
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <defs>
        <radialGradient id="kit-lamp" cx="50%" cy="36%" r="60%"><stop offset="0%" stopColor={pal.bg2} /><stop offset="55%" stopColor={pal.bg1} /><stop offset="100%" stopColor={pal.bg0} /></radialGradient>
        <filter id="kit-grain"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={7} /><feColorMatrix values="0 0 0 0 0.93  0 0 0 0 0.89  0 0 0 0 0.81  0 0 0 0.06 0" /></filter>
      </defs>
      <rect width={1080} height={1920} fill="url(#kit-lamp)" />
      {Array.from({ length: dust }, (_, i) => {
        const vy = 10 + rnd(i + 40) * 22, x = (rnd(i) * 1080 + Math.sin(t * 0.6 + i) * 18) % 1080, y = ((rnd(i + 7) * 2100 - t * vy) % 2100 + 2100) % 2100 - 90;
        return <circle key={i} cx={x} cy={y} r={1.4 + rnd(i + 3) * 2.6} fill={pal.dust} opacity={(0.12 + rnd(i + 5) * 0.3) * (0.6 + 0.4 * Math.sin(t * 1.3 + i))} />;
      })}
      <g transform={`translate(540 860) scale(${1 + 0.02 * Math.sin(t * 0.4)}) translate(-540 -860)`}>{children}</g>
      <rect width={1080} height={1920} filter="url(#kit-grain)" />
    </svg>
  );
};

/** 常驻计数器（左上 HUD）：眉标 + 大数字 + 单位 + 可选副行。赛道里反复出现的"进度感"装置（墨有意思、长星zero、Iwanau）。 */
export const Counter: React.FC<{ x?: number; y?: number; label: string; value: string; unit?: string; sub?: React.ReactNode; pal?: Palette; size?: number }> = ({ x = 90, y = 250, label, value, unit, sub, pal = ARCHIVE, size = 84 }) => (
  <g transform={`translate(${x} ${y})`}>
    <text fill={pal.muted} fontSize={26} style={{ fontFamily: pal.font ?? serifStack }} letterSpacing={4}>{label}</text>
    <text y={size + 2} fill={pal.ink} fontSize={size} fontWeight={pal.numFont ? 800 : 600} style={{ fontFamily: pal.numFont ?? loraStack }}>{value}{unit ? <tspan fill={pal.muted} fontSize={size * 0.4} fontFamily={pal.font ?? serifStack}> {unit}</tspan> : null}</text>
    {sub ? <text y={size + 56} fill={pal.muted} fontSize={30} style={{ fontFamily: pal.font ?? serifStack }}>{sub}</text> : null}
  </g>
);

/** 印章：在 d 秒砸下（slam），微旋转。用于"未中奖/贬值/出院"这类判决（一叁号暗房、斗转星移）。 */
export const Stamp: React.FC<{ x: number; y: number; text: string; d: number; fps: number; color?: string; r?: number; size?: number; font?: string }> = ({ x, y, text, d, fps, color = ARCHIVE.red, r = -12, size = 64, font = serifStack }) => {
  const k = d < 0 ? 0 : interpolate(d, [0, 0.09, 0.17], [1.55, 0.94, 1], clampBoth); if (!k) return null;   // d 秒；印章从大往下砸（11-19 修单位）
  const w = size * text.length * 1.15 + 50;
  return (
    <g transform={`translate(${x} ${y}) rotate(${r}) scale(${k})`} opacity={0.92}>
      <rect x={-w / 2} y={-size * 0.82} width={w} height={size * 1.62} rx={10} fill="none" stroke={color} strokeWidth={8} />
      <text y={size * 0.34} fill={color} fontSize={size} fontWeight={900} textAnchor="middle" style={{ fontFamily: font }} letterSpacing={8}>{text}</text>
    </g>
  );
};

/** 点阵：间距 spacing（越小越密），中心 (cx,cy)。用"间距从 96 缩到 6"表现"数量巨大"。 */
export const DotField: React.FC<{ id: string; x: number; y: number; w: number; h: number; cx: number; cy: number; spacing: number; color?: string; opacity?: number }> = ({ id, x, y, w, h, cx, cy, spacing, color = ARCHIVE.ink, opacity = 1 }) => (
  <g opacity={opacity}>
    <defs>
      <pattern id={id} width={spacing} height={spacing} patternUnits="userSpaceOnUse" x={cx - spacing / 2} y={cy - spacing / 2}>
        <circle cx={spacing / 2} cy={spacing / 2} r={Math.max(1.1, spacing * 0.16)} fill={color} opacity={0.55} />
      </pattern>
    </defs>
    <rect x={x} y={y} width={w} height={h} fill={`url(#${id})`} />
  </g>
);

/** 扩散波纹：焦点提示，3 圈循环 */
export const Pulse: React.FC<{ x: number; y: number; t: number; color?: string; o?: number; r?: number }> = ({ x, y, t, color = ARCHIVE.gold, o = 1, r = 70 }) => (
  <g>
    <circle cx={x} cy={y} r={9} fill={color} opacity={o} />
    {[0, 1, 2].map((k) => { const ph = ((t + k * 0.4) % 1.2) / 1.2; return <circle key={k} cx={x} cy={y} r={9 + r * ph} fill="none" stroke={color} strokeWidth={2} opacity={(1 - ph) * o} />; })}
  </g>
);

/** 时间轴：从右（今天）向左长出，p=长出进度；hi=[起,止] 占比高亮一段（如"人类文字 5000 年"） */
export const TimeAxis: React.FC<{ x0: number; x1: number; y: number; p: number; ticks?: number; leftLabel?: string; rightLabel?: string; hi?: [number, number, number]; pal?: Palette }> = ({ x0, x1, y, p, ticks = 12, leftLabel, rightLabel = "今天", hi, pal = ARCHIVE }) => {
  const xl = x1 - (x1 - x0) * p;
  return (
    <g>
      <line x1={x1} x2={xl} y1={y} y2={y} stroke={pal.ink} strokeOpacity={0.5} strokeWidth={2} />
      {Array.from({ length: ticks }, (_, i) => { const xx = x1 - (x1 - x0) * (i / (ticks - 1)); return xx >= xl ? <line key={i} x1={xx} x2={xx} y1={y - 10} y2={y + 10} stroke={pal.ink} strokeOpacity={0.35} /> : null; })}
      {leftLabel && p > 0.95 ? <text x={x0} y={y + 56} fill={pal.muted} fontSize={26} style={{ fontFamily: pal.font ?? serifStack }}>{leftLabel}</text> : null}
      <text x={x1} y={y + 56} fill={pal.muted} fontSize={26} textAnchor="end" style={{ fontFamily: pal.font ?? serifStack }}>{rightLabel}</text>
      {hi ? <rect x={x1 - (x1 - x0) * hi[1]} y={y - 14} width={(x1 - x0) * (hi[1] - hi[0]) * hi[2]} height={28} fill={pal.gold} /> : null}
    </g>
  );
};

/** 心跳线：结尾"念想/期待"的情绪落点 */
export const Ecg: React.FC<{ y: number; t: number; color?: string; x0?: number; x1?: number }> = ({ y, t, color = ARCHIVE.gold, x0 = 100, x1 = 980 }) => {
  let d = `M${x0} ${y}`;
  for (let x = x0; x <= x1; x += 6) { const k = (x - x0 + t * 260) % 300; const yv = k > 120 && k < 140 ? -90 * Math.sin(((k - 120) / 20) * Math.PI) : 0; d += ` L${x} ${y + yv}`; }
  return <path d={d} fill="none" stroke={color} strokeWidth={4} opacity={0.85} />;
};
