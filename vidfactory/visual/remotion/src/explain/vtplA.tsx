// A 骨架「剪贴本拼贴」（2026-11-26 两版对比用）：牛皮纸底，原件剪成撕边纸片贴上去，大字印在撕下的纸条上，结论盖红色橡皮章，手绘红圈。
// 四样全片统一：颜色（牛皮纸 / 报纸白 / 墨黑 / 印章红，热段换红卡纸底）、字体（思源黑 900 + 宋体引文）、质感（纸纹颗粒）、动作（落下回弹 + 每秒 12 帧手做抖动）。
// 参考：mg-styles-15 06-collage、bang-motion 11-cartoon-collage（只借手法）。坐标 1080×1920，主体 y 120–1380，字幕在下面。
import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile } from "remotion";
import { fontStack, serifStack } from "./core";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = (t: number) => 1 - Math.pow(1 - t, 3);
const prog = (d: number, at: number, dur: number) => ease(interpolate(d - at, [0, dur], [0, 1], clamp));
const pop = (d: number, at: number) => interpolate(d - at, [0, 0.12, 0.2, 0.3], [0, 1.12, 0.96, 1], clamp);
const src = (s: string) => (/^https?:|^data:/.test(s) ? s : staticFile(s.startsWith("episode/") ? s : "episode/assets/" + s));
const rnd = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
/** 每秒 12 帧的手做抖动 */
const boil = (d: number, seed: number, amt = 0.5) => { const k = Math.floor(d * 12); return { r: (rnd(k + seed) - 0.5) * amt, x: (rnd(k + seed + 9) - 0.5) * amt * 3 }; };
/** 撕边：四条边各 n 个锯齿点 */
const torn = (seed: number, amp = 1.4, n = 22) => {
  const pts: string[] = [];
  for (let i = 0; i <= n; i++) pts.push(`${(i / n) * 100}% ${rnd(seed + i) * amp}%`);
  for (let i = 0; i <= n; i++) pts.push(`${100 - rnd(seed + 50 + i) * amp * 0.6}% ${(i / n) * 100}%`);
  for (let i = n; i >= 0; i--) pts.push(`${(i / n) * 100}% ${100 - rnd(seed + 100 + i) * amp}%`);
  for (let i = n; i >= 0; i--) pts.push(`${rnd(seed + 150 + i) * amp * 0.6}% ${(i / n) * 100}%`);
  return `polygon(${pts.join(",")})`;
};

export const KRAFT = "#B8946A", PAPER = "#F1EBDD", INK = "#1B1A18", RED = "#D2362B", HOTBG = "#C3342A", YEL = "#F4D23C";
export type Heat = "cold" | "hot";

/** 纸底：冷段牛皮纸，热段红卡纸；都带纸纹和暗角 */
export const PaperBg: React.FC<{ heat?: Heat; children?: React.ReactNode }> = ({ heat = "cold", children }) => (
  <AbsoluteFill style={{ background: heat === "hot" ? HOTBG : KRAFT, overflow: "hidden" }}>
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, mixBlendMode: "multiply", opacity: 0.55 }}>
      <filter id="kr"><feTurbulence type="fractalNoise" baseFrequency="0.8 0.05" numOctaves={3} seed={4} /><feColorMatrix values="0 0 0 0 0.45  0 0 0 0 0.35  0 0 0 0 0.25  0 0 0 0.5 0" /></filter>
      <rect width={1080} height={1920} filter="url(#kr)" /></svg>
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: 0.22 }}>
      <filter id="kg"><feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves={2} /><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.45 0" /></filter>
      <rect width={1080} height={1920} filter="url(#kg)" /></svg>
    <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 38%, rgba(0,0,0,0) 45%, rgba(0,0,0,0.38) 100%)" }} />
    {children}
  </AbsoluteFill>
);

/** 胶带 */
const Tape: React.FC<{ x: number | string; y: number; rot: number; w?: number }> = ({ x, y, rot, w = 160 }) => (
  <div style={{ position: "absolute", left: x, top: y, width: w, height: 46, marginLeft: -w / 2, background: "rgba(236,226,190,.82)", transform: `rotate(${rot}deg)`,
    boxShadow: "0 2px 4px rgba(0,0,0,.15)", clipPath: "polygon(2% 0,98% 6%,100% 100%,0 94%)" }} />
);

