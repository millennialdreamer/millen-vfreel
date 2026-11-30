import { CREDIT_PREFIX } from "../lib/fonts";
// 镜头类型（2026-11-28）：每种只管「这句在干嘛」，长什么样全由当前底座（bases.ts）决定。
// 字段和旧剪贴本模板（explain/vtplA.tsx、vtplPlus.tsx）完全一样，所以旧剧本的 visual 换个底座就能直接渲。
// 坐标 1080×1920；主体在 x 72–1008、y 180–1340，下面留给字幕。
// 11-29 画面升级：主体放大到占满字幕以上的大半屏；第二拍、第三拍的默认时间跟句长走（useShot 的 t2 / t3），不再全挤在第 1 秒。
import React from "react";
import { AbsoluteFill, Img, interpolate } from "remotion";
import { Badge, Block, Body, Ev, Ground, Head, LONG, Mark, Num, Rule, Tag, ease, enterStyle, fit, headBox, hitStyle, lin, spread, src, units, useBase, useBeat, useShot } from "./parts";

const X0 = 72, W = 936;
const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
type D = { d: number; heat?: string };

// ── 开场：满屏新闻原图，第 0 帧就完整（封面、刷到的第一眼都是它） ──
export const Opener: React.FC<D & { src: string; headline: string; kicker?: string; credit: string }> = ({ d, src: s, headline, kicker, credit }) => {
  const b = useBase();
  const push = interpolate(d, [0, 8], [1, 1.08], cl);
  const fs = fit(headline.split(/[，,\s]/).reduce((a, t) => (units(t) > units(a) ? t : a), ""), 120, W - 40);
  const lines = headline.split(/[，,\s]+/).filter(Boolean);
  const head = <div style={{ fontFamily: b.head, fontWeight: b.headWeight, fontSize: fs, lineHeight: 1.14, letterSpacing: -fs * 0.02 }}>{lines.map((t, i) => <div key={i} style={{ whiteSpace: "nowrap" }}>{t}</div>)}</div>;
  const hgt = lines.length * fs * 1.14;
  const top = 1330 - hgt;
  let card: React.ReactNode;
  if (b.id === "A") card = <div style={{ position: "absolute", left: X0, top, color: b.ink, borderLeft: `10px solid ${b.accent}`, paddingLeft: 24 }}>{head}</div>;
  else if (b.id === "B") card = <div style={{ position: "absolute", left: 0, right: 0, top: top - 60, bottom: 0, background: b.bg, padding: `40px ${X0}px 0`, color: b.ink, boxSizing: "border-box" }}>{head}</div>;
  else if (b.id === "C") card = <div style={{ position: "absolute", left: -40, top: top - 40, background: b.accent, color: b.onAccent, padding: `24px ${X0 + 40}px 30px`, transform: "rotate(-4deg)", transformOrigin: "0 100%" }}>{head}</div>;
  else card = <div style={{ position: "absolute", left: X0 - 28, top: top - 34, background: b.bg, color: b.ink, padding: "26px 28px 30px", borderRadius: b.id === "D" ? 10 : 0, boxShadow: b.id === "E" ? `0 -6px 0 ${b.ink}` : undefined }}>{head}</div>;
  return <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
    <Img src={src(s)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", transform: `scale(${push})`, filter: b.photo === "frame" || b.photo === "plain" ? "grayscale(0.35) contrast(1.08)" : "contrast(1.05)" }} />
    <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.35) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 45%, rgba(0,0,0,.6) 80%)" }} />
    {kicker ? <div style={{ position: "absolute", left: X0, top: 190, background: b.accent, color: b.onAccent, fontFamily: b.mono, fontWeight: 700, fontSize: 34, padding: "6px 18px", letterSpacing: 1 }}>{kicker}</div> : null}
    {card}
    {credit ? <div style={{ position: "absolute", left: X0, top: 1350, color: b.id === "B" || b.id === "E" || b.id === "D" ? b.mute : "rgba(255,255,255,.78)", fontFamily: b.mono, fontSize: 26 }}>{CREDIT_PREFIX}{credit}</div> : null}
  </AbsoluteFill>;
};

