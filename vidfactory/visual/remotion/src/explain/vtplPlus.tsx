// A 剪贴本骨架的第二批模板（2026-11-28 简易版：按内容自动挑画法的第一步）。
// 招式来自学习区（时间线 narrative、折线 charts、天平 explainer、象形点阵 infographic、重点一根柱 charts2），
// 全部用 vtplA 的零件和色板重搭：纸底、撕边纸片、纸条大字、红章、手做抖动。坐标 1080×1920，主体 y 120–1380。
// 管哪种句子：
// - Timeline 几天里发生了什么（≤5 个节点）
// - Line     一个数涨跌的过程（股价、指数）；show/from 让上下两句接着画同一条线
// - Balance  两边谁压过谁（规则 vs 一个人、事实 vs 相信）；tilt 定倒向哪边
// - Dots     多少比多少（100 格点阵按比例上色）
// - Bars     哪一天/哪一项不一样（重点一根柱 + 一条参考线）；show/from 同 Line
import React from "react";
import { interpolate } from "remotion";
import { fontStack } from "./core";
import { Clip, INK, PAPER, PaperBg, RED, RedCircle, Say, Stamp, Strip, YEL, type Heat } from "./vtplA";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = (t: number) => 1 - Math.pow(1 - t, 3);
const prog = (d: number, at: number, dur: number) => ease(interpolate(d - at, [0, dur], [0, 1], clamp));
const pop = (d: number, at: number) => interpolate(d - at, [0, 0.12, 0.2, 0.3], [0, 1.12, 0.96, 1], clamp);
const rnd = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const boilR = (d: number, seed: number, amt = 0.5) => (rnd(Math.floor(d * 12) + seed) - 0.5) * amt;

/** 报纸白撕边底板（图表画在上面，红卡纸上也看得清） */
const Panel: React.FC<{ d: number; x: number; y: number; w: number; h: number; seed?: number; rot?: number; children?: React.ReactNode }> = ({ d, x, y, w, h, seed = 90, rot = -1, children }) => {
  const p = prog(d, 0, 0.25);
  return <div style={{ position: "absolute", left: x, top: y, width: w, height: h, transform: `translateY(${(1 - p) * 60}px) rotate(${rot + boilR(d, seed, 0.3)}deg)`, filter: "drop-shadow(0 18px 22px rgba(0,0,0,.42))" }}>
    <div style={{ position: "absolute", inset: 0, background: PAPER, clipPath: "polygon(0 1%,4% 0,30% 1.2%,62% 0,100% 0.8%,99.2% 30%,100% 70%,99% 100%,60% 99%,25% 100%,0 99.2%,0.8% 60%)" }} />
    <div style={{ position: "absolute", inset: 0 }}>{children}</div>
  </div>;
};

// ⑦ 时间线：竖线画下去，节点一个个钉上
type Ev = { date: string; label: string; hot?: boolean };
export const Timeline: React.FC<{ d: number; heat?: Heat; events: Ev[]; title?: string; at?: number; gap?: number }> = ({ d, heat, events, title, at = 0.1, gap = 0.8 }) => {
  const ev = events.slice(0, 5), n = ev.length;
  const y0 = 380, y1 = 1260, step = n > 1 ? (y1 - y0) / (n - 1) : 0;
  const ys = ev.map((_, i) => (n > 1 ? y0 + i * step : (y0 + y1) / 2));
  const last = at + (n - 1) * gap;
  const lineP = prog(d, at, Math.max(0.3, last - at + 0.2));
  return <PaperBg heat={heat}>
    {title ? <Strip d={d} text={title} x={60} y={180} size={56} bg={INK} color={PAPER} seed={91} at={0.05} rot={-2} /> : null}
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <line x1={250} y1={y0 - 40} x2={250} y2={y0 - 40 + (y1 - y0 + 80) * lineP} stroke={INK} strokeWidth={14} strokeLinecap="round" />
    </svg>
    {ev.map((e, i) => { const t = at + i * gap; if (d < t) return null; const k = pop(d, t);
      return <React.Fragment key={i}>
        <div style={{ position: "absolute", left: 250 - 34, top: ys[i] - 34, width: 68, height: 68, borderRadius: 34, background: e.hot ? RED : INK, border: `8px solid ${PAPER}`, boxSizing: "border-box", transform: `scale(${k})`, boxShadow: "0 6px 10px rgba(0,0,0,.35)" }} />
        <Strip d={d} text={e.date} x={20} y={ys[i] - 120} size={50} bg={INK} color={PAPER} seed={92 + i} at={t} rot={-3} />
        <Strip d={d} text={e.label} x={320} y={ys[i] - 70} size={e.hot ? 92 : 80} bg={e.hot ? YEL : PAPER} seed={96 + i} at={t + 0.08} rot={i % 2 ? 2 : -2} cond />
      </React.Fragment>; })}
  </PaperBg>;
};