/** 剪下来的原件：报纸白撕边纸片 + 原件图（压一点黑白做旧）+ 胶带，落下回弹，之后手做抖动 */
export const Clip: React.FC<{ d: number; img: string; x: number; y: number; w: number; maxH: number; rot?: number; at?: number; seed?: number; fy?: number; dim?: number; tape?: boolean; color?: boolean }> =
  ({ d, img, x, y, w, maxH, rot = -2, at = 0, seed = 1, fy = 0, dim = 1, tape = true, color = false }) => {
    if (d < at) return null;
    const p = prog(d, at, 0.32), b = boil(d, seed);
    return <div style={{ position: "absolute", left: x, top: y, width: w, opacity: dim, filter: "drop-shadow(0 18px 22px rgba(0,0,0,.42))",
      transform: `translate(${b.x}px, ${(1 - p) * -90}px) rotate(${rot + b.r + (1 - p) * -6}deg) scale(${1 + (1 - p) * 0.18})` }}>
      <div style={{ background: PAPER, padding: 22, clipPath: torn(seed) }}>
        <Img src={src(img)} style={{ width: "100%", maxHeight: maxH, objectFit: "cover", objectPosition: `50% ${fy * 100}%`, display: "block",
          filter: color ? "contrast(1.08) saturate(.9) sepia(.12)" : "grayscale(.75) contrast(1.15) sepia(.18)", mixBlendMode: "multiply" }} />
      </div>
      {tape ? <><Tape x="18%" y={-16} rot={-8 + rnd(seed) * 6} /><Tape x="82%" y={-12} rot={6 + rnd(seed + 3) * 6} w={130} /></> : null}
    </div>;
  };

/** 撕下的纸条上印大字（大数字、问题都用它） */
export const Strip: React.FC<{ d: number; text: string; x: number; y: number; size: number; at?: number; rot?: number; bg?: string; color?: string; seed?: number; w?: number; align?: "left" | "center"; cond?: boolean }> =
  ({ d, text, x, y, size, at = 0, rot = -2, bg = PAPER, color = INK, seed = 7, w, align = "left", cond = false }) => {
    if (d < at) return null;
    const b = boil(d, seed, 0.4);
    return <div style={{ position: "absolute", left: x, top: y, width: w, transform: `rotate(${rot + b.r}deg) scale(${pop(d, at)})`, transformOrigin: "50% 50%",
      filter: "drop-shadow(0 12px 14px rgba(0,0,0,.4))" }}>
      <div style={{ background: bg, clipPath: torn(seed, 3, 14), padding: `${size * 0.16}px ${size * 0.3}px`, textAlign: align }}>
        <span style={{ display: "inline-block", fontFamily: fontStack, fontWeight: 900, fontSize: size, lineHeight: 1.12, color, letterSpacing: cond ? -size * 0.03 : 0,
          transform: cond ? "scaleX(.86)" : undefined, transformOrigin: align === "center" ? "50% 50%" : "0 50%" }}>{text}</span></div>
    </div>;
  };