// ① 原件特写：上面一张大原件，下面我们提炼的大字（第二拍砸），章盖在原件右下角（第三拍）
export const Closeup: React.FC<D & { img: string; source?: string; note?: string; noteAt?: number; fy?: number; context?: string; mark?: string; markAt?: number; say?: string; sayHl?: string; sayAt?: number }> =
  ({ d, img, source, note, noteAt, fy = 0, context, mark, markAt, say, sayHl, sayAt }) => {
  const sh = useShot();
  const tS = sayAt ?? sh?.t2 ?? 0.5, tN = noteAt ?? sh?.t3 ?? 0.9, tM = markAt ?? Math.max(0.45, tS - 0.45);
  return <Ground>
    {source ? <Tag d={d} text={source} x={X0} y={190} /> : null}
    <Ev d={d} img={img} x={40} y={250} w={1000} h={560} fy={fy} rot={-1.5} />
    {mark ? <Mark d={d} x={70} y={290} w={940} h={480} at={tM} /> : null}
    {context ? <Ev d={d} img={context} x={X0} y={870} w={300} h={460} rot={4} at={0.15} dim={0.95} /> : null}
    {say ? <Head d={d} text={say} hl={sayHl} x={context ? 410 : X0} y={870} w={context ? 598 : W} max={context ? 140 : 200} at={tS} main /> : null}
    {note ? <Badge d={d} text={note} r={1020} y={756} at={tN} /> : null}
  </Ground>;
};

// ② 两件对比：上一件、下一件，中间一个符号
type Side = { img?: string; title: string; value: string };
export const Compare: React.FC<D & { top: Side; bottom: Side; sign?: string; at?: number }> = ({ d, top, bottom, sign = "≠", at: at0 }) => {
  const b = useBase(); const sh = useShot(); const long = !!sh && sh.len >= LONG && at0 === undefined;   // 长句子：符号在第二拍，下面那行留到第三拍
  const at = at0 ?? (sh ? (long ? sh.t3 : sh.t2) - 0.2 : 1.0), tSign = long ? sh!.t2 - 0.35 : at;
  const row = (s: Side, y: number, t: number, hot: boolean) => <>
    <Tag d={d} text={s.title} x={X0} y={y} at={t} strong={hot} />
    <Num d={d} value={s.value} x={X0} y={y + 64} w={s.img ? 540 : W} max={hot ? 340 : 290} at={t + 0.1} color={hot ? b.accent : undefined} />
    {s.img ? <Ev d={d} img={s.img} x={640} y={y + 20} w={368} h={300} at={t} rot={hot ? 3 : -3} /> : null}
  </>;
  const e = enterStyle(b, d, tSign + 0.35, "50% 50%");
  return <Ground>
    {row(top, 220, 0.05, false)}
    {d >= at + 0.1 ? <div style={{ position: "absolute", left: 0, top: 762, width: 1080, height: 560, background: b.accent, opacity: b.id === "A" ? 0.2 : 0.13, clipPath: `inset(0 ${(1 - ease(d, at + 0.1, 0.4)) * 100}% 0 0)` }} /> : null}
    <Rule d={d} x={X0} y={760} w={W} at={tSign} heavy />
    {e ? <div style={{ position: "absolute", left: X0, top: 686, height: 150, display: "flex", alignItems: "center", ...e }}>
      <div style={{ background: b.id === "A" ? b.bg : b.accent, color: b.id === "A" ? b.accent : b.onAccent, border: b.id === "A" ? `3px solid ${b.accent}` : undefined, minWidth: 150, height: 150, borderRadius: b.id === "C" || b.id === "D" ? 75 : 0, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: b.num, fontWeight: 700, fontSize: 116, padding: "0 20px" }}>{sign}</div>
    </div> : null}
    {row(bottom, 860, at + 0.2, true)}
  </Ground>;
};

// ③ 大数字：一个数从 0 跳上来砸住，第二拍一行说它是什么，第三拍盖章
export const Slam: React.FC<D & { value: string; unit?: string; sub?: string; img?: string; at?: number; stamp?: string; context?: string }> =
  ({ d, value, unit = "", sub, img, at = 0.15, stamp, context }) => {
  const b = useBase(); const sh = useShot(); const pic = img ?? context;
  const tS = sh ? Math.max(at + 1.1, sh.t2) : at + 0.3, tN = sh ? Math.max(tS + 0.7, sh.t3) : at + 0.8;
  // 带图时说明字只有 700–860 这一条地方（下面就是图）：排成两行就把字收小，不让第二行被图盖住（11-30 真跑：L12 第二行被图压掉一半）
  const subMax = pic && sub ? Math.min(96, Math.floor(160 / (headBox(sub, 96, W).lines * 1.16))) : 96;
  return <Ground>
    <Num d={d} value={value} unit={unit} x={X0 - 10} y={pic ? 240 : 330} w={W + 20} max={450} at={at} color={b.id === "B" || b.id === "C" ? b.accent : undefined} />
    {sub ? <Head d={d} text={sub} x={X0} y={pic ? 700 : 830} w={W} max={subMax} at={tS} color={sh ? undefined : b.mute} main /> : null}
    {pic ? <Ev d={d} img={pic} x={40} y={880} w={1000} h={400} rot={-2} at={0.05} dim={img ? 1 : 0.9} /> : null}
    {stamp ? (pic ? <Badge d={d} text={stamp} r={1020} y={1226} at={tN} /> : <Badge d={d} text={stamp} x={X0} y={1090} at={tN} />) : null}
  </Ground>;
};