// ⑧ 折线：points 全给，show 画到第几个点，from 之前的部分开场就已经画好（接上一句）
type Pt = { x: string; y: number };
export const Line: React.FC<{ d: number; heat?: Heat; points: Pt[]; show?: number; from?: number; title?: string; big?: string; bigAt?: number; dur?: number; at?: number; stamp?: string; stampAt?: number; img?: string; unit?: string }> =
  ({ d, heat = "hot", points, show, from = 1, title, big, bigAt = 1.4, dur = 1.2, at = 0.1, stamp, stampAt, img, unit = "" }) => {
  const n = Math.min(points.length, show ?? points.length);
  const PX = 80, PY = 500, PW = 920, PH = 760;          // 底板
  const gx0 = PX + 110, gx1 = PX + PW - 90, gy0 = PY + 110, gy1 = PY + PH - 150;
  const vs = points.map((p) => p.y), lo = Math.min(...vs), hi = Math.max(...vs), pad = (hi - lo) * 0.18 || 1;
  const X = (i: number) => gx0 + (points.length > 1 ? (i / (points.length - 1)) * (gx1 - gx0) : 0);
  const Y = (v: number) => gy1 - ((v - (lo - pad)) / (hi - lo + 2 * pad)) * (gy1 - gy0);
  const pts = points.map((p, i) => [X(i), Y(p.y)] as const);
  const seg = (a: number, b: number) => pts.slice(a, b + 1).map((q, i) => `${i ? "L" : "M"}${q[0]},${q[1]}`).join("");
  const f0 = Math.max(0, Math.min(from, n) - 1);       // 已画好的最后一个点
  const p = prog(d, at, dur);
  // 动画段：从 f0 画到 n-1，按段长比例走
  const lens = pts.slice(1).map((q, i) => Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1]));
  const animLen = lens.slice(f0, n - 1).reduce((a, b) => a + b, 0);
  let left = p * animLen, tip: readonly [number, number] = pts[f0], reached = f0;
  for (let i = f0; i < n - 1; i++) {
    if (left >= lens[i]) { left -= lens[i]; reached = i + 1; tip = pts[i + 1]; continue; }
    const u = lens[i] ? left / lens[i] : 1; tip = [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u]; break;
  }
  const animPath = `${seg(f0, reached).replace(/^M[^L]*/, `M${pts[f0][0]},${pts[f0][1]}`)}${reached < f0 ? "" : ""}L${tip[0]},${tip[1]}`;
  const down = n >= 2 && points[n - 1].y < points[n - 2].y;
  return <PaperBg heat={heat}>
    {img ? <Clip d={d} img={img} x={600} y={60} w={460} maxH={430} rot={6} seed={101} dim={0.9} tape={false} color /> : null}
    {title ? <Strip d={d} text={title} x={60} y={180} size={52} bg={INK} color={PAPER} seed={102} at={0.05} rot={-2} /> : null}
    <Panel d={d} x={PX} y={PY} w={PW} h={PH} seed={103} />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {[0.25, 0.5, 0.75].map((k) => <line key={k} x1={gx0} x2={gx1} y1={gy0 + (gy1 - gy0) * k} y2={gy0 + (gy1 - gy0) * k} stroke={INK} strokeOpacity={0.12} strokeWidth={3} strokeDasharray="10 12" />)}
      {f0 > 0 ? <path d={seg(0, f0)} fill="none" stroke={INK} strokeWidth={14} strokeLinecap="round" strokeLinejoin="round" /> : null}
      {d >= at ? <path d={animPath} fill="none" stroke={down ? INK : RED} strokeWidth={16} strokeLinecap="round" strokeLinejoin="round" /> : null}
      {pts.slice(0, n).map((q, i) => (i <= f0 || i <= reached) && d >= (i <= f0 ? 0 : at) ? <circle key={i} cx={q[0]} cy={q[1]} r={15} fill={i === n - 1 && i === reached ? (down ? INK : RED) : INK} stroke={PAPER} strokeWidth={5} /> : null)}
    </svg>
    {points.slice(0, n).map((pt, i) => (i <= f0 || i <= reached) ? <React.Fragment key={i}>
      <div style={{ position: "absolute", left: X(i) - 80, width: 160, top: gy1 + 40, textAlign: "center", fontFamily: fontStack, fontWeight: 900, fontSize: 38, color: INK }}>{pt.x}</div>
      <div style={{ position: "absolute", left: X(i) - 90, width: 180, top: pts[i][1] + ((i > 0 && i < n - 1 && pt.y < points[i - 1].y && pt.y < points[i + 1].y) ? 30 : -84), textAlign: "center", fontFamily: fontStack, fontWeight: 900, fontSize: 40, color: i === n - 1 ? RED : "#5b544a" }}>{pt.y}{unit}</div>
    </React.Fragment> : null)}
    {big ? <Strip d={d} text={big} x={70} y={300} size={150} bg={YEL} seed={104} at={bigAt} rot={-3} cond /> : null}
    {stamp ? <Stamp heat="cold" d={d} text={stamp} x={330} y={1010} at={stampAt ?? bigAt + 0.6} size={84} rot={-10} /> : null}
  </PaperBg>;
};