/** 红色橡皮章：结论两三个字盖下去（从大到小砸，带墨色不匀） */
export const Stamp: React.FC<{ d: number; text: string; x: number; y: number; at?: number; size?: number; rot?: number; heat?: Heat }> = ({ d, text, x, y, at = 0, size = 96, rot = -10, heat = "cold" }) => {
  const c = heat === "hot" ? PAPER : RED; // 红卡纸上红章看不见，热段盖白章
  if (d < at) return null;
  const k = interpolate(d - at, [0, 0.1, 0.18], [2.2, 0.94, 1], clamp);
  return <div style={{ position: "absolute", left: x, top: y, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${k})`, opacity: interpolate(d - at, [0, 0.06], [0, 0.95], clamp), mixBlendMode: heat === "hot" ? "normal" : "multiply" }}>
    <div style={{ border: `${size * 0.09}px solid ${c}`, borderRadius: 10, padding: `${size * 0.08}px ${size * 0.26}px`, fontFamily: fontStack, fontWeight: 900, fontSize: size, color: c, whiteSpace: "nowrap",
      WebkitMaskImage: "radial-gradient(circle at 30% 40%, #000 55%, rgba(0,0,0,.55) 100%)" }}>{text}</div></div>;
};

/** 手绘红圈：画出来 */
export const RedCircle: React.FC<{ d: number; cx: number; cy: number; rx: number; ry: number; at?: number }> = ({ d, cx, cy, rx, ry, at = 0 }) => {
  const p = prog(d, at, 0.45); if (p <= 0) return null;
  const pts = Array.from({ length: 64 }, (_, i) => { const t = (i / 60) * Math.PI * 2 - 0.4; const r = 1 + (rnd(i) - 0.5) * 0.04 + i * 0.0015; return `${cx + Math.cos(t) * rx * r},${cy + Math.sin(t) * ry * r}`; });
  return <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}><polyline points={pts.join(" ")} fill="none" stroke={RED} strokeWidth={11} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} /></svg>;
};

/** 手绘箭头（墨黑粗线） */
const Arrow: React.FC<{ d: number; x0: number; y0: number; x1: number; y1: number; at: number; color?: string }> = ({ d, x0, y0, x1, y1, at, color = INK }) => {
  const p = prog(d, at, 0.35); if (p <= 0) return null;
  const mx = (x0 + x1) / 2 + (y1 - y0) * 0.25, my = (y0 + y1) / 2 - (x1 - x0) * 0.25;
  const a = Math.atan2(y1 - my, x1 - mx);
  return <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
    <path d={`M${x0},${y0} Q${mx},${my} ${x1},${y1}`} fill="none" stroke={color} strokeWidth={12} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />
    {p > 0.95 ? <path d={`M${x1 - 46 * Math.cos(a - 0.5)},${y1 - 46 * Math.sin(a - 0.5)} L${x1},${y1} L${x1 - 46 * Math.cos(a + 0.5)},${y1 - 46 * Math.sin(a + 0.5)}`} fill="none" stroke={color} strokeWidth={12} strokeLinecap="round" strokeLinejoin="round" /> : null}
  </svg>;
};

/** 荧光笔 */
const Marker: React.FC<{ d: number; at: number; children: React.ReactNode }> = ({ d, at, children }) => {
  const p = prog(d, at, 0.4);
  return <span style={{ backgroundImage: `linear-gradient(${YEL}, ${YEL})`, backgroundRepeat: "no-repeat", backgroundSize: `${p * 100}% 78%`, backgroundPosition: "0 70%" }}>{children}</span>;
};


/** 提炼大字。hl 那几个字荧光笔划过 */
export const Say: React.FC<{ d: number; text: string; hl?: string; y: number; at?: number; hlAt?: number; rot?: number; seed?: number; size?: number }> = ({ d, text, hl, y, at = 0.15, hlAt, rot = -2, seed = 77, size }) => {
  if (d < at) return null;
  // 逗号处断行（不让一个字掉到下一行），字号按最长那行定
  const lines = text.split(/[，,]/).map((t) => t.trim()).filter(Boolean);
  const n = Math.max(...lines.map((t) => Array.from(t).length));
  const fs = size ?? (n <= 6 ? 140 : n <= 8 ? 118 : n <= 10 ? 96 : 84);
  const mark = (t: string) => { const i = hl ? t.indexOf(hl) : -1;
    return i >= 0 ? <>{t.slice(0, i)}<Marker d={d} at={hlAt ?? at + 0.35}>{hl}</Marker>{t.slice(i + (hl ?? "").length)}</> : t; };
  const body = lines.map((t, k) => <div key={k} style={{ whiteSpace: "nowrap" }}>{mark(t)}</div>);
  const b = boil(d, seed, 0.4);
  return <div style={{ position: "absolute", left: 40, right: 40, top: y, display: "flex", justifyContent: "center", transform: `rotate(${rot + b.r}deg) scale(${pop(d, at)})`, filter: "drop-shadow(0 16px 18px rgba(0,0,0,.45))" }}>
    <div style={{ background: PAPER, clipPath: torn(seed, 2.4, 16), padding: `${fs * 0.2}px ${fs * 0.34}px`, maxWidth: 1000, boxSizing: "border-box" }}>
      <div style={{ fontFamily: fontStack, fontWeight: 900, fontSize: fs, lineHeight: 1.18, color: INK, textAlign: "center", letterSpacing: -fs * 0.02 }}>{body}</div></div>
  </div>;
};

// ── 开场：满屏新闻原图（第 0 帧就完整），大标题印在撕下的纸条上，左上一个红章当栏目 ──
export const Opener: React.FC<{ d: number; src: string; headline: string; kicker?: string; credit: string }> = ({ d, src: s, headline, kicker, credit }) => {
  // 标题切成每条 ≤7 字的纸条：先按空格/标点切，太长的再均分（16 字的标题不会挤成一条出画）
  const parts = headline.split(/[\s，,：:、]+/).filter(Boolean).flatMap((t) => {
    const a = Array.from(t); if (a.length <= 7) return [t];
    const k = Math.ceil(a.length / 6), n = Math.ceil(a.length / k);
    return Array.from({ length: k }, (_, i) => a.slice(i * n, (i + 1) * n).join("")).filter(Boolean);
  }).slice(0, 4);
  return <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
    <Img src={src(s)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", transform: `scale(${interpolate(d, [0, 8], [1, 1.1], clamp)})`, filter: "contrast(1.08) saturate(1.05)" }} />
    <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.15) 0%, rgba(0,0,0,0) 30%, rgba(0,0,0,.55) 75%)" }} />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: 0.2 }}><filter id="og"><feTurbulence type="fractalNoise" baseFrequency="1" numOctaves={2} /><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.5 0" /></filter><rect width={1080} height={1920} filter="url(#og)" /></svg>
    {kicker ? <div style={{ position: "absolute", left: 60, top: 150, background: RED, color: "#fff", fontFamily: fontStack, fontWeight: 900, fontSize: 40, padding: "8px 22px", transform: "rotate(-3deg)" }}>{kicker}</div> : null}
    {parts.map((t, i) => <Strip key={i} d={Math.max(d, 0.3)} text={t} x={50 + (i % 2) * 70} y={(parts.length > 3 ? 720 : 860) + i * 160} size={118} rot={i % 2 ? 2 : -3} seed={20 + i} bg={i === 1 ? YEL : PAPER} />)}
    <div style={{ position: "absolute", left: 60, top: 1330, color: "rgba(255,255,255,.8)", fontFamily: fontStack, fontSize: 30 }}>图源：{credit}</div>
  </AbsoluteFill>;
};

// ① 原件特写
export const Closeup: React.FC<{ d: number; heat?: Heat; img: string; source?: string; note?: string; noteAt?: number; fy?: number; context?: string; mark?: string; markAt?: number; say?: string; sayHl?: string; sayAt?: number }> =
  ({ d, heat, img, source, note, noteAt = 0.9, fy = 0, context, mark, markAt = 0.6, say, sayHl, sayAt = 0.5 }) => (
  <PaperBg heat={heat}>
    {context ? <Clip d={d} img={context} x={-60} y={120} w={620} maxH={1000} rot={-7} seed={3} dim={0.9} tape={false} /> : null}
    <Clip d={d} img={img} x={50} y={420} w={980} maxH={760} rot={-1.5} seed={5} fy={fy} at={0.05} />
    {source ? <Strip d={d} text={source} x={60} y={300} size={44} rot={-3} bg={INK} color={PAPER} seed={11} at={0.1} /> : null}
    {mark ? <RedCircle d={d} cx={540} cy={790} rx={470} ry={250} at={markAt} /> : null}
    {say ? <Say d={d} text={say} hl={sayHl} y={960} at={sayAt} rot={2} seed={81} /> : null}
    {note ? <Stamp heat={heat} d={d} text={note} x={Math.min(790, 960 - (Array.from(note).length + 0.7) * (Array.from(note).length > 3 ? 88 : 110) / 2)} y={say ? 300 : 1250} at={noteAt} size={Array.from(note).length > 3 ? 88 : 110} /> : null}
  </PaperBg>
);

// ② 两件对比
type Side = { img?: string; title: string; value: string };
export const Compare: React.FC<{ d: number; heat?: Heat; top: Side; bottom: Side; sign?: string; at?: number }> = ({ d, heat, top, bottom, sign = "≠", at = 1.0 }) => (
  <PaperBg heat={heat}>
    {top.img ? <Clip d={d} img={top.img} x={40} y={150} w={620} maxH={420} rot={-3} seed={13} /> : null}
    <Strip d={d} text={top.title} x={600} y={170} size={44} rot={3} bg={INK} color={PAPER} seed={14} at={0.1} />
    <Strip d={d} text={top.value} x={560} y={300} size={150} rot={-2} seed={15} at={0.2} cond />
    {bottom.img ? <Clip d={d} img={bottom.img} x={420} y={830} w={620} maxH={420} rot={3} seed={16} at={at} /> : null}
    <Strip d={d} text={bottom.title} x={60} y={850} size={44} rot={-3} bg={INK} color={PAPER} seed={17} at={at + 0.1} />
    <Strip d={d} text={bottom.value} x={40} y={980} size={150} rot={2} seed={18} at={at + 0.2} bg={YEL} cond />
    {d >= at + 0.35 ? <div style={{ position: "absolute", left: 540 - 105, top: 615, width: 210, height: 210, borderRadius: 105, background: RED, color: PAPER, transform: `scale(${pop(d, at + 0.35)}) rotate(-8deg)`,
      display: "flex", alignItems: "center", justifyContent: "center", fontFamily: fontStack, fontWeight: 900, fontSize: 130, boxShadow: "0 14px 24px rgba(0,0,0,.4)" }}>{sign}</div> : null}
  </PaperBg>
);

// ③ 大数字
export const Slam: React.FC<{ d: number; heat?: Heat; value: string; unit?: string; sub?: string; img?: string; at?: number; stamp?: string; context?: string }> =
  ({ d, heat = "hot", value, unit = "", sub, img, at = 0.2, stamp, context }) => {
  const k = interpolate(d - at, [0, 0.12, 0.22], [1.8, 0.95, 1], clamp);
  return <PaperBg heat={heat}>
    {context ? <Clip d={d} img={context} x={560} y={110} w={560} maxH={700} rot={8} seed={21} dim={0.85} tape={false} /> : null}
    {d >= at ? <div style={{ position: "absolute", left: 0, right: 0, top: 330, display: "flex", justifyContent: "center", transform: `scale(${k}) rotate(-3deg)` }}>
      <div style={{ position: "relative", filter: "drop-shadow(0 16px 18px rgba(0,0,0,.45))" }}>
        <div style={{ background: PAPER, clipPath: torn(22, 3, 14), padding: "10px 50px" }}>
          <span style={{ display: "inline-block", fontFamily: fontStack, fontWeight: 900, fontSize: 260, color: INK, letterSpacing: -8, transform: "scaleX(.86)", lineHeight: 1.05 }}>{value}<span style={{ fontSize: 120 }}>{unit}</span></span></div></div></div> : null}
    {sub ? <Strip d={d} text={sub} x={90} y={690} size={52} rot={2} bg={INK} color={PAPER} seed={23} at={at + 0.3} /> : null}
    {img ? <Clip d={d} img={img} x={70} y={900} w={940} maxH={380} rot={-2} seed={24} at={0.05} /> : null}
    {stamp ? <Stamp heat={heat} d={d} text={stamp} x={830} y={820} at={at + 0.8} size={100} rot={-12} /> : null}
  </PaperBg>;
};

// ④ 原话：报纸白撕边剪报，宋体引文，荧光笔划过关键几个字
export const Quote: React.FC<{ d: number; heat?: Heat; name: string; meta: string; quote: string; hl?: string; hlAt?: number; img?: string; note?: string; noteAt?: number; say?: string; sayHl?: string; sayAt?: number }> =
  ({ d, heat, name, meta, quote, hl, hlAt = 0.8, img, note, noteAt = 1.4, say, sayHl, sayAt = 0.4 }) => {
  const i = hl ? quote.indexOf(hl) : -1;
  const body = i >= 0 ? <>{quote.slice(0, i)}<Marker d={d} at={hlAt}>{hl}</Marker>{quote.slice(i + (hl ?? "").length)}</> : quote;
  const p = prog(d, 0, 0.32), b = boil(d, 31, 0.4);
  return <PaperBg heat={heat}>
    {img ? <Clip d={d} img={img} x={-70} y={110} w={640} maxH={900} rot={-6} seed={30} dim={0.95} tape={false} /> : null}
    {say ? <>
      <div style={{ position: "absolute", left: 120, top: 250, width: 1000, filter: "drop-shadow(0 20px 24px rgba(0,0,0,.45))", transform: `translateY(${(1 - p) * 140}px) rotate(${-4 + b.r}deg)`, opacity: p > 0 ? 1 : 0 }}>
        <div style={{ background: PAPER, clipPath: torn(32, 1.2, 26), padding: "40px 50px 60px", fontFamily: fontStack, color: INK }}>
          <div style={{ fontSize: 30, fontWeight: 700, color: "#6b6357", borderBottom: `3px solid ${INK}`, paddingBottom: 12 }}>{name} · {meta}</div>
          <div style={{ fontFamily: serifStack, fontSize: 52, lineHeight: 1.4, marginTop: 20, fontWeight: 700, color: "#3a352e" }}>“{quote}”</div></div>
        <Tape x="30%" y={-18} rot={-6} w={180} /></div>
      <Say d={d} text={say} hl={sayHl} y={820} at={sayAt} rot={-2} seed={83} />
    </> : <div style={{ position: "absolute", left: 50, top: 540, width: 980, filter: "drop-shadow(0 20px 24px rgba(0,0,0,.45))", transform: `translateY(${(1 - p) * 140}px) rotate(${1.5 + b.r}deg)`, opacity: p > 0 ? 1 : 0 }}>
      <div style={{ background: PAPER, clipPath: torn(32, 1.2, 26), padding: "50px 56px", fontFamily: fontStack, color: INK }}>
        <div style={{ fontSize: 34, fontWeight: 700, color: "#6b6357", borderBottom: `3px solid ${INK}`, paddingBottom: 14 }}>{name} · {meta}</div>
        <div style={{ fontFamily: serifStack, fontSize: 60, lineHeight: 1.45, marginTop: 26, fontWeight: 700 }}>“{body}”</div>
      </div>
      <Tape x="50%" y={-18} rot={-3} w={200} />
    </div>}
    {note ? <Stamp heat={heat} d={d} text={note} x={780} y={say ? 1260 : 470} at={noteAt} size={92} rot={8} /> : null}
  </PaperBg>;
};

// ⑤ 三步：三张剪报 Z 字排开，大字纸条压在角上，墨黑箭头连起来
type Step = { img?: string; label: string; big?: string };
export const Steps: React.FC<{ d: number; heat?: Heat; steps: Step[]; gap?: number }> = ({ d, heat, steps, gap = 0.7 }) => {
  const pos = [[40, 140], [470, 560], [40, 980]] as const;
  return <PaperBg heat={heat}>
    {steps.slice(0, 3).map((s, i) => { const at = i * gap; const [x, y] = pos[i];
      return <React.Fragment key={i}>
        {s.img ? <Clip d={d} img={s.img} x={x} y={y} w={560} maxH={250} rot={i % 2 ? 3 : -3} seed={40 + i} at={at} />
          : d >= at ? <div style={{ position: "absolute", left: x, top: y, width: 560, height: 280, transform: `rotate(${i % 2 ? 3 : -3}deg) scale(${pop(d, at)})`, background: s.big ? PAPER : INK, clipPath: torn(45 + i),
            display: "flex", alignItems: "center", justifyContent: "center", fontFamily: fontStack, fontWeight: 900, fontSize: s.big ? Math.min(150, Math.floor(900 / Math.max(2, Array.from(s.big).length))) : 200, color: s.big ? INK : YEL }}>{s.big || "?"}</div> : null}
        <Strip d={d} text={`${i + 1}  ${s.label}`} x={x + 10} y={y + 300} size={46} rot={i % 2 ? 2 : -2} bg={INK} color={PAPER} seed={47 + i} at={at + 0.1} />
        {s.big && s.img ? <Strip d={d} text={s.big} x={x + 300} y={y - 40} size={100} rot={i % 2 ? -4 : 4} bg={i === 2 ? YEL : PAPER} seed={50 + i} at={at + 0.2} cond /> : null}
      </React.Fragment>; })}
    {steps.length > 1 ? <Arrow d={d} x0={600} y0={440} x1={760} y1={560} at={gap - 0.2} /> : null}
    {steps.length > 2 ? <Arrow d={d} x0={480} y0={900} x1={330} y1={990} at={2 * gap - 0.2} /> : null}
  </PaperBg>;
};

// ⑥ 拼贴墙 + 问题
export const Mosaic: React.FC<{ d: number; heat?: Heat; imgs: string[]; text: string; at?: number }> = ({ d, heat, imgs, text, at = 0.6 }) => {
  const slots = [[-40, 130, 620, -7], [470, 110, 640, 6], [-30, 940, 600, 5], [480, 990, 620, -5]] as const;
  return <PaperBg heat={heat}>
    {[0, 1, 2, 3].map((i) => imgs[i % imgs.length]).map((im, i) => { const [x, y, w, r] = slots[i]; return <Clip key={i} d={d} img={im} x={x} y={y} w={w} maxH={520} rot={r} seed={60 + i} at={i * 0.12} color={im.includes("news")} />; })}
    {d >= at ? <div style={{ position: "absolute", left: 540 - 300, top: 520, width: 600, height: 600, borderRadius: 300, background: RED, opacity: 0.92, transform: `scale(${pop(d, at)})` }} /> : null}
    <Strip d={d} text={text} x={50} y={700} w={980} size={84} rot={-2} seed={66} at={at + 0.1} align="center" />
  </PaperBg>;
};

export const TEMPLATES = { Closeup, Compare, Slam, Quote, Steps, Mosaic } as const;