// ④ 原话：说话人的照片铺满底，原话一行行打出来（第一拍），荧光笔扫关键词（第二拍），我们的结论砸下来（第三拍）
const splitByUnits = (t: string, n: number): string[] => {   // 按字宽平均分成 n 行，尽量在标点后面断
  if (n <= 1) return [t];
  const cs = Array.from(t), per = units(t) / n, out: string[] = []; let cur = "", acc = 0;
  for (let i = 0; i < cs.length; i++) { cur += cs[i]; acc += /[\x00-\x7F]/.test(cs[i]) ? 0.58 : 1;
    const left = cs.length - i - 1, punct = /[，。、；：,.;:！？!?]/.test(cs[i]);
    if (out.length < n - 1 && left > 1 && (acc >= per || (punct && acc >= per * 0.7))) { out.push(cur); cur = ""; acc = 0; } }
  if (cur) out.push(cur);
  return out;
};
export const Quote: React.FC<D & { name: string; meta: string; quote: string; hl?: string; hlAt?: number; img?: string; note?: string; noteAt?: number; say?: string; sayHl?: string; sayAt?: number }> =
  ({ d, name, meta, quote, hl, hlAt, img, note, noteAt, say, sayHl, sayAt }) => {
  const b = useBase(); const sh = useShot();
  const U = units(quote), n = U <= 9 ? 1 : U <= 22 ? 2 : U <= 36 ? 3 : 4;
  const rows = splitByUnits(quote, n);
  const qs = Math.min(104, Math.floor(W / Math.max(...rows.map(units)) / 1.04));
  const Y = 440, LH = qs * 1.3, typed = 0.2 + rows.length * 0.45;
  const tH = hlAt ?? Math.max(typed + 0.15, sh?.t2 ?? 0.8), tS = sayAt ?? Math.max(tH + 0.5, sh?.t3 ?? 1.2), tN = noteAt ?? tS + 0.9;
  const sp = Math.min(1, Math.max(0, (d - tH) / 0.36)); const under = b.hl === "underline";
  const mark = (t: string) => { const i = hl ? t.indexOf(hl) : -1; if (i < 0) return t;
    const st: React.CSSProperties = { backgroundImage: `linear-gradient(${b.accent}, ${b.accent})`, backgroundRepeat: "no-repeat", backgroundSize: under ? `${sp * 100}% ${Math.max(7, qs * 0.09)}px` : `${sp * 100}% 86%`, backgroundPosition: under ? "0 96%" : "0 62%",
      color: !under && sp > 0.5 ? b.onAccent : undefined, padding: under ? undefined : `0 ${qs * 0.05}px`, margin: under ? undefined : `0 ${-qs * 0.05}px` };
    return <>{t.slice(0, i)}<span style={st}>{hl}</span>{t.slice(i + (hl ?? "").length)}</>; };
  const sayY = Math.max(880, Y + rows.length * LH + 70);
  return <Ground img={img} veil={img ? (b.id === "A" ? 0.52 : 0.74) : undefined}>
    <Tag d={d} text={`${name} · ${meta}`} x={X0} y={190} strong />
    {d >= 0.03 ? <div style={{ position: "absolute", left: 52, top: 236, fontFamily: "Georgia, serif", fontWeight: 900, fontSize: 280, lineHeight: 1, color: b.accent, opacity: lin(d, 0.03, 0.12) }}>“</div> : null}
    <div style={{ position: "absolute", left: X0, top: Y, width: W, fontFamily: b.head, fontWeight: b.headWeight, fontSize: qs, lineHeight: 1.3, letterSpacing: -qs * 0.015, color: b.ink }}>
      {rows.map((t, k) => <div key={k} style={{ whiteSpace: "nowrap", clipPath: `inset(-12% ${(1 - lin(d, 0.2 + k * 0.45, 0.45)) * 100}% -12% -3%)` }}>{mark(t)}</div>)}
    </div>
    {say ? <Head d={d} text={say} hl={sayHl} x={X0} y={sayY} w={W} max={sayY > 980 ? 150 : 184} at={tS} main /> : null}
    {note ? <Badge d={d} text={note} r={1020} y={Math.min(1262, sayY - 86)} at={tN} /> : null}
  </Ground>;
};

