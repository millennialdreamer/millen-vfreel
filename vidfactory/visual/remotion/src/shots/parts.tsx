// 镜头用的零件，全部按当前底座画：底、原件、来源标、大字、大数字、章、圈。帧确定：只用 d（这句开始后的秒数）。
// 零件层加了五样通用本事，所有镜头自动带上——
// ①铺底（照片压暗染成底色，或代码画的一层）②整句镜头慢推、铺底反着动 ③按句长分拍（第二拍、第三拍的默认时间跟着句子长短走）
// ④大字一行行砸、重点荧光笔扫、结论可以压在色带上 ⑤数字从 0 跳上去、章盖下来、原件翻上来。
// 这些都靠 ShotCtx（这一句多长、铺什么底）；不在 ShotCtx 里（封面、老的自查合成）就还是原来的静态样子。
import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import type { Base } from "./bases";

export const BaseCtx = React.createContext<Base | null>(null);
export const useBase = () => { const b = React.useContext(BaseCtx); if (!b) throw new Error("镜头必须放在 BaseCtx 里"); return b; };

/** 这一句的信息：多长、铺什么底、哪几个时刻有东西砸下来、结论要不要压色带 */
export type ShotInfo = { len: number; bed?: string | null; hits: number[]; band: boolean; t2: number; t3: number };
export const ShotCtx = React.createContext<ShotInfo | null>(null);
export const useShot = () => React.useContext(ShotCtx);
/** 一句分三拍：第一拍开头就有，第二拍、第三拍跟着句长走（句子长就拉开，短就收紧） */
/** 这一句的大字、章在第几秒砸：剧本写了时间就用它，没写就落在第二拍 / 第三拍。
 *  所有镜头的主大字都走这里——镜头顶一下、声音响的时刻（vidfactory/picture.py 的 hits）按同一条规则算，三样才对得上。 */
export const useBeat = (explicit: number | undefined, beat: 2 | 3, fallback: number) => {
  const sh = useShot();
  return explicit ?? (sh ? (beat === 2 ? sh.t2 : sh.t3) : fallback);
};
/** 一串东西（三步、时间线、机制链、聊天）一个个出：把最后一个摊到这句的四分之三处，长句子后半段不空等。
 *  11-29 全盘检查量出来的：5 秒的三步两秒就出完，后面两秒多没有新东西。first = 第一个出场的秒数。 */
export const spread = (sh: ShotInfo | null, n: number, first: number, fallback: number, lo = 0.4, hi = 1.6) =>
  sh && n > 1 ? Math.min(hi, Math.max(lo, (sh.len * 0.75 - first) / (n - 1))) : fallback;
/** 只有两样东西的镜头（对比、拼图）遇到长句子：第二样留到第三拍，后半句才不空等。必须和 picture.py 的 LONG 一样。 */
export const LONG = 3.3;
export const beatsOf = (len: number) => ({ t2: Math.min(1.6, Math.max(0.6, len * 0.3)), t3: Math.min(3.2, Math.max(1.3, len * 0.58)) });

