// 学过的画法接成镜头（2026-11-28 第一批）：小人、地图、图标、机制链。和 shots.tsx 一样只认内容、样子读底座。
// 来源：小人 = src/vendor/toonflow（学习区 A 组），地图 = d3-geo + world-atlas（学习区 C 组 maphistory），
// 图标 = Phosphor（学习区 I 组），机制链 = 学习区 Q 组 mechanism 的因果链。
import React, { useMemo } from "react";
import { useCurrentFrame, useVideoConfig, interpolate } from "remotion";
import { geoMercator, geoPath } from "d3-geo";
import { feature } from "topojson-client";
import type { GeometryCollection, Topology } from "topojson-specification";
import coarse from "world-atlas/countries-110m.json";
import * as PH from "@phosphor-icons/react";
import { Actor, P, SMOOTH, V_GROUND_Y, groundY, idle, type Key } from "../vendor/toonflow/stick";
import { Ground, Head, Tag, Badge, ease, enterStyle, fit, headBox, hitStyle, spread, useBase, useBeat, useShot } from "./parts";

const X0 = 72, W = 936;
const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
type D = { d: number; heat?: string };

// ── 小人：谁对谁做了什么 ──
type Person = { name: string; hot?: boolean; pose?: keyof typeof P };
const TS = 2.0, TGY = groundY(TS, V_GROUND_Y);
export const People: React.FC<D & { people: Person[]; act?: "stand" | "meet" | "handshake" | "argue" | "leave" | "push" | "win"; say?: string; sayHl?: string; sayAt?: number; at?: number; note?: string; noteAt?: number }> =
  ({ d, people, act = "stand", say, sayHl, sayAt, at = 0.4, note, noteAt }) => {
  const tSay = useBeat(sayAt, 2, 0.1), tNote = useBeat(noteAt, 3, 1.4);
  const b = useBase(); const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const G = 1150;                                    // 屏幕上的地面
  const ps = people.slice(0, 3), n = ps.length;
  const t0 = Math.round(at * fps), T = Math.round(0.7 * fps);
  const home = n === 1 ? [540] : n === 2 ? [330, 750] : [220, 540, 860];
  const keysFor = (i: number, p: Person): Key[] => {
    const x = home[i], pose = P[p.pose ?? "stand"], two = n >= 2, left = i === 0, right = i === n - 1 && two;
    const k = (fr: number, pp: object, xx = x, e = SMOOTH): Key => ({ f: fr, p: { ...pp, x: xx, y: TGY }, e, dur: T });
    if (act === "meet" || act === "handshake") return [k(0, P.stand, left ? 140 : right ? 940 : x), k(t0 + T, act === "handshake" && two && (left || right) ? P.handshake : P.stand, left ? 455 : right ? 625 : x)];
    if (act === "argue" && two) return [k(0, P.stand), k(t0 + T, left ? P.pointR : right ? P.pointL : P.shrug)];
    if (act === "leave" && right) return [k(0, P.stand), k(t0, P.sad), k(t0 + 2 * T, P.run, 1250)];
    if (act === "push" && two) return left ? [k(0, P.stand), k(t0 + T, P.push, x + 120)] : right ? [k(0, P.stand), k(t0 + T, P.stand), k(t0 + 2 * T, P.dead, x + 120)] : [k(0, pose)];
    if (act === "win") return [k(0, pose), k(t0 + T, p.hot ? P.cheer : P.sad)];
    return [k(0, pose)];
  };
  const face = (p: Person) => (act === "argue" ? "angry" : act === "win" ? (p.hot ? "happy" : "sad") : act === "leave" && p === ps[n - 1] ? "sad" : "eyes");
  const facing = (i: number) => (n >= 2 && i === n - 1 ? -1 : 1);
  return (
    <Ground>
      {say ? <Head d={d} text={say} hl={sayHl} main x={X0} y={210} w={W} max={140} at={tSay} /> : null}
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <line x1={X0} x2={X0 + W} y1={G} y2={G} stroke={b.id === "A" ? b.rule : b.ink} strokeWidth={b.id === "C" ? 10 : 4} />
        <g transform={`translate(0 ${G - V_GROUND_Y})`}>
          {ps.map((p, i) => <Actor key={i} f={f} keys={keysFor(i, p)} color={p.hot ? b.accent : b.ink} scale={TS} facing={facing(i)} face={face(p)} extra={idle(f, 3 + i * 4)} trails={false} />)}
        </g>
      </svg>
      {ps.map((p, i) => {
        const x = act === "meet" || act === "handshake" ? (i === 0 ? 455 : i === n - 1 && n >= 2 ? 625 : home[i]) : home[i];
        const e = enterStyle(b, d, at + 0.7, "50% 50%"); if (!e || (act === "leave" && i === n - 1 && n >= 2)) return null;
        return <div key={i} style={{ position: "absolute", left: x - 160, width: 320, top: G + 24, textAlign: "center", fontFamily: b.head, fontWeight: 800, fontSize: 44, color: p.hot ? b.accent : b.ink, ...e }}>{p.name}</div>;
      })}
      {note ? <Badge d={d} text={note} x={X0} y={1270} at={tNote} /> : null}
    </Ground>
  );
};