// ⑤ 三步：三个词顶天立地一个个砸下来，最后一个砸完，前面的暗下去，色带擦过最后一个
type Step = { img?: string; label: string; big?: string };
export const Steps: React.FC<D & { steps: Step[]; gap?: number }> = ({ d, steps, gap: gap0 }) => {
  const b = useBase(); const sh = useShot(); const ss = steps.slice(0, 3); const n = ss.length;
  const H = n >= 3 ? 356 : 440, Y = n >= 3 ? 236 : 300;
  const gap = gap0 ?? spread(sh, n, 0.2, 0.7, 0.5);
  const tEnd = 0.2 + (n - 1) * gap + 0.55;   // 最后一个砸完半秒，前面的暗下去
  const dim = n > 1 ? lin(d, tEnd, 0.3) : 0, bp = n > 1 ? ease(d, tEnd, 0.28) : 0;
  return <Ground>
    {ss.map((s, i) => { const at = 0.2 + i * gap, y = Y + i * H, last = i === n - 1 && n > 1;
      if (d < at - 0.15) return null;
      const word = s.big ?? s.label, room = s.img ? 400 : W - 236;
      const fs = fit(word, 270, room), lit = last && dim > 0.5;
      const e = hitStyle(b, d, at, "0 60%");
      // 最后一步的红条：有小字时条要盖到小字下沿以下，不然小字一半在红底一半在纸上（真跑时三句都这样）
      return <React.Fragment key={i}>
        {last ? <div style={{ position: "absolute", left: -60, top: y - 24, width: 1200, height: Math.max(fs * 1.2, 250) + (s.big && s.big !== s.label ? 104 : 0), background: b.accent, clipPath: `inset(0 ${(1 - bp) * 100}% 0 0)`, transform: `rotate(${-2 * (b.tilt || 0.4)}deg)` }} /> : null}
        <div style={{ opacity: last ? 1 : 1 - dim * 0.66 }}>
          {d >= at ? <div style={{ position: "absolute", left: X0 - 10, top: y - 4, width: 200, fontFamily: b.num, fontWeight: 800, fontSize: 250, lineHeight: 1, color: "transparent", WebkitTextStroke: `4px ${lit ? b.onAccent : b.id === "A" ? b.faint : b.mute}` }}>{i + 1}</div> : null}
          {e ? <div style={{ position: "absolute", left: X0 + 230, top: y + (250 - fs) / 2 - 10, whiteSpace: "nowrap", fontFamily: b.head, fontWeight: b.headWeight, fontSize: fs, lineHeight: 1.05, letterSpacing: -fs * 0.02, color: lit ? b.onAccent : b.ink, ...e }}>{word}</div> : null}
          {s.big && s.big !== s.label ? <Body d={d} text={s.label} x={X0 + 236} y={y + 250} w={room} size={42} weight={600} at={at + 0.2} color={lit ? b.onAccent : b.mute} /> : null}
          {s.img ? <Ev d={d} img={s.img} x={650} y={y + 4} w={370} h={250} at={at} rot={i % 2 ? 3 : -3} /> : null}
        </div>
      </React.Fragment>; })}
  </Ground>;
};

// ⑥ 几张原件 + 一个大问题
export const Mosaic: React.FC<D & { imgs: string[]; text: string; at?: number }> = ({ d, imgs, text, at: at0 }) => {
  const sh = useShot(); const long = !!sh && sh.len >= LONG && at0 === undefined;   // 长句子：图一张张慢慢贴，结论留到第三拍
  const at = at0 ?? (sh ? (long ? sh.t3 - 0.15 : Math.max(0.6, sh.t2 - 0.15)) : 0.6);
  const b = useBase(); const n = Math.max(1, Math.min(4, imgs.length)); const cellN = n === 3 ? 4 : n;
  const step = long ? Math.min(0.6, Math.max(0.16, (at - 0.1) / cellN)) : 0.16;
  const cells = n === 1 ? [[X0, 200, W, 760]] : n === 2 ? [[X0, 200, W, 370], [X0, 590, W, 370]] : [[X0, 200, 458, 370], [X0 + 478, 200, 458, 370], [X0, 590, 458, 370], [X0 + 478, 590, 458, 370]];
  const bandBg = b.id === "A" ? b.accent : b.ink, bandFg = b.id === "A" ? b.onAccent : b.bg;
  return <Ground bed={false}>
    {cells.slice(0, n === 3 ? 4 : n).map((c, i) => <Ev key={i} d={d} img={imgs[i % imgs.length]} x={c[0]} y={c[1]} w={c[2]} h={c[3]} at={i * step} rot={[-3, 2, 3, -2][i]} />)}
    <Block d={d} x={b.id === "C" ? -40 : 0} y={1000} w={b.id === "C" ? 1160 : 1080} h={360} bg={bandBg} at={at} rot={-3} />
    <Head d={d} text={text} x={X0} y={1040} w={W} max={text.split(/[，,]/).length > 1 ? 120 : 150} at={at + 0.1} color={bandFg} />
  </Ground>;
};