const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const out3 = (t: number) => 1 - Math.pow(1 - t, 3);
const io3 = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
export const lin = (d: number, at: number, dur: number) => interpolate(d - at, [0, dur], [0, 1], cl);
export const ease = (d: number, at: number, dur = 0.45) => out3(lin(d, at, dur));
export const rnd = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
export const src = (s: string) => (/^https?:|^data:/.test(s) ? s : staticFile(s.startsWith("episode/") ? s : "episode/assets/" + s.replace(/^assets\//, "")));
/** 字宽：中文算 1，数字字母算 0.58 */
export const units = (t: string) => Array.from(t).reduce((s, c) => s + (/[%@WMwm]/.test(c) ? 0.92 : /[+\-=<>~]/.test(c) ? 0.64 : /[\x00-\x7F]/.test(c) ? 0.58 : 1), 0);
export const fit = (t: string, max: number, room: number) => Math.max(28, Math.min(max, Math.floor(room / Math.max(1, units(t)) / 1.04)));

/** 出场：按底座的语法。d < at 时返回 null（调用方不画） */
export const enterStyle = (b: Base, d: number, at: number, origin = "0 50%"): React.CSSProperties | null => {
  if (d < at) return null;
  switch (b.enter) {
    case "cut": return { opacity: lin(d, at, 0.08) };
    case "wipe": { const p = io3(lin(d, at, 0.5)); return { clipPath: `inset(-20% ${(1 - p) * 100}% -20% -2%)` }; }
    case "slam": { const t = lin(d, at, 0.2); const k = t < 0.7 ? 1.5 - (0.54 * t) / 0.7 : 0.96 + (0.04 * (t - 0.7)) / 0.3; return { transform: `scale(${k})`, transformOrigin: origin }; }
    default: { const p = ease(d, at, 0.42); return { opacity: p, transform: `translateY(${(1 - p) * 22}px)` }; }
  }
};
/** 大字、大数字的出场（比一般元素狠）：黑底和蒙太奇是砸下来，瑞士是擦出来，线稿和报纸是带一点缩放地升上来 */
export const hitStyle = (b: Base, d: number, at: number, origin = "0 60%"): React.CSSProperties | null => {
  if (d < at) return null;
  if (b.enter === "wipe") { const p = io3(lin(d, at, 0.32)); return { clipPath: `inset(-20% ${(1 - p) * 100}% -20% -2%)` }; }
  if (b.enter === "rise") { const p = ease(d, at, 0.3); return { opacity: p, transform: `translateY(${(1 - p) * 44}px) scale(${1.1 - 0.1 * p})`, transformOrigin: origin }; }
  const t = lin(d, at, 0.2); const k = t < 0.7 ? 1.45 - (0.5 * t) / 0.7 : 0.95 + (0.05 * (t - 0.7)) / 0.3;
  return { transform: `scale(${k})`, transformOrigin: origin, opacity: Math.min(1, t * 5) };
};

const Grain: React.FC<{ a: number; blend: React.CSSProperties["mixBlendMode"]; seed?: number }> = ({ a, blend, seed = 7 }) => (
  <svg width="100%" height="100%" style={{ position: "absolute", inset: 0, mixBlendMode: blend, opacity: a, pointerEvents: "none" }}>
    <filter id={`sg${seed}`}><feTurbulence type="fractalNoise" baseFrequency={0.8} numOctaves={2} seed={seed} /><feColorMatrix type="saturate" values="0" /></filter>
    <rect width="100%" height="100%" filter={`url(#sg${seed})`} />
  </svg>
);

/** 铺底：一张照片压暗染成底色，或者代码画的一层（people 一片小人、grid 一张慢慢移的网格、bars 一排走高的柱子） */
const Bed: React.FC<{ kind: string; d: number; len: number; veil?: number; sharp?: boolean }> = ({ kind, d, len, veil, sharp }) => {
  const b = useBase(); const dark = b.id === "A";
  const fade = <AbsoluteFill style={{ background: `linear-gradient(to top, ${b.bg} 0%, ${b.bg} 27%, transparent 60%)` }} />;
  if (kind === "people") {
    const COLS = 14, ROWS = 20, GX = 80, GY = 76;
    return <AbsoluteFill style={{ opacity: lin(d, 0, 0.3) }}>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, transform: `scale(${interpolate(d, [0, len], [1.16, 1.02], cl)})`, transformOrigin: "50% 35%" }}>
        {Array.from({ length: COLS * ROWS }, (_, i) => { const c = i % COLS, r = Math.floor(i / COLS); const x = c * GX + (r % 2 ? GX / 2 : 0) + 10, y = r * GY + 14;
          const wave = Math.sin((x + y) / 210 - d * 2.1 + rnd(i) * 1.4); const on = wave > 0.6;
          return <g key={i} opacity={on ? (dark ? 0.66 : 0.52) : dark ? 0.26 : 0.17} fill={on ? b.accent : dark ? b.faint : b.ink}><circle cx={x} cy={y} r={11} /><rect x={x - 14} y={y + 14} width={28} height={26} rx={11} /></g>; })}
      </svg>{fade}</AbsoluteFill>;
  }
  if (kind === "bars") {   // 一排一路走高的柱子，讲钱、市值、涨跌时用；每根慢慢长、轻轻呼吸，最右两根是强调色
    const N = 12, bw = 1080 / N;
    return <AbsoluteFill style={{ opacity: lin(d, 0, 0.3) }}>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        {Array.from({ length: N }, (_, i) => { const h = (240 + rnd(i + 3) * 420 + i * 52) * (0.8 + 0.2 * ease(d, 0.05 + i * 0.05, 0.9) + 0.03 * Math.sin(d * 1.3 + i)); const on = i === N - 1 || i === N - 4;
          return <rect key={i} x={i * bw + 12} y={1420 - h} width={bw - 24} height={h} fill={on ? b.accent : dark ? b.faint : b.ink} opacity={on ? (dark ? 0.5 : 0.38) : dark ? 0.22 : 0.1} />; })}
      </svg>{fade}</AbsoluteFill>;
  }
  if (kind === "grid") {
    const off = (d * 26) % 90;
    return <AbsoluteFill style={{ opacity: lin(d, 0, 0.3) }}>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        {Array.from({ length: 15 }, (_, i) => <line key={`v${i}`} x1={i * 90 - off} x2={i * 90 - off} y1={0} y2={1920} stroke={dark ? b.rule : b.faint} strokeWidth={i % 4 === 0 ? 3 : 1.5} />)}
        {Array.from({ length: 24 }, (_, i) => <line key={`h${i}`} x1={0} x2={1080} y1={i * 90 - off} y2={i * 90 - off} stroke={dark ? b.rule : b.faint} strokeWidth={i % 4 === 0 ? 3 : 1.5} />)}
      </svg>{fade}</AbsoluteFill>;
  }
  const v = veil ?? (dark ? 0.68 : 0.84);
  const alt = /#2$/.test(kind);   // 同一张照片的第二种裁法：镜像、推近（全片只有一张照片可铺时，相邻两句不至于一模一样）
  return <AbsoluteFill>
    <Img src={src(kind.replace(/#\d+$/, ""))} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: alt ? "50% 26%" : "50% 8%", filter: `grayscale(1) contrast(1.15) blur(${sharp ? 2 : 11}px)`, transform: `${alt ? "scaleX(-1) " : ""}scale(${interpolate(d, [0, len], [1.14, 1.04], cl) * (alt ? 1.4 : 1)})` }} />
    <AbsoluteFill style={{ background: b.bg, opacity: v }} />{fade}</AbsoluteFill>;
};

/** 整屏底。bed=false：这个镜头自己已经铺满了（地图、卫星、人群），不再铺底；veil：铺底照片盖多厚（越小照片越显） */
export const Ground: React.FC<{ children?: React.ReactNode; bed?: boolean; veil?: number; img?: string }> = ({ children, bed = true, veil, img }) => {
  const b = useBase(); const sh = useShot();
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  if (!sh) return <AbsoluteFill style={{ background: b.bg, overflow: "hidden" }}>{children}{b.grain ? <Grain a={b.grain} blend={b.grainBlend} /> : null}</AbsoluteFill>;
  const d = f / fps, len = Math.max(2, sh.len);
  let bump = 0, dy = 0;   // 有东西砸下来的那一刻，镜头顶一下、抖一下
  for (const at of sh.hits) { const t = d - at; if (t >= 0 && t < 0.26) { const k = 1 - t / 0.26; bump += 0.012 * k; dy += Math.sin(t * 70) * 9 * k; } }
  const cam = interpolate(d, [0, len], [1, 1.04], cl) + bump;
  return <AbsoluteFill style={{ background: b.bg, overflow: "hidden" }}>
    {bed && (img || sh.bed) ? <Bed kind={img || sh.bed!} d={d} len={len} veil={veil} sharp={Boolean(img)} /> : null}
    <AbsoluteFill style={{ transform: `translateY(${dy}px) scale(${cam})`, transformOrigin: "50% 40%" }}>{children}</AbsoluteFill>
    {b.grain ? <Grain a={b.grain} blend={b.grainBlend} /> : null}
  </AbsoluteFill>;
};

/** 一件原件（新闻图、网页截图）。网页截图（路径里有 shots/）在网点底座上印成影印件，照片印成网点 */
export const Ev: React.FC<{ d: number; img: string; x: number; y: number; w: number; h: number; at?: number; fy?: number; rot?: number; dim?: number; caption?: string }> =
  ({ d, img, x, y, w, h, at = 0, fy = 0, rot = 0, dim = 1, caption }) => {
  const b = useBase(); const sh = useShot();
  const shot = img.includes("shots/");
  let e = enterStyle(b, d, at, "50% 50%"); if (!e) return null;
  const flip = sh && shot && (b.enter === "cut" || b.enter === "slam") ? 1 - out3(lin(d, at, 0.42)) : 0;   // 截图像一张纸从下面翻上来
  if (sh && shot && (b.enter === "cut" || b.enter === "slam")) e = { opacity: Math.min(1, lin(d, at, 0.14) * 1.2) };
  const kb = sh ? interpolate(d, [0, Math.max(2, sh.len)], [1, shot ? 1.03 : 1.09], cl) : 1;   // 图在框里自己也慢慢推
  const shadow = sh ? (b.id === "A" ? "0 30px 80px rgba(0,0,0,.6)" : "0 22px 54px rgba(0,0,0,.2)") : "";
  const pos = `50% ${fy * 100}%`;
  const r = rot * b.tilt;
  const pic = (filter: string, extra?: React.CSSProperties) => <Img src={src(img)} style={{ width: "100%", height: shot ? "auto" : "100%", objectFit: "cover", objectPosition: pos, display: "block", filter, transform: kb !== 1 ? `scale(${kb})` : undefined, ...extra }} />;
  let inner: React.ReactNode, frame: React.CSSProperties = {};
  if (b.photo === "frame") {
    inner = <>{pic("grayscale(1) contrast(1.18) brightness(0.96)")}<Grain a={0.22} blend="overlay" seed={3} />
      <div style={{ position: "absolute", inset: 0, background: "#fff", opacity: (1 - lin(d, at, 0.13)) * 0.85 }} /></>;
    frame = { boxShadow: `0 0 0 1px ${b.rule}`, background: "#000" };
  } else if (b.photo === "plain") {
    inner = pic("grayscale(1) contrast(1.12)");
  } else if (b.photo === "halftone") {
    inner = shot ? pic("grayscale(1) contrast(1.35)", { mixBlendMode: "multiply" }) : (
      <div style={{ position: "relative", width: "100%", height: "100%", overflow: "hidden", background: "#fff", filter: "contrast(30)", mixBlendMode: "multiply" }}>
        <div style={{ position: "absolute", left: -w, top: -h, width: w * 3, height: h * 3, backgroundImage: "radial-gradient(circle, #000 0%, #fff 72%)", backgroundSize: "9px 9px", transform: "rotate(22deg)" }} />
        <Img src={src(img)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", objectPosition: pos, filter: "grayscale(1) brightness(1.08) contrast(1.15) blur(1px)", opacity: 0.5 }} />
      </div>);
    frame = { border: `10px solid ${b.bg}`, boxShadow: `0 0 0 3px ${b.ink}`, background: b.bg };
  } else if (b.photo === "line") {
    inner = pic("none");
    frame = { boxShadow: `0 0 0 2px ${b.ink}`, borderRadius: 6 };
  } else {
    inner = pic("saturate(0.85) contrast(1.02)");
    frame = { boxShadow: `0 0 0 1px ${b.ink}` };
  }
  return <>
    <div style={{ position: "absolute", left: x, top: y, width: w, height: shot ? undefined : h, maxHeight: h, overflow: "hidden", transformOrigin: "50% 100%", ...frame, ...e, opacity: dim * Number(e.opacity ?? 1),
      boxShadow: [frame.boxShadow, shadow].filter(Boolean).join(", ") || undefined,
      transform: [flip ? `perspective(1400px) translateY(${flip * 90}px) rotateX(${flip * 62}deg)` : "", r ? `rotate(${r}deg)` : "", e.transform ?? ""].join(" ").trim() || undefined }}>{inner}</div>
    {caption ? <div style={{ position: "absolute", left: x, top: y + h + 12, width: w, fontFamily: b.mono, fontSize: 26, fontWeight: 500, color: b.mute, ...e }}>{caption}</div> : null}
  </>;
};

/** 来源 / 栏目小标 */
export const Tag: React.FC<{ d: number; text: string; x: number; y: number; at?: number; strong?: boolean }> = ({ d, text, x, y, at = 0, strong }) => {
  const b = useBase(); const e = enterStyle(b, d, at); if (!e) return null;
  const base: React.CSSProperties = { position: "absolute", left: x, top: y, whiteSpace: "nowrap", ...e };
  if (b.id === "A") return <div style={{ ...base, display: "flex", alignItems: "center", gap: 14, fontFamily: b.mono, fontSize: 28, fontWeight: 500, color: b.mute, letterSpacing: 1.5 }}><span style={{ width: 9, height: 26, background: b.accent }} />{text}</div>;
  if (b.id === "B") return <div style={{ ...base, fontFamily: b.mono, fontSize: 30, fontWeight: strong ? 700 : 500, color: b.ink }}>{text}</div>;
  if (b.id === "C") return <div style={{ ...base, background: strong ? b.accent : b.ink, color: b.onAccent, fontFamily: b.mono, fontWeight: 700, fontSize: 28, letterSpacing: 1.5, padding: "5px 14px" }}>{text}</div>;
  if (b.id === "E") return <div style={{ ...base, fontFamily: b.mono, fontSize: 30, fontWeight: 700, color: strong ? b.accent : b.ink, letterSpacing: strong ? 6 : 0 }}>{text}</div>;
  return <div style={{ ...base, fontFamily: b.mono, fontSize: 32, fontWeight: 500, color: strong ? b.accent : b.mute }}>{text}</div>;
};

/** 一条细线（瑞士/报纸的分栏线；其它底座很淡） */
export const Rule: React.FC<{ x: number; y: number; w: number; d: number; at?: number; heavy?: boolean }> = ({ x, y, w, d, at = 0, heavy }) => {
  const b = useBase(); if (d < at) return null;
  const p = b.enter === "cut" ? 1 : ease(d, at, 0.5);
  return <div style={{ position: "absolute", left: x, top: y, width: w * p, height: heavy ? (b.id === "B" ? 3 : 2) : 1.5, background: b.id === "B" || b.id === "E" || b.id === "C" ? b.rule : b.faint }} />;
};

/** Head 怎么断行：只在中文逗号、或后面不是数字的英文逗号处断（「5,380」这种千分位不断） */
export const headLines = (text: string) => {
  const parts = text.split(/，|,(?!\d{3})/).map((t) => t.trim()).filter(Boolean);
  // 最多两行：各镜头的版式都是按「大字最多两行」留的地方。写了两个以上逗号的，从第二段起并成一行（字号会按这行的长度自动收小）
  return parts.length > 2 ? [parts[0], parts.slice(1).join("，")] : parts;
};
/** Head 会把这段字排成几行、多大字号、一共多高。往它下面摆东西时用这个算位置，别写死
 *  （11-30 真跑：图标镜头的小字位置写死，大字一排两行就压在大字上）。 */
export const headBox = (text: string, max: number, w: number, lh = 1.16) => {
  const lines = headLines(text); const fs = fit(lines.reduce((a, t) => (units(t) > units(a) ? t : a), ""), max, w);
  return { lines: lines.length, fs, h: lines.length * fs * lh };
};

/** 我们提炼的大字：逗号断行，hl 那几个字标强调。w 宽度内自动定字号。
 *  在镜头里（有 ShotCtx）：一行一行砸进来，重点用荧光笔扫；main 且这句该压色带时，整条字压在一条强调色带上。 */
export const Head: React.FC<{ d: number; text: string; hl?: string; x: number; y: number; w: number; max?: number; at?: number; hlAt?: number; color?: string; align?: "left" | "center"; lh?: number; main?: boolean; gap?: number }> =
  ({ d, text, hl, x, y, w, max = 150, at = 0, hlAt, color, align = "left", lh = 1.16, main, gap = 0.3 }) => {
  const b = useBase(); const sh = useShot();
  const lines = headLines(text);
  const longest = lines.reduce((a, t) => (units(t) > units(a) ? t : a), "");
  const fs = fit(longest, max, w);
  const origin = align === "center" ? "50% 60%" : "0 60%";
  const base: React.CSSProperties = { position: "absolute", left: x, top: y, width: w, textAlign: align, fontFamily: b.head, fontWeight: b.headWeight, fontSize: fs, lineHeight: lh, letterSpacing: -fs * 0.02 };
  if (!sh) {   // 不在镜头里（封面等）：原来的静态样子
    const e = enterStyle(b, d, at, align === "center" ? "50% 50%" : "0 50%"); if (!e) return null;
    const on = d >= (hlAt ?? at + 0.3);
    const mark = (t: string) => { const i = hl ? t.indexOf(hl) : -1; if (i < 0) return t;
      const st: React.CSSProperties = b.hl === "underline" ? { textDecoration: on ? "underline" : "none", textDecorationColor: b.accent, textDecorationThickness: Math.max(6, fs * 0.08), textUnderlineOffset: fs * 0.14 } : { color: on ? b.accent : undefined };
      return <>{t.slice(0, i)}<span style={st}>{hl}</span>{t.slice(i + (hl ?? "").length)}</>; };
    return <div style={{ ...base, color: color ?? b.ink, ...e }}>{lines.map((t, k) => <div key={k} style={{ whiteSpace: "nowrap" }}>{mark(t)}</div>)}</div>;
  }
  const band = Boolean(main && sh.band);
  if (d < at - (band ? 0.12 : 0)) return null;
  // 荧光笔：主大字砸得早（离第三拍还有 0.6 秒以上）就留到第三拍再扫，给长句子的后半段一样新东西；镜头在那一刻顶一下、声音响一下
  // （时刻和 vidfactory/picture.py 的 hits 同一条式子）。否则字出完紧跟着扫。
  const after = at + (lines.length - 1) * gap + 0.42;
  const sweepAt = hlAt ?? (main && hl && after - 0.42 < sh.t3 - 0.6 ? sh.t3 : after);
  const sp = io3(lin(d, sweepAt, 0.36));
  const mark = (t: string) => { const i = hl ? t.indexOf(hl) : -1; if (i < 0) return t;
    // 荧光笔：强调色从左扫过去，字反白；压在色带上时反过来，扫一块底色出来；报纸底座是一条画出来的粗下划线
    const under = b.hl === "underline" && !band;
    const bar = band ? b.bg : b.accent, ink = band ? b.ink : b.onAccent;
    const st: React.CSSProperties = { backgroundImage: `linear-gradient(${bar}, ${bar})`, backgroundRepeat: "no-repeat", backgroundSize: under ? `${sp * 100}% ${Math.max(8, fs * 0.09)}px` : `${sp * 100}% 86%`, backgroundPosition: under ? "0 96%" : "0 62%",
      color: !under && sp > 0.5 ? ink : undefined, padding: under ? undefined : `0 ${fs * 0.05}px`, margin: under ? undefined : `0 ${-fs * 0.05}px` };
    return <>{t.slice(0, i)}<span style={st}>{hl}</span>{t.slice(i + (hl ?? "").length)}</>; };
  const bp = out3(lin(d, at - 0.12, 0.26));
  return <>
    {band ? <div style={{ position: "absolute", left: -60, top: y - fs * 0.16, width: 1200, height: lines.length * fs * lh + fs * 0.36, background: b.accent, clipPath: `inset(0 ${(1 - bp) * 100}% 0 0)`, transform: `rotate(${-2 * (b.tilt || 0.4)}deg)` }} /> : null}
    <div style={{ ...base, color: band ? b.onAccent : color ?? b.ink }}>
      {lines.map((t, k) => { const e = hitStyle(b, d, at + k * gap, origin);
        return <div key={k} style={{ whiteSpace: "nowrap", ...(e ?? { visibility: "hidden" }) }}>{mark(t)}</div>; })}
    </div>
  </>;
};

/** 一行说明字（正文档） */
export const Body: React.FC<{ d: number; text: string; x: number; y: number; w: number; size?: number; at?: number; color?: string; weight?: number }> = ({ d, text, x, y, w, size = 44, at = 0, color, weight = 500 }) => {
  const b = useBase(); const e = enterStyle(b, d, at); if (!e) return null;
  return <div style={{ position: "absolute", left: x, top: y, width: w, fontFamily: b.body, fontWeight: weight, fontSize: size, lineHeight: 1.4, color: color ?? b.ink, ...e }}>{text}</div>;
};

/** 特大数字（单位小一号）。在镜头里：开头是数字的会从 0 跳到这个数，跳到了顶一下 */
export const Num: React.FC<{ d: number; value: string; unit?: string; x: number; y: number; w: number; max?: number; at?: number; color?: string; align?: "left" | "center"; count?: boolean }> =
  ({ d, value, unit = "", x, y, w, max = 380, at = 0, color, align = "left", count = true }) => {
  const b = useBase(); const sh = useShot();
  const e = sh ? hitStyle(b, d, at, align === "center" ? "50% 70%" : "0 70%") : enterStyle(b, d, at, "0 70%"); if (!e) return null;
  const fs = fit(value + (unit ? "一" : ""), max, w);
  let shown = value, pop = 1;
  const m = sh && count ? /^([-+−]?)(\d[\d,]*)(\.\d+)?(.*)$/.exec(value) : null;
  if (m) {   // 0.9 秒内跳到位；小数位数、千分位照原样
    const target = Number((m[2] + (m[3] ?? "")).replace(/,/g, "")); const dec = m[3] ? m[3].length - 1 : 0;
    const p = out3(lin(d, at + 0.05, 0.9));
    if (p < 1 && target > 0) { const cur = target * p; const txt = dec ? cur.toFixed(dec) : Math.round(cur).toString();
      shown = m[1] + (m[2].includes(",") ? Number(txt).toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec }) : txt) + m[4]; }
    else pop = 1 + 0.07 * (1 - out3(lin(d, at + 0.95, 0.22)));
  }
  return <div style={{ position: "absolute", left: x, top: y, width: w, textAlign: align, whiteSpace: "nowrap", fontFamily: b.num, fontWeight: b.numWeight, fontSize: fs, lineHeight: 1, letterSpacing: fs * b.numSpacing, color: color ?? b.ink, fontVariantNumeric: "tabular-nums", ...e,
    transform: [e.transform ?? "", pop !== 1 ? `scale(${pop})` : ""].join(" ").trim() || undefined }}>
    {shown}{unit ? <span style={{ fontFamily: b.head, fontWeight: b.headWeight, fontSize: fs * 0.5, letterSpacing: 0, marginLeft: fs * 0.05 }}>{unit}</span> : null}
  </div>;
};

/** 章：结论两三个字（原来的红章 / note / stamp）。在镜头里是盖下来的：从大缩到位 */
export const Badge: React.FC<{ d: number; text: string; x?: number; y: number; at?: number; r?: number }> = ({ d, text, x = 72, y, at = 0, r }) => {
  const b = useBase(); const sh = useShot();
  const e = enterStyle(b, d, at); if (!e) return null;
  const t = lin(d, at, 0.16);
  const punch: React.CSSProperties = sh ? { transform: `scale(${1.7 - 0.7 * out3(t)})`, opacity: Math.min(1, t * 4) } : e;
  const st: React.CSSProperties = { whiteSpace: "nowrap", fontSize: sh ? 46 : 40, fontWeight: 700 };
  let inner: React.ReactNode;
  if (b.id === "A") inner = <div style={{ ...st, border: sh ? `4px solid ${b.accent}` : `2px dashed ${b.faint}`, background: sh ? "rgba(11,12,14,.78)" : undefined, padding: "6px 20px", fontFamily: sh ? b.head : b.mono, fontSize: sh ? 44 : 32, color: sh ? b.accent : b.mute, letterSpacing: 1, transform: sh ? "rotate(-3deg)" : undefined }}>{text}</div>;
  else if (b.id === "B") inner = <div style={{ ...st, background: b.ink, color: b.bg, padding: "16px 28px", fontFamily: b.head }}>{text}</div>;
  else if (b.id === "C") inner = <div style={{ ...st, background: b.accent, color: b.onAccent, padding: "8px 22px", fontFamily: b.head, fontWeight: 900, transform: "rotate(-4deg)" }}>{text}</div>;
  else if (b.id === "E") inner = <div style={{ ...st, border: `${sh ? 3 : 1.5}px solid ${sh ? b.accent : b.ink}`, background: sh ? b.bg : undefined, padding: "4px 16px", fontFamily: fontStackOf(b), fontSize: sh ? 38 : 30, fontWeight: sh ? 700 : 500, color: sh ? b.accent : b.ink }}>{text}</div>;
  else inner = <div style={{ ...st, background: b.accent, color: b.onAccent, padding: "6px 26px", borderRadius: 40, fontFamily: b.head, fontSize: sh ? 40 : 34 }}>{text}</div>;
  return <div style={{ position: "absolute", ...(r !== undefined ? { right: 1080 - r } : { left: x }), top: y, ...punch, transformOrigin: r !== undefined ? "70% 50%" : "30% 50%" }}>{inner}</div>;
};
const fontStackOf = (b: Base) => (b.id === "E" ? `"Noto Sans SC", sans-serif` : b.body);

/** 圈出重点：一个画出来的圈（A/C/D）或一个框（B/E） */
export const Mark: React.FC<{ d: number; x: number; y: number; w: number; h: number; at?: number }> = ({ d, x, y, w, h, at = 0 }) => {
  const b = useBase(); if (d < at) return null;
  const p = ease(d, at, 0.45);
  const sw = b.id === "C" ? 12 : b.id === "D" ? 6 : b.id === "B" ? 10 : b.id === "E" ? 4 : 7;
  return <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
    {b.id === "B" || b.id === "E"
      ? <rect x={x} y={y} width={w} height={h} fill="none" stroke={b.accent} strokeWidth={sw} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />
      : <ellipse cx={x + w / 2} cy={y + h / 2} rx={w / 2 + 16} ry={h / 2 + 12} fill="none" stroke={b.accent} strokeWidth={sw} transform={`rotate(-3 ${x + w / 2} ${y + h / 2})`} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />}
  </svg>;
};

/** 一块实色底（反白字用） */
export const Block: React.FC<{ d: number; x: number; y: number; w: number; h: number; bg: string; at?: number; children?: React.ReactNode; rot?: number }> = ({ d, x, y, w, h, bg, at = 0, children, rot = 0 }) => {
  const b = useBase(); const e = enterStyle(b, d, at); if (!e) return null;
  const tf = [rot * b.tilt ? `rotate(${rot * b.tilt}deg)` : "", e.transform ?? ""].join(" ").trim();
  return <div style={{ position: "absolute", left: x, top: y, width: w, height: h, background: bg, ...e, transform: tf || undefined }}>{children}</div>;
};