// ⑨ 天平：两边各一个盘子写字，tilt 定倒向哪边（none / left / right），at 开始倾倒
export const Balance: React.FC<{ d: number; heat?: Heat; left: string; right: string; tilt?: "none" | "left" | "right"; at?: number; say?: string; sayHl?: string; sayAt?: number }> =
  ({ d, heat = "hot", left, right, tilt = "none", at = 0.3, say, sayHl, sayAt }) => {
  const target = tilt === "right" ? 16 : tilt === "left" ? -16 : 0;
  const s = d - at;
  const ang = tilt === "none" ? Math.sin(d * 2.2) * 1.2 : target * interpolate(s, [0, 0.35, 0.55, 0.8], [0, 1.12, 0.95, 1], clamp);
  const cx = 540, cy = 820, L = 320, r = (ang * Math.PI) / 180;
  const ends = [[cx - L * Math.cos(r), cy - L * Math.sin(r)], [cx + L * Math.cos(r), cy + L * Math.sin(r)]] as const;
  const pan = (k: 0 | 1, text: string) => { const [ex, ey] = ends[k]; const big = Array.from(text).length <= 2;
    return <React.Fragment key={k}>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <line x1={ex} y1={ey} x2={ex - 130} y2={ey + 190} stroke={INK} strokeWidth={6} />
        <line x1={ex} y1={ey} x2={ex + 130} y2={ey + 190} stroke={INK} strokeWidth={6} />
        <path d={`M${ex - 170},${ey + 190} Q${ex},${ey + 290} ${ex + 170},${ey + 190} Z`} fill={INK} />
      </svg>
      <div style={{ position: "absolute", left: Math.min(Math.max(ex, 230), 850) - 200, width: 400, top: ey + 40, display: "flex", justifyContent: "center", transform: `scale(${pop(d, 0.05 + k * 0.12)})` }}>
        <div style={{ background: k === 1 && tilt === "right" ? YEL : k === 0 && tilt === "left" ? YEL : PAPER, padding: "6px 20px", fontFamily: fontStack, fontWeight: 900, fontSize: big ? 110 : Math.max(56, Math.floor(400 / Array.from(text).length)), color: INK, whiteSpace: "nowrap", boxShadow: "0 8px 12px rgba(0,0,0,.35)", transform: `rotate(${k ? 3 : -3}deg)` }}>{text}</div>
      </div>
    </React.Fragment>; };
  return <PaperBg heat={heat}>
    {say ? <Say d={d} text={say} hl={sayHl} y={200} at={sayAt ?? 0.1} rot={-2} seed={111} /> : null}
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <path d={`M${cx},${cy + 10} L${cx - 150},${cy + 520} L${cx + 150},${cy + 520} Z`} fill={INK} />
      <rect x={cx - 230} y={cy + 510} width={460} height={34} rx={8} fill={INK} />
      <line x1={ends[0][0]} y1={ends[0][1]} x2={ends[1][0]} y2={ends[1][1]} stroke={INK} strokeWidth={26} strokeLinecap="round" />
      <circle cx={cx} cy={cy} r={30} fill={RED} stroke={PAPER} strokeWidth={8} />
    </svg>
    {pan(0, left)}{pan(1, right)}
  </PaperBg>;
};