// ⑦ 时间线：一根竖线，节点一个个钉上
type Evt = { date: string; label: string; hot?: boolean };
export const Timeline: React.FC<D & { events: Evt[]; title?: string; at?: number; gap?: number }> = ({ d, events, title, at = 0.1, gap: gap0 }) => {
  const b = useBase(); const sh = useShot(); const ev = events.slice(0, 5), n = ev.length; const gap = gap0 ?? spread(sh, n, at, 0.8);
  const y0 = 360, y1 = n <= 2 ? 930 : n === 3 ? 1120 : 1250, step = n > 1 ? (y1 - y0) / (n - 1) : 0, LX = X0 + 24, ds = n <= 2 ? 60 : n === 3 ? 50 : 42;
  const p = ease(d, at, Math.max(0.4, (n - 1) * gap + 0.2));
  // 每条事件的字不能伸到下一条的日期里：这条用逗号断成两行时，按两条之间剩下的高度把字收小
  const labelMax = (e: { label: string; hot?: boolean }, i: number) => {
    const base = (n <= 2 ? 200 : n === 3 ? 136 : n === 4 ? 104 : 86) * (e.hot ? 1 : 0.84);
    if (i >= n - 1 || !step) return base;
    return Math.min(base, Math.floor((step - 12 - ds - 16) / (headBox(e.label, base, W - 110).lines * 1.16)));
  };
  return <Ground>
    {title ? <Tag d={d} text={title} x={X0} y={196} strong /> : null}
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <line x1={LX} x2={LX} y1={y0} y2={y0 + (y1 - y0) * p} stroke={b.id === "A" ? b.rule : b.ink} strokeWidth={b.id === "C" ? 10 : 4} />
    </svg>
    {ev.map((e, i) => { const t = at + i * gap, y = n > 1 ? y0 + i * step : (y0 + y1) / 2; if (d < t) return null;
      const k = interpolate(d - t, [0, 0.12, 0.2], [0, 1.2, 1], cl);
      return <React.Fragment key={i}>
        <div style={{ position: "absolute", left: LX - 20, top: y - 20, width: 40, height: 40, borderRadius: b.id === "B" || b.id === "E" ? 0 : 20, background: e.hot ? b.accent : b.id === "A" ? b.ink : b.ink, transform: `scale(${k})` }} />
        <div style={{ position: "absolute", left: LX + 60, top: y - 30 - ds, fontFamily: b.mono, fontWeight: 700, fontSize: ds, lineHeight: 1, color: e.hot ? b.accent : b.mute, opacity: lin(d, t, 0.15) }}>{e.date}</div>
        <Head d={d} text={e.label} x={LX + 60} y={y - 18} w={W - 110} max={labelMax(e, i)} at={t + 0.08} color={e.hot ? b.accent : undefined} />
      </React.Fragment>; })}
  </Ground>;
};