// ── 地图：在哪、从哪到哪 ──
type Place = { name: string; lon: number; lat: number; hot?: boolean };
const atlas = coarse as unknown as Topology<{ countries: GeometryCollection }>;
const COUNTRIES = (feature(atlas, atlas.objects.countries) as unknown as { features: GeoJSON.Feature[] }).features;
export const MapShot: React.FC<D & { places: Place[]; route?: boolean; title?: string; say?: string; sayHl?: string; at?: number; gap?: number; pad?: number; sayAt?: number }> =
  ({ d, places, route = false, title, say, sayHl, at = 0.3, gap = 0.5, pad = 12, sayAt }) => {
  const tSay = useBeat(sayAt, 2, 0.05);   // 结论大字落在第二拍
  const b = useBase();
  const box = { x: X0, y: say ? 600 : 300, w: W, h: say ? 680 : 900 };
  const proj = useMemo(() => {
    // 跨太平洋（经度差 > 180）就把西半球的经度 +360，地图中心放在太平洋上
    let lons = places.map((p) => p.lon); const lats = places.map((p) => p.lat);
    if (Math.max(...lons) - Math.min(...lons) > 180) lons = lons.map((l) => (l < 0 ? l + 360 : l));
    const cx = (Math.max(...lons) + Math.min(...lons)) / 2, cy = (Math.max(...lats) + Math.min(...lats)) / 2;
    const sx = (Math.max(...lons) - Math.min(...lons)) / 2 + pad, sy = Math.max((Math.max(...lats) - Math.min(...lats)) / 2 + pad, sx * 0.9);
    const la0 = Math.max(-78, cy - sy), la1 = Math.min(80, cy + sy);
    const bbox: GeoJSON.Feature = { type: "Feature", properties: {}, geometry: { type: "MultiPoint", coordinates: [[cx - sx, la0], [cx + sx, la1]] } };
    return geoMercator().rotate([-cx, 0]).fitExtent([[box.x, box.y], [box.x + box.w, box.y + box.h]], bbox);
  }, [places, pad, box.x, box.y, box.w, box.h]);
  const path = geoPath(proj);
  const land = b.id === "A" ? b.card : b.id === "D" ? "none" : b.faint, edge = b.id === "A" ? b.rule : b.id === "B" || b.id === "E" ? b.bg : b.ink;
  const pts = places.map((p) => proj([p.lon, p.lat]) as [number, number]);
  const rp = ease(d, at, Math.max(0.6, (places.length - 1) * gap));
  const seg = pts.slice(1).map((q, i) => { const a = pts[i]; const mx = (a[0] + q[0]) / 2, my = (a[1] + q[1]) / 2 - Math.hypot(q[0] - a[0], q[1] - a[1]) * 0.22; return `M${a[0]},${a[1]} Q${mx},${my} ${q[0]},${q[1]}`; }).join(" ");
  return (
    <Ground>
      {title ? <Tag d={d} text={title} x={X0} y={196} strong /> : null}
      {say ? <Head d={d} text={say} hl={sayHl} main x={X0} y={260} w={W} max={130} at={tSay} /> : null}
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <defs><clipPath id="mapclip"><rect x={box.x} y={box.y} width={box.w} height={box.h} /></clipPath></defs>
        <g clipPath="url(#mapclip)">
          {COUNTRIES.map((c, i) => <path key={i} d={path(c) ?? ""} fill={land} stroke={edge} strokeWidth={b.id === "D" ? 2 : 1.5} />)}
        </g>
        {b.id === "B" || b.id === "E" ? <rect x={box.x} y={box.y} width={box.w} height={box.h} fill="none" stroke={b.ink} strokeWidth={2} /> : null}
        {route && pts.length > 1 ? <path d={seg} fill="none" stroke={b.accent} strokeWidth={b.id === "C" ? 12 : 7} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - rp} /> : null}
        {pts.map((q, i) => { const t = at + (route ? i * gap : i * 0.15); const k = interpolate(d - t, [0, 0.12, 0.2], [0, 1.25, 1], cl);
          return <circle key={i} cx={q[0]} cy={q[1]} r={(places[i].hot ? 18 : 13) * k} fill={places[i].hot || route ? b.accent : b.ink} stroke={b.bg} strokeWidth={4} />; })}
      </svg>
      {places.map((p, i) => { const t = at + (route ? i * gap : i * 0.15) + 0.1; const e = enterStyle(b, d, t); if (!e) return null; const [x, y] = pts[i];
        const right = places.length > 1 && i === 0 ? false : places.length > 1 && i === places.length - 1 ? true : x < 700;
        const fs = p.hot ? 52 : 40, est = Array.from(p.name).length * fs;
        const above = (right && x + 26 + est > 1008) || (!right && x - 26 - est < X0);   // 放旁边会出画就放到点的正上方
        return <div key={i} style={{ position: "absolute", left: above ? Math.min(Math.max(x - 200, X0), 1008 - 400) : right ? x + 26 : x - 426, width: 400, top: above ? y - 84 : y - 30,
          textAlign: above ? (x - 200 < X0 ? "left" : x + 200 > 1008 ? "right" : "center") : right ? "left" : "right", fontFamily: b.head, fontWeight: 800, fontSize: fs, color: p.hot ? b.accent : b.ink,
          textShadow: b.id === "A" ? "0 2px 8px #000" : `0 0 6px ${b.bg}, 0 0 12px ${b.bg}`, whiteSpace: "nowrap", ...e }}>{p.name}</div>; })}
    </Ground>
  );
};