// ⑩ 点阵：100 格按 a:b 比例上色，a 红 b 墨；b 那几格最后红圈圈出来
export const Dots: React.FC<{ d: number; heat?: Heat; a: { n: number; label: string }; b: { n: number; label: string }; at?: number }> = ({ d, heat = "cold", a, b, at = 0.2 }) => {
  const ka = Math.round((100 * a.n) / (a.n + b.n)), kb = 100 - ka;
  const S = 84, x0 = 540 - S * 4.5, y0 = 470;
  const fmt = (v: number) => v.toLocaleString("zh-CN");
  return <PaperBg heat={heat}>
    <Strip d={d} text={`${a.label} ${fmt(a.n)}`} x={60} y={230} size={100} bg={RED} color={PAPER} seed={121} at={0.05} rot={-3} cond />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {Array.from({ length: 100 }, (_, i) => { const row = Math.floor(i / 10), col = i % 10; const t = at + row * 0.06 + col * 0.012; const k = interpolate(d - t, [0, 0.12, 0.2], [0, 1.2, 1], clamp);
        return <circle key={i} cx={x0 + col * S} cy={y0 + row * S} r={32 * k} fill={i < ka ? RED : INK} stroke={PAPER} strokeWidth={4} />; })}
    </svg>
    <Strip d={d} text={`${b.label} ${fmt(b.n)}`} x={420} y={1330} size={80} bg={INK} color={PAPER} seed={122} at={at + 1.0} rot={2} cond />
    {kb > 0 ? <RedCircle d={d} cx={x0 + (9 - (kb - 1) / 2) * S} cy={y0 + 9 * S} rx={Math.max(80, kb * S * 0.6)} ry={70} at={at + 1.1} /> : null}
  </PaperBg>;
};

// ⑪ 柱子：重点一根柱 + 参考虚线。show 画到第几根，from 之前的开场就立着；hi 那根染红
type Bar = { label: string; value: number };
export const Bars: React.FC<{ d: number; heat?: Heat; bars: Bar[]; show?: number; from?: number; hi?: number; line?: number; lineLabel?: string; title?: string; stamp?: string; at?: number; fmt?: "wanyi" | "raw" }> =
  ({ d, heat = "cold", bars, show, from = 0, hi, line, lineLabel, title, stamp, at = 0.1, fmt = "wanyi" }) => {
  const n = Math.min(bars.length, show ?? bars.length);
  const PX = 80, PY = 380, PW = 920, PH = 930, base = PY + PH - 150, top = PY + 150;
  const maxV = Math.max(...bars.map((b) => b.value), line ?? 0) * 1.08;
  const H = (v: number) => (v / maxV) * (base - top);
  const bw = Math.min(200, (PW - 160) / bars.length - 50), gap = (PW - 160 - bw * bars.length) / Math.max(1, bars.length - 1);
  const X = (i: number) => PX + 80 + i * (bw + gap);
  const show$ = (v: number) => (fmt === "wanyi" ? `${(v / 10000).toFixed(2)}万亿` : `${v}`);
  return <PaperBg heat={heat}>
    {title ? <Strip d={d} text={title} x={60} y={200} size={52} bg={INK} color={PAPER} seed={131} at={0.05} rot={-2} /> : null}
    <Panel d={d} x={PX} y={PY} w={PW} h={PH} seed={132} rot={1} />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <line x1={PX + 50} x2={PX + PW - 50} y1={base} y2={base} stroke={INK} strokeWidth={8} />
      {bars.slice(0, n).map((b, i) => { const grow = i < from ? 1 : interpolate(d - at - (i - from) * 0.25, [0, 0.35, 0.45], [0, 1.06, 1], clamp);
        const h = H(b.value) * grow; return <rect key={i} x={X(i)} y={base - h} width={bw} height={h} fill={i === hi ? RED : INK} />; })}
      {line ? <line x1={PX + 50} x2={PX + PW - 50} y1={base - H(line)} y2={base - H(line)} stroke={RED} strokeWidth={6} strokeDasharray="22 16" /> : null}
    </svg>
    {line && lineLabel ? <div style={{ position: "absolute", left: X(Math.min(1, bars.length - 1)) - 10, top: base - H(line) - 62, fontFamily: fontStack, fontWeight: 900, fontSize: 44, color: RED }}>{lineLabel}</div> : null}
    {bars.slice(0, n).map((b, i) => { const t = i < from ? 0 : at + (i - from) * 0.25 + 0.3; if (d < t) return null;
      return <React.Fragment key={i}>
        <div style={{ position: "absolute", left: X(i) - 40, width: bw + 80, top: base + 24, textAlign: "center", fontFamily: fontStack, fontWeight: 900, fontSize: 42, color: INK }}>{b.label}</div>
        <div style={{ position: "absolute", left: X(i) - 60, width: bw + 120, top: base - H(b.value) - 70, textAlign: "center", fontFamily: fontStack, fontWeight: 900, fontSize: i === hi ? 56 : 42, color: i === hi ? RED : INK, transform: `scale(${pop(d, t)})` }}>{show$(b.value)}</div>
      </React.Fragment>; })}
    {stamp && hi !== undefined ? <Stamp heat="cold" d={d} text={stamp} x={560} y={PY - 60} at={at + 0.9} size={96} rot={-10} /> : null}
  </PaperBg>;
};

export const PLUS = { Timeline, Line, Balance, Dots, Bars } as const;