// ⑧ 折线：show 画到第几个点，from 之前的开场就画好（接上一句）
type Pt = { x: string; y: number };
export const Line: React.FC<D & { points: Pt[]; show?: number; from?: number; title?: string; big?: string; bigAt?: number; dur?: number; at?: number; stamp?: string; stampAt?: number; img?: string; unit?: string }> =
  ({ d, points, show, from = 1, title, big, bigAt: bigAt0, dur: dur0, at = 0.1, stamp, stampAt, img, unit = "" }) => {
  const b = useBase(); const sh = useShot();
  const dur = dur0 ?? (sh ? Math.min(2.2, Math.max(1.2, sh.t3 - 0.3)) : 1.2), bigAt = bigAt0 ?? at + dur + 0.1;
  const n = Math.min(points.length, show ?? points.length);
  const gx0 = X0 + 60, gx1 = X0 + W - 60, gy0 = 620, gy1 = 1170;
  const vs = points.map((q) => q.y), lo = Math.min(...vs), hi = Math.max(...vs), pad = (hi - lo) * 0.18 || 1;
  const X = (i: number) => gx0 + (points.length > 1 ? (i / (points.length - 1)) * (gx1 - gx0) : 0);
  const Y = (v: number) => gy1 - ((v - (lo - pad)) / (hi - lo + 2 * pad)) * (gy1 - gy0);
  const pts = points.map((q, i) => [X(i), Y(q.y)] as const);
  const f0 = Math.max(0, Math.min(from, n) - 1);
  const pr = ease(d, at, dur);
  const lens = pts.slice(1).map((q, i) => Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1]));
  let left = pr * lens.slice(f0, n - 1).reduce((a, c) => a + c, 0), tip: readonly [number, number] = pts[f0], reached = f0;
  for (let i = f0; i < n - 1; i++) { if (left >= lens[i]) { left -= lens[i]; reached = i + 1; tip = pts[i + 1]; continue; }
    const u = lens[i] ? left / lens[i] : 1; tip = [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u]; break; }
  const path = (a: number, z: number, end?: readonly [number, number]) => [...pts.slice(a, z + 1), ...(end ? [end] : [])].map((q, i) => `${i ? "L" : "M"}${q[0]},${q[1]}`).join("");
  const sw = b.id === "C" ? 18 : b.id === "A" || b.id === "B" ? 13 : 9;
  const gridC = b.id === "A" ? b.rule : b.faint;
  return <Ground>
    {title ? <Tag d={d} text={title} x={X0} y={196} strong /> : null}
    {big ? <Num d={d} value={big} x={X0 - 6} y={254} w={img ? 560 : W} max={260} at={bigAt} color={b.accent} /> : null}
    {img ? <Ev d={d} img={img} x={660} y={250} w={348} h={250} rot={4} /> : null}
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {[0, 0.25, 0.5, 0.75, 1].map((k) => <line key={k} x1={gx0} x2={gx1} y1={gy0 + (gy1 - gy0) * k} y2={gy0 + (gy1 - gy0) * k} stroke={k === 1 ? (b.id === "A" ? b.mute : b.ink) : gridC} strokeWidth={k === 1 ? 3 : 1.5} />)}
      {f0 > 0 ? <path d={`${path(0, f0)} L${pts[f0][0]},${gy1} L${pts[0][0]},${gy1} Z`} fill={b.id === "A" ? b.mute : b.ink} opacity={0.14} /> : null}
      {f0 > 0 ? <path d={path(0, f0)} fill="none" stroke={b.id === "A" ? b.mute : b.ink} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round" /> : null}
      {d >= at ? <path d={`${path(f0, reached, tip)} L${tip[0]},${gy1} L${pts[f0][0]},${gy1} Z`} fill={b.accent} opacity={0.34} /> : null}
      {d >= at ? <path d={path(f0, reached, tip)} fill="none" stroke={b.accent} strokeWidth={sw + 2} strokeLinecap="round" strokeLinejoin="round" /> : null}
      {pts.slice(0, n).map((q, i) => (i <= Math.max(f0, reached) && d >= (i <= f0 ? 0 : at)) ? <circle key={i} cx={q[0]} cy={q[1]} r={sw + 4} fill={i === reached && i > f0 ? b.accent : b.id === "A" ? b.ink : b.ink} stroke={b.bg} strokeWidth={4} /> : null)}
    </svg>
    {points.slice(0, n).map((q, i) => (i <= Math.max(f0, reached) && d >= (i <= f0 ? 0 : at)) ? <React.Fragment key={i}>
      <div style={{ position: "absolute", left: X(i) - 90, width: 180, top: gy1 + 22, textAlign: "center", fontFamily: b.mono, fontWeight: 600, fontSize: 40, color: b.mute }}>{q.x}</div>
      {(() => { const sz = i === reached ? 76 : 50, hotPt = i === reached && i > f0;
        const valley = i > 0 && q.y < points[i - 1].y && (i === points.length - 1 || q.y <= points[i + 1].y);
        const below = valley && pts[i][1] + 28 + sz * 1.15 < gy1 - 6;          // 低点的数放点下面；会压到横轴日期就不放下面
        const right = valley && !below && X(i) + 30 + 290 < 1080 - 24;          // 改放点的右边（线是从左上下来的，上面会压线）
        return <div style={{ position: "absolute", left: right ? X(i) + 30 : Math.min(1080 - 24 - 280, Math.max(24, X(i) - 140)), width: 280, top: right ? pts[i][1] - sz * 0.62 : pts[i][1] + (below ? 28 : hotPt || i === reached ? -108 : -80),
          textAlign: right ? "left" : "center", fontFamily: b.num, fontWeight: 700, fontSize: sz, color: hotPt ? b.accent : b.ink }}>{q.y}{unit}</div>; })()}
    </React.Fragment> : null)}
    {stamp ? <Badge d={d} text={stamp} x={X0} y={1270} at={stampAt ?? bigAt + 0.6} /> : null}
  </Ground>;
};