// ── 图标：是什么东西 ──
export const Icon: React.FC<D & { icon: string; say?: string; sayHl?: string; sayAt?: number; sub?: string; at?: number }> = ({ d, icon, say, sayHl, sayAt, sub, at = 0.05 }) => {
  const tSay = useBeat(sayAt, 2, 0.4);
  const b = useBase();
  const C = ((PH as unknown as Record<string, React.FC<{ size: number; weight?: string; color?: string }>>)[icon]) ?? PH.Question;
  const e = enterStyle(b, d, at, "50% 50%");
  const weight = b.id === "A" || b.id === "D" || b.id === "E" ? "light" : "fill";
  // 小字跟在大字下面：大字一行时还在原来的 1210，排成两行就往下让；三行以上把大字收小，免得小字顶到字幕
  const sayMax = say && headBox(say, 150, W).lines >= 3 ? 104 : 150;
  const subY = say ? Math.max(1210, 900 + headBox(say, sayMax, W).h + 36) : 1210;
  return (
    <Ground>
      {e ? <div style={{ position: "absolute", left: 540 - 300, top: 220, width: 600, height: 600, ...e }}>
        {b.id === "C" ? <div style={{ position: "absolute", left: 24, top: 24 }}><C size={600} weight="fill" color={b.accent} /></div> : null}
        <div style={{ position: "absolute", left: 0, top: 0 }}><C size={600} weight={weight} color={b.id === "D" || b.id === "B" ? b.ink : b.ink} /></div>
        {b.id === "D" ? <div style={{ position: "absolute", right: 40, top: 40, width: 60, height: 60, borderRadius: 30, background: b.accent }} /> : null}
      </div> : null}
      {say ? <Head d={d} text={say} hl={sayHl} main x={X0} y={900} w={W} max={sayMax} at={tSay} align="center" /> : null}
      {sub ? <Head d={d} text={sub} x={X0} y={subY} w={W} max={56} at={tSay + 0.3} color={b.mute} align="center" /> : null}
    </Ground>
  );
};