// ⑨ 天平：两边谁压过谁
export const Balance: React.FC<D & { left: string; right: string; tilt?: "none" | "left" | "right"; at?: number; say?: string; sayHl?: string; sayAt?: number }> =
  ({ d, left, right, tilt = "none", at = 0.3, say, sayHl, sayAt }) => {
  const b = useBase(); const tSay = useBeat(sayAt, 2, 0.1);
  const target = tilt === "right" ? 14 : tilt === "left" ? -14 : 0;
  const ang = tilt === "none" ? Math.sin(d * 2.2) * 1.2 : target * interpolate(d - at, [0, 0.35, 0.55, 0.8], [0, 1.1, 0.96, 1], cl);
  const cx = 540, cy = 760, L = 330, r = (ang * Math.PI) / 180;
  const ends = [[cx - L * Math.cos(r), cy - L * Math.sin(r)], [cx + L * Math.cos(r), cy + L * Math.sin(r)]] as const;
  const ink = b.id === "A" ? b.ink : b.ink, sw = b.id === "D" ? 6 : b.id === "C" ? 26 : b.id === "E" ? 5 : 14;
  const pan = (k: 0 | 1, text: string) => { const [ex, ey] = ends[k]; const win = (k === 1 && tilt === "right") || (k === 0 && tilt === "left");
    const fs = fit(text, 96, 360);
    return <React.Fragment key={k}>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <line x1={ex} y1={ey} x2={ex - 140} y2={ey + 200} stroke={ink} strokeWidth={Math.max(3, sw / 3)} />
        <line x1={ex} y1={ey} x2={ex + 140} y2={ey + 200} stroke={ink} strokeWidth={Math.max(3, sw / 3)} />
        <line x1={ex - 180} y1={ey + 200} x2={ex + 180} y2={ey + 200} stroke={ink} strokeWidth={sw} strokeLinecap="round" />
      </svg>
      <div style={{ position: "absolute", left: Math.min(Math.max(ex, 240), 840) - 220, width: 440, top: ey + 230, display: "flex", justifyContent: "center" }}>
        <div style={{ background: win ? b.accent : b.id === "A" ? b.card : "transparent", color: win ? b.onAccent : b.ink, border: win ? undefined : `${b.id === "C" ? 4 : 2}px solid ${b.id === "A" ? b.rule : b.ink}`,
          padding: "8px 22px", fontFamily: b.head, fontWeight: b.headWeight, fontSize: fs, whiteSpace: "nowrap", borderRadius: b.id === "D" ? 12 : 0 }}>{text}</div>
      </div>
    </React.Fragment>; };
  return <Ground>
    {say ? <Head d={d} text={say} hl={sayHl} x={X0} y={200} w={W} max={150} at={tSay} main /> : null}
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <path d={`M${cx},${cy + 10} L${cx - 130},${cy + 520} L${cx + 130},${cy + 520} Z`} fill={b.id === "D" || b.id === "E" ? "none" : ink} stroke={ink} strokeWidth={b.id === "D" || b.id === "E" ? sw : 0} strokeLinejoin="round" />
      <line x1={cx - 240} x2={cx + 240} y1={cy + 530} y2={cy + 530} stroke={ink} strokeWidth={Math.max(sw, 8)} strokeLinecap="round" />
      <line x1={ends[0][0]} y1={ends[0][1]} x2={ends[1][0]} y2={ends[1][1]} stroke={ink} strokeWidth={sw + 6} strokeLinecap="round" />
      <circle cx={cx} cy={cy} r={22} fill={b.accent} />
    </svg>
    {pan(0, left)}{pan(1, right)}
  </Ground>;
};

// ⑩ 点阵：100 格按 a:b 上色
export const Dots: React.FC<D & { a: { n: number; label: string }; b: { n: number; label: string }; at?: number }> = ({ d, a, b: bb, at = 0.2 }) => {
  const b = useBase();
  const ka = Math.round((100 * a.n) / (a.n + bb.n));
  const S = 86, x0 = 540 - S * 4.5, y0 = 470;
  const f = (v: number) => v.toLocaleString("zh-CN");
  const sq = b.id === "B" || b.id === "E";
  return <Ground>
    <Head d={d} text={`${a.label} ${f(a.n)}`} x={X0} y={220} w={W} max={Math.min(110, Math.floor(202 / (headBox(`${a.label} ${f(a.n)}`, 110, W).lines * 1.16)))} at={0.05} color={b.accent} />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {Array.from({ length: 100 }, (_, i) => { const row = Math.floor(i / 10), col = i % 10; const t = at + row * 0.06 + col * 0.012;
        const k = interpolate(d - t, [0, 0.12, 0.2], [0, 1.15, 1], cl); const on = i < ka;
        const fill = on ? b.accent : b.id === "A" ? b.faint : b.id === "D" ? "none" : b.ink;
        return sq ? <rect key={i} x={x0 + col * S - 32 * k} y={y0 + row * S - 32 * k} width={64 * k} height={64 * k} fill={fill} />
          : <circle key={i} cx={x0 + col * S} cy={y0 + row * S} r={32 * k} fill={fill} stroke={b.id === "D" && !on ? b.ink : "none"} strokeWidth={4} />; })}
    </svg>
    <Head d={d} text={`${bb.label} ${f(bb.n)}`} x={X0} y={1290} w={W} max={80} at={at + 1.0} />
  </Ground>;
};