// ── 机制链：A 导致 B 导致 C，cut 那一环断掉 / 卡住 ──
// 11-29：每一环顶到满宽、字放大；一环一拍地往下接，接到的那一环亮着、前面的暗下去，最后一环留在强调色上
export const Flow: React.FC<D & { nodes: string[]; cut?: number; title?: string; say?: string; sayHl?: string; at?: number; gap?: number; sayAt?: number }> =
  ({ d, nodes, cut, title, say, sayHl, at = 0.15, gap: gap0, sayAt }) => {
  const tSay = useBeat(sayAt, 2, 0.05);   // 结论大字落在第二拍
  const b = useBase(); const sh = useShot(); const ns = nodes.slice(0, 5), n = ns.length;
  const gap = gap0 ?? spread(sh, n, at, 0.45);
  const top = say ? 590 : 300, bottom = 1310, step = (bottom - top) / Math.max(1, n), bh = Math.min(190, step - 52);
  const now = Math.min(n - 1, Math.max(0, Math.floor((d - at) / gap)));   // 现在接到第几环
  return (
    <Ground>
      {title ? <Tag d={d} text={title} x={X0} y={196} strong /> : null}
      {say ? <Head d={d} text={say} hl={sayHl} main x={X0} y={250} w={W} max={130} at={tSay} /> : null}
      {ns.map((t, i) => {
        const y = top + i * step, ti = at + i * gap; const e = hitStyle(b, d, ti, "50% 50%"); if (!e) return null;
        const last = i === n - 1, on = last || i === now;
        const box: React.CSSProperties = b.id === "A" ? { background: last ? b.accent : b.card, borderLeft: `10px solid ${last ? b.accent : on ? b.ink : b.rule}` }
          : b.id === "B" ? { background: last ? b.accent : b.ink } : b.id === "C" ? { background: last ? b.accent : b.ink, transform: `rotate(${i % 2 ? 1.5 : -1.5}deg)` }
          : b.id === "D" ? { border: `4px solid ${last ? b.accent : b.ink}`, borderRadius: 28, background: last ? b.accent : b.bg } : { borderTop: `4px solid ${b.ink}`, borderBottom: `2px solid ${b.ink}`, background: last ? b.accent : b.bg };
        const fg = last ? b.onAccent : b.id === "B" || b.id === "C" ? b.onAccent : b.ink;
        const linkHot = cut === i;
        const lp = ease(d, ti + 0.2, 0.3);
        return <React.Fragment key={i}>
          <div style={{ position: "absolute", left: X0, width: W, top: y, height: bh, display: "flex", alignItems: "center", justifyContent: "center", boxSizing: "border-box", ...box, ...e, opacity: (Number(e.opacity ?? 1)) * (on ? 1 : 0.78), transform: [box.transform, e.transform].filter(Boolean).join(" ") || undefined }}>
            <span style={{ fontFamily: b.head, fontWeight: b.headWeight, fontSize: Math.min(Math.floor(bh * 0.6), fit(t, 104, W - 90)), color: fg, whiteSpace: "nowrap" }}>{t}</span>
          </div>
          {i < n - 1 ? <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
            <line x1={540} x2={540} y1={y + bh + 6} y2={y + bh + 6 + (step - bh - 24) * lp} stroke={linkHot ? b.accent : b.id === "A" ? b.mute : b.ink} strokeWidth={b.id === "C" ? 14 : 7} strokeDasharray={linkHot ? "14 12" : undefined} />
            {lp > 0.95 ? <path d={`M${516},${y + step - 34} L540,${y + step - 10} L564,${y + step - 34}`} fill="none" stroke={linkHot ? b.accent : b.id === "A" ? b.mute : b.ink} strokeWidth={b.id === "C" ? 14 : 7} strokeLinecap="round" /> : null}
            {linkHot && lp > 0.95 ? <g stroke={b.accent} strokeWidth={14} strokeLinecap="round"><line x1={600} y1={y + bh + 8} x2={648} y2={y + step - 8} /><line x1={648} y1={y + bh + 8} x2={600} y2={y + step - 8} /></g> : null}
          </svg> : null}
        </React.Fragment>;
      })}
    </Ground>
  );
};

export const ROUTES = { People, Map: MapShot, Icon, Flow } as const;