// ⑪ 柱子：重点一根柱 + 参考虚线
type Bar = { label: string; value: number };
export const Bars: React.FC<D & { bars: Bar[]; show?: number; from?: number; hi?: number; line?: number; lineLabel?: string; title?: string; stamp?: string; at?: number; fmt?: "wanyi" | "raw" }> =
  ({ d, bars, show, from = 0, hi, line, lineLabel, title, stamp, at = 0.1, fmt = "wanyi" }) => {
  const b = useBase();
  const n = Math.min(bars.length, show ?? bars.length);
  const base = 1180, top = 460;
  const maxV = Math.max(...bars.map((q) => q.value), line ?? 0) * 1.08;
  const H = (v: number) => (v / maxV) * (base - top);
  const bw = Math.min(190, (W - 80) / bars.length - 40), gap = (W - 80 - bw * bars.length) / Math.max(1, bars.length - 1);
  const X = (i: number) => X0 + 40 + i * (bw + gap);
  const show$ = (v: number) => (fmt === "wanyi" ? `${(v / 10000).toFixed(2)}万亿` : `${v}`);
  const barC = b.id === "A" ? b.faint : b.id === "D" ? "none" : b.ink;
  return <Ground>
    {title ? <Tag d={d} text={title} x={X0} y={196} strong /> : null}
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <line x1={X0} x2={X0 + W} y1={base} y2={base} stroke={b.id === "A" ? b.mute : b.ink} strokeWidth={4} />
      {bars.slice(0, n).map((q, i) => { const g = i < from ? 1 : interpolate(d - at - (i - from) * 0.25, [0, 0.4], [0, 1], cl);
        const h = H(q.value) * (1 - Math.pow(1 - g, 3)); const isHi = i === hi;
        return <rect key={i} x={X(i)} y={base - h} width={bw} height={h} fill={isHi ? b.accent : barC} stroke={b.id === "D" && !isHi ? b.ink : "none"} strokeWidth={5} />; })}
      {line ? <line x1={X0} x2={X0 + W} y1={base - H(line)} y2={base - H(line)} stroke={b.accent} strokeWidth={4} strokeDasharray="18 12" /> : null}
    </svg>
    {line && lineLabel ? <div style={{ position: "absolute", left: X0, top: 262, display: "flex", alignItems: "center", gap: 16, fontFamily: b.head, fontWeight: 800, fontSize: 40, color: b.accent }}>
      <svg width={70} height={10}><line x1={0} x2={70} y1={5} y2={5} stroke={b.accent} strokeWidth={4} strokeDasharray="14 8" /></svg>{lineLabel}</div> : null}
    {bars.slice(0, n).map((q, i) => { const t = i < from ? 0 : at + (i - from) * 0.25 + 0.3; if (d < t) return null;
      return <React.Fragment key={i}>
        <div style={{ position: "absolute", left: X(i) - 50, width: bw + 100, top: base + 22, textAlign: "center", fontFamily: b.mono, fontWeight: 600, fontSize: 36, color: b.mute }}>{q.label}</div>
        <div style={{ position: "absolute", left: X(i) - 70, width: bw + 140, top: base - H(q.value) - (i === hi ? 76 : 60), textAlign: "center", fontFamily: b.num, fontWeight: 700, fontSize: i === hi ? 56 : 40, color: i === hi ? b.accent : b.ink }}>{show$(q.value)}</div>
      </React.Fragment>; })}
    {stamp && hi !== undefined ? <Badge d={d} text={stamp} x={X0} y={1270} at={at + 0.9} /> : null}
  </Ground>;
};

/** 写不出镜头的句子：底 + 一条提炼大字，保证不空屏 */
export const SayOnly: React.FC<D & { say: string; sayHl?: string }> = ({ d, say, sayHl }) => (
  <Ground veil={0.6}><Head d={d} text={say} hl={sayHl} x={X0} y={500} w={W} max={236} at={0.12} gap={0.42} main /></Ground>
);

export const SHOTS = { Closeup, Compare, Slam, Quote, Steps, Mosaic, Timeline, Line, Balance, Dots, Bars } as const;
