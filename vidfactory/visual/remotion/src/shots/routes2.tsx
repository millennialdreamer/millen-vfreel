// 学过的画法接成镜头（2026-11-28 第二批）：卫星、三维大场面、重音字、换段、资金分流、占比环、排名变化、聊天记录。
// 和 shots.tsx 一样只认内容、样子读底座。来源：卫星 = 学习区 M 组 satmap（NASA Blue Marble/Black Marble，公有领域），
// 三维 = L 组 three3d / 规划样张 N08，重音字 = G 组 manga 集中线 + R 组 typo，换段 = 转场组，分流 = Q 组 mechanism sankey，
// 占比 / 排名 = J 组 charts，聊天 = K 组 uikit（不仿任何真实 App 的界面）。
import React, { useMemo } from "react";
import { Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import * as THREE from "three";
import { geoEquirectangular, geoPath } from "d3-geo";
import { feature } from "topojson-client";
import type { GeometryCollection, Topology } from "topojson-specification";
import coarse from "world-atlas/countries-110m.json";
import { speedLines } from "../learn/manga";
import { Badge, Ground, Head, Num, Tag, ease, enterStyle, fit, headBox, hitStyle, rnd, spread, units, useBase, useBeat, useShot } from "./parts";

const X0 = 72, W = 936;
const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
type D = { d: number; heat?: string };
const atlas = coarse as unknown as Topology<{ countries: GeometryCollection }>;
const COUNTRIES = (feature(atlas, atlas.objects.countries) as unknown as { features: GeoJSON.Feature[] }).features;

// ── 卫星：真卫星底图上标出地方、连线 ──
type Place = { name: string; lon: number; lat: number; hot?: boolean };
export const Sat: React.FC<D & { places: Place[]; route?: boolean; night?: boolean; say?: string; sayHl?: string; title?: string; at?: number; gap?: number; pad?: number; sayAt?: number }> =
  ({ d, places, route = false, night = false, say, sayHl, title, at = 0.4, gap = 0.5, pad = 10, sayAt }) => {
  const tSay = useBeat(sayAt, 2, 0.05);   // 结论大字落在第二拍
  const b = useBase();
  const box = { x: 0, y: say ? 560 : 260, w: 1080, h: say ? 840 : 1120 };
  const proj = useMemo(() => {
    let ls = places.map((p) => p.lon); const lats = places.map((p) => p.lat);
    if (Math.max(...ls) - Math.min(...ls) > 180) ls = ls.map((l) => (l < 0 ? l + 360 : l));
    const cx = (Math.max(...ls) + Math.min(...ls)) / 2, cy = (Math.max(...lats) + Math.min(...lats)) / 2;
    const sx = (Math.max(...ls) - Math.min(...ls)) / 2 + pad, sy = Math.max((Math.max(...lats) - Math.min(...lats)) / 2 + pad, sx * 0.75);
    const bbox: GeoJSON.Feature = { type: "Feature", properties: {}, geometry: { type: "MultiPoint", coordinates: [[-sx, Math.max(-85, cy - sy)], [sx, Math.min(85, cy + sy)]] } };
    // 先在 0° 经线附近量好比例，再把地球转到 cx 居中（跨太平洋也对）
    const pr = geoEquirectangular().fitExtent([[box.x + 40, box.y + 40], [box.x + box.w - 40, box.y + box.h - 40]], bbox);
    return pr.rotate([-cx, 0]);
  }, [places, pad, box.x, box.y, box.w, box.h]);
  // 底图是一整张等距圆柱图：经度 L 在屏幕上的 x = x0 + (L - cx)·k，铺三张接起来
  const cx = -(proj.rotate()[0]);
  const [x0, y0] = proj([cx, 0]) as [number, number];
  const kk = (proj.scale() * Math.PI) / 180;
  const pts = places.map((p) => proj([p.lon, p.lat]) as [number, number]);
  const push = interpolate(d, [0, 6], [1, 1.1], cl);
  const fx = pts.reduce((s, q) => s + q[0], 0) / pts.length, fy = pts.reduce((s, q) => s + q[1], 0) / pts.length;
  const path = geoPath(proj);
  const rp = ease(d, at, Math.max(0.6, (places.length - 1) * gap));
  const seg = pts.slice(1).map((q, i) => { const a = pts[i]; const mx = (a[0] + q[0]) / 2, my = (a[1] + q[1]) / 2 - Math.hypot(q[0] - a[0], q[1] - a[1]) * 0.22; return `M${a[0]},${a[1]} Q${mx},${my} ${q[0]},${q[1]}`; }).join(" ");
  const img = staticFile(night ? "learn/nasa/black_marble_nasa_4096.jpg" : "learn/nasa/blue_marble_nasa_4096.jpg");
  const imgL = x0 + (-180 - cx) * kk, imgW = 360 * kk, imgT = y0 - 90 * kk, imgH = 180 * kk;
  return (
    <Ground>
      <div style={{ position: "absolute", left: box.x, top: box.y, width: box.w, height: box.h, overflow: "hidden", background: "#000" }}>
        <div style={{ position: "absolute", left: -box.x, top: -box.y, width: 1080, height: 1920, transform: `scale(${push})`, transformOrigin: `${fx}px ${fy}px` }}>
          {[-1, 0, 1].map((k) => <Img key={k} src={img} style={{ position: "absolute", left: imgL + k * imgW, top: imgT, width: imgW, height: imgH }} />)}
        <svg width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0 }}>
          {COUNTRIES.map((c, i) => <path key={i} d={path(c) ?? ""} fill="none" stroke="#ffffff" strokeOpacity={0.35} strokeWidth={1.2} />)}
          <rect x={0} y={0} width={1080} height={1920} fill="#000" opacity={0.18} />
          {route && pts.length > 1 ? <path d={seg} fill="none" stroke={b.accent} strokeWidth={8} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - rp} /> : null}
          {pts.map((q, i) => { const t = at + (route ? i * gap : i * 0.15); const k = interpolate(d - t, [0, 0.12, 0.2], [0, 1.25, 1], cl);
            return <g key={i}><circle cx={q[0]} cy={q[1]} r={34 * k} fill={b.accent} opacity={0.25} /><circle cx={q[0]} cy={q[1]} r={14 * k} fill={b.accent} stroke="#fff" strokeWidth={4} /></g>; })}
        </svg>
        </div>
        {places.map((p, i) => { const t = at + (route ? i * gap : i * 0.15) + 0.1; const e = enterStyle(b, d, t); if (!e) return null;
          const [x0, y0] = pts[i]; const x = fx + (x0 - fx) * push, y = fy + (y0 - fy) * push - box.y;
          const fs = p.hot ? 52 : 42, est = units(p.name) * fs, right = x + 30 + est < 1040;
          return <div key={i} style={{ position: "absolute", left: right ? x + 30 : x - 30 - est, top: y - fs * 0.7, fontFamily: b.head, fontWeight: 900, fontSize: fs, color: "#fff", textShadow: "0 2px 10px #000, 0 0 3px #000", whiteSpace: "nowrap", ...e }}>{p.name}</div>; })}
        <div style={{ position: "absolute", right: 16, bottom: 12, fontFamily: b.mono, fontSize: 22, color: "rgba(255,255,255,.7)" }}>底图：NASA {night ? "Black" : "Blue"} Marble</div>
      </div>
      {title ? <Tag d={d} text={title} x={X0} y={196} strong /> : null}
      {say ? <Head d={d} text={say} hl={sayHl} main x={X0} y={say && title ? 260 : 220} w={W} max={130} at={tSay} /> : null}
    </Ground>
  );
};

// ── 三维大场面：一大片小人，镜头从高处压下来；hi 个被点亮 ──
type V3 = [number, number, number];
const lerp3 = (a: V3, c: V3, t: number): V3 => [a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, a[2] + (c[2] - a[2]) * t];
const Cam: React.FC<{ pos: V3; look: V3 }> = ({ pos, look }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  camera.position.set(...pos); camera.lookAt(...look);
  return null;
};
const project = (pos: V3, look: V3, p: V3): [number, number] => {
  const c = new THREE.PerspectiveCamera(36, 1080 / 1920, 0.1, 1000);
  c.position.set(...pos); c.lookAt(...look); c.updateMatrixWorld(); c.updateProjectionMatrix();
  const v = new THREE.Vector3(...p).project(c);
  return [((v.x + 1) / 2) * 1080, ((1 - v.y) / 2) * 1920];
};
export const Crowd: React.FC<D & { count: number; hi?: number; label?: string; unit?: string; say?: string; sayHl?: string; note?: string; at?: number; sayAt?: number }> =
  ({ d, count, hi = 1, label, unit = "人", say, sayHl, note, at = 0.2, sayAt }) => {
  const tSay = useBeat(sayAt, 2, 0.05);   // 结论大字落在第二拍
  const b = useBase(); useCurrentFrame();
  const n = Math.max(1, Math.min(16000, Math.round(count)));
  const side = Math.ceil(Math.sqrt(n));
  const dark = b.id === "A";
  const crowd = useMemo(() => {
    const prof = [[0, 0], [0.3, 0], [0.3, 0.08], [0.18, 0.16], [0.13, 0.55], [0.2, 0.62], [0.1, 0.68], [0.17, 0.78], [0.18, 0.88], [0.12, 0.98], [0, 1.02]].map(([x, y]) => new THREE.Vector2(x, y));
    const mesh = new THREE.InstancedMesh(new THREE.LatheGeometry(prof, 10), new THREE.MeshStandardMaterial({ roughness: 1 }), n);
    mesh.castShadow = true;
    const info: [number, number][] = []; const c = new THREE.Color(), m4 = new THREE.Matrix4();
    const tones = dark ? ["#C9C6BE", "#B5B2AA", "#A3A099"] : b.id === "C" ? ["#2A2622", "#3A342D", "#141210"] : ["#5A5650", "#6E6A63", "#47443F"];
    for (let i = 0; i < n; i++) {
      const x = (i % side - side / 2 + 0.5) * 0.62 + (rnd(i * 2 + 1) - 0.5) * 0.12, z = (Math.floor(i / side) - side / 2 + 0.5) * 0.62 + (rnd(i * 2 + 2) - 0.5) * 0.12;
      info.push([x, z]); mesh.setMatrixAt(i, m4.makeTranslation(x, 0, z));
      mesh.setColorAt(i, c.set(tones[Math.floor(rnd(i + 7) * 3)]));
    }
    const his: number[] = [];
    const near = (px: number, pz: number) => { let k = 0, best = 1e9; info.forEach((q, i) => { const dd = Math.hypot(q[0] - px, q[1] - pz); if (dd < best && !his.includes(i)) { best = dd; k = i; } }); return k; };
    const sp = side * 0.62;
    for (let k = 0; k < Math.min(hi, n); k++) { const i = near([0, -2.2, 2.2][k % 3], sp * 0.07 + Math.floor(k / 3) * 2); his.push(i);   // 镜头最后停的地方正前方
      mesh.setColorAt(i, c.set(b.accent)); mesh.setMatrixAt(i, m4.makeScale(1.8, 1.8, 1.8).setPosition(info[i][0], 0, info[i][1])); }
    mesh.instanceMatrix.needsUpdate = true;
    return { mesh, info, his };
  }, [n, side, hi, dark, b.id, b.accent]);
  const span = side * 0.62;
  const t = ease(d, 0, 3.6);
  const pos = lerp3([0, span * 0.42 + 6, span * 0.36 + 6], [span * 0.05, span * 0.12 + 3, span * 0.24 + 3], t), look = lerp3([0, 0, -span * 0.06], [0, 0, span * 0.03], t);
  const first = crowd.his[0] !== undefined ? crowd.info[crowd.his[0]] : null;
  const tagAt = at + 1.0;
  const tag = first ? project(pos, look, [first[0], 2.0, first[1]]) : null;
  const e = tag ? enterStyle(b, d, tagAt, "50% 100%") : null;
  return (
    <Ground>
      <ThreeCanvas width={1080} height={1920} shadows="soft" flat camera={{ fov: 36, near: 0.1, far: 900 }} style={{ position: "absolute", inset: 0 }}>
        <Cam pos={pos} look={look} />
        <fog attach="fog" args={[b.bg, span * 0.3, span * 0.95]} />
        <hemisphereLight args={["#ffffff", dark ? "#222" : b.faint, dark ? 0.9 : 1.1]} />
        <directionalLight position={[-12, 30, 12]} intensity={dark ? 1.6 : 2.0} castShadow shadow-mapSize-width={2048} shadow-mapSize-height={2048}
          shadow-camera-left={-span} shadow-camera-right={span} shadow-camera-top={span} shadow-camera-bottom={-span} shadow-camera-far={200} shadow-bias={-0.0004} />
        <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[600, 600]} /><shadowMaterial opacity={dark ? 0.5 : 0.28} /></mesh>
        <primitive object={crowd.mesh} />
      </ThreeCanvas>
      {/* 字压在人群上看不清：上面垫一块底色，往下渐隐 */}
      <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: say ? 820 : 560, background: `linear-gradient(180deg, ${b.bg} 0%, ${b.bg} 78%, transparent 100%)` }} />
      <Num d={d} value={Math.round(count).toLocaleString("zh-CN")} unit={unit} x={X0} y={say ? 520 : 230} w={W} max={200} at={at} color={b.accent} />
      {say ? <Head d={d} text={say} hl={sayHl} main x={X0} y={220} w={W} max={110} at={tSay} /> : null}
      {tag && e && label ? <div style={{ position: "absolute", left: tag[0], top: tag[1] - 20, transform: `translate(-50%,-100%) ${e.transform ?? ""}`, opacity: e.opacity, clipPath: e.clipPath, transformOrigin: "50% 100%",
        background: b.accent, color: b.onAccent, fontFamily: b.head, fontWeight: 900, fontSize: 46, padding: "4px 18px", whiteSpace: "nowrap" }}>{label}</div> : null}
      {note ? <Badge d={d} text={note} x={X0} y={say ? 720 : 470} at={at + 1.6} /> : null}
    </Ground>
  );
};

// ── 重音字：一个特大的词砸下来（全片最多一两次） ──
// 12-04：分三拍。词开头砸，小字在第二拍，第三拍一条强调色从左往右扫过词底（词变成压在色上的反白字）。
// 以前词和小字 0.4 秒内全出完，后面整句不再有新东西：闰秒例片 L13 被量出 3.5 秒空等。
export const BigWord: React.FC<D & { word: string; sub?: string; at?: number; hl?: boolean }> = ({ d, word, sub, at = 0.1, hl = true }) => {
  const b = useBase(); const sh = useShot();
  const seed = Math.floor(d * 10);
  const fs = fit(word, 420, 940);
  const k = d < at ? 0 : interpolate(d - at, [0, 0.12, 0.2], [1.6, 0.94, 1], cl);
  const lines = b.id === "A" || b.id === "C";
  const tSub = sh ? Math.max(at + 0.3, sh.t2) : at + 0.3;
  const tBand = sh ? Math.max(tSub + 0.5, sh.t3) : -1;                 // 不在镜头里（封面、老的自查合成）不扫
  const p = tBand >= 0 ? ease(d, tBand, 0.42) : 0;
  const color = p > 0.5 ? b.onAccent : hl ? b.accent : b.ink;
  return (
    <Ground>
      {lines ? <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: b.id === "A" ? 0.35 : 0.85 }}>
        <path d={speedLines(seed, 540, 820, 380, 140, 1.25, 2600)} fill={b.id === "A" ? b.mute : b.ink} />
      </svg> : null}
      {p > 0 ? <div style={{ position: "absolute", left: 30, width: 1020, top: 820 - fs * 0.62, height: fs * 1.18, background: b.accent,
        clipPath: `inset(0 ${(1 - p) * 100}% 0 0)`, transform: `rotate(${b.tilt ? -4 : 0}deg)` }} /> : null}
      {d >= at ? <div style={{ position: "absolute", left: 0, right: 0, top: 820 - fs * 0.6, textAlign: "center", fontFamily: b.head, fontWeight: b.headWeight, fontSize: fs, lineHeight: 1.1,
        color, transform: `scale(${k}) rotate(${b.tilt ? -4 : 0}deg)`, transformOrigin: "50% 50%", whiteSpace: "nowrap", letterSpacing: -fs * 0.03,
        textShadow: lines && b.id === "C" && p <= 0.5 ? `0 0 0 ${b.bg}, 0 0 30px ${b.bg}` : undefined }}>
        {b.id === "C" && p <= 0.5 ? <span style={{ background: b.bg, padding: "0 20px" }}>{word}</span> : word}
      </div> : null}
      {sub ? <Head d={d} text={sub} x={X0} y={820 + fs * 0.7} w={W} max={70} at={tSub} align="center" color={b.mute} /> : null}
    </Ground>
  );
};

// ── 换段：新的一段开头，一整块色面推过来，打上段号和段名 ──
export const Chapter: React.FC<D & { n?: string; title: string; sub?: string; at?: number }> = ({ d, n, title, sub, at = 0 }) => {
  const b = useBase();
  const p = ease(d, at, 0.45);
  const bg = b.id === "A" ? b.card : b.id === "D" ? b.bg : b.id === "E" ? b.bg : b.accent;
  const fg = b.id === "A" || b.id === "D" || b.id === "E" ? b.ink : b.onAccent;
  const fs = fit(title, 170, W);
  const titleY = n ? 880 : 760;      // 副标题跟在标题下面：标题用逗号断成两行时往下让，不压在第二行上
  return (
    <Ground>
      <div style={{ position: "absolute", left: b.id === "C" ? -200 : 0, top: b.id === "C" ? 560 : 0, width: b.id === "C" ? 1480 : 1080, height: b.id === "C" ? 720 : 1920, background: bg,
        transform: b.id === "C" ? `rotate(-8deg) translateX(${(1 - p) * -1500}px)` : `translateX(${(1 - p) * -1080}px)` }} />
      {b.id === "E" || b.id === "D" ? <div style={{ position: "absolute", left: X0, top: 600, width: W * p, height: b.id === "E" ? 6 : 4, background: b.id === "E" ? b.ink : b.accent }} /> : null}
      {n ? <Num d={d} value={n} x={X0} y={640} w={W} max={220} at={at + 0.25} color={b.id === "A" || b.id === "D" || b.id === "E" ? b.accent : fg} /> : null}
      <Head d={d} text={title} x={X0} y={titleY} w={W} max={fs} at={at + 0.35} color={fg} />
      {sub ? <Head d={d} text={sub} x={X0} y={titleY + Math.max(fs * 1.3, headBox(title, fs, W).h + 24)} w={W} max={60} at={at + 0.55} color={b.id === "B" || b.id === "C" ? fg : b.mute} /> : null}
    </Ground>
  );
};

// ── 资金分流：一笔钱分成几股，粗细按数 ──
export const Sankey: React.FC<D & { total: string; parts: { label: string; value: number }[]; hi?: number; unit?: string; title?: string; say?: string; sayHl?: string; at?: number; sayAt?: number }> =
  ({ d, total, parts, hi, unit = "", title, say, sayHl, at = 0.3, sayAt }) => {
  const tSay = useBeat(sayAt, 2, 0.05);   // 结论大字落在第二拍
  const b = useBase(); const ps = parts.slice(0, 5); const sum = ps.reduce((s, p) => s + p.value, 0) || 1;
  const top = say ? 640 : 320, H = 1250 - top, gapR = 26, room = H - gapR * (ps.length - 1);
  const xL = X0 + 40, xR = 620, bw = 36;
  let yL = top, yR = top;
  const flows = ps.map((p, i) => { const h = (p.value / sum) * H, hr = (p.value / sum) * room; const r = { i, p, l0: yL, l1: yL + h, r0: yR, r1: yR + hr }; yL += h; yR += hr + gapR; return r; });
  return (
    <Ground>
      {title ? <Tag d={d} text={title} x={X0} y={196} strong /> : null}
      {say ? <Head d={d} text={say} hl={sayHl} main x={X0} y={250} w={W} max={120} at={tSay} /> : null}
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <rect x={xL - bw} y={top} width={bw} height={H} fill={b.id === "A" ? b.ink : b.ink} />
        {flows.map((f) => { const t = at + f.i * 0.18, p = ease(d, t, 0.6); if (p <= 0) return null; const on = f.i === hi; const xm = xL + (xR - xL) * 0.5, xe = xL + (xR - xL) * p;
          const col = on ? b.accent : b.id === "A" ? b.faint : b.id === "D" ? b.faint : b.mute;
          return <g key={f.i}>
            <defs><clipPath id={`sk${f.i}`}><rect x={0} y={0} width={xe} height={1920} /></clipPath></defs>
            <path d={`M${xL},${f.l0} C${xm},${f.l0} ${xm},${f.r0} ${xR},${f.r0} L${xR},${f.r1} C${xm},${f.r1} ${xm},${f.l1} ${xL},${f.l1} Z`} fill={col} opacity={on ? 0.95 : 0.55} clipPath={`url(#sk${f.i})`} />
            {p > 0.95 ? <rect x={xR} y={f.r0} width={bw} height={Math.max(4, f.r1 - f.r0)} fill={on ? b.accent : b.ink} /> : null}
          </g>; })}
      </svg>
      <div style={{ position: "absolute", left: X0 - 10, top: top - 70, fontFamily: b.num, fontWeight: 700, fontSize: 56, color: b.ink, ...(enterStyle(b, d, 0.05) ?? { opacity: 0 }) }}>{total}</div>
      {flows.map((f) => { const e = enterStyle(b, d, at + f.i * 0.18 + 0.5); if (!e) return null; const on = f.i === hi; const mid = (f.r0 + f.r1) / 2;
        return <div key={f.i} style={{ position: "absolute", left: xR + bw + 20, top: mid - 40, width: 1008 - xR - bw - 20, ...e }}>
          <div style={{ fontFamily: b.head, fontWeight: 800, fontSize: on ? 46 : 36, color: on ? b.accent : b.ink, lineHeight: 1.1, whiteSpace: "nowrap" }}>{f.p.label}</div>
          <div style={{ fontFamily: b.num, fontWeight: 700, fontSize: on ? 40 : 30, color: on ? b.accent : b.mute }}>{f.p.value}{unit}</div>
        </div>; })}
    </Ground>
  );
};

// ── 占比环：一个圈里谁占多少 ──
export const Share: React.FC<D & { parts: { label: string; value: number }[]; hi?: number; center?: string; title?: string; say?: string; sayHl?: string; at?: number; unit?: string; sayAt?: number }> =
  ({ d, parts, hi = 0, center, title, say, sayHl, at = 0.3, unit = "%", sayAt }) => {
  const tSay = useBeat(sayAt, 2, 0.05);   // 结论大字落在第二拍
  const b = useBase(); const ps = parts.slice(0, 5); const sum = ps.reduce((s, p) => s + p.value, 0) || 1;
  const cx = 540, cy = say ? 920 : 760, R = say ? 270 : 300, sw = b.id === "C" ? 150 : b.id === "D" ? 60 : 110;
  const sweep = ease(d, at, 1.1);
  let acc = 0;
  const arcs = ps.map((p, i) => { const a0 = acc / sum, a1 = (acc + p.value) / sum; acc += p.value; return { i, p, a0, a1 }; });
  const arc = (a0: number, a1: number) => { const A0 = a0 * Math.PI * 2 - Math.PI / 2, A1 = a1 * Math.PI * 2 - Math.PI / 2; const large = a1 - a0 > 0.5 ? 1 : 0;
    return `M${cx + R * Math.cos(A0)},${cy + R * Math.sin(A0)} A${R},${R} 0 ${large} 1 ${cx + R * Math.cos(A1)},${cy + R * Math.sin(A1)}`; };
  const grey = (i: number) => (b.id === "A" ? ["#3A3E45", "#2E3238", "#4A4F57", "#24272C"][i % 4] : [b.ink, b.mute, b.faint, b.rule][i % 4]);
  const h = arcs[hi];
  return (
    <Ground>
      {title ? <Tag d={d} text={title} x={X0} y={196} strong /> : null}
      {say ? <Head d={d} text={say} hl={sayHl} main x={X0} y={250} w={W} max={120} at={tSay} /> : null}
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        {arcs.map((a) => { const e = Math.min(a.a1, sweep); if (e <= a.a0) return null;
          return <path key={a.i} d={arc(a.a0, Math.min(e, a.a1 - 0.0001))} fill="none" stroke={a.i === hi ? b.accent : grey(a.i)} strokeWidth={a.i === hi ? sw + 24 : sw} />; })}
      </svg>
      {sweep > 0.98 && h ? <div style={{ position: "absolute", left: cx - 220, width: 440, top: cy - 90, textAlign: "center" }}>
        <div style={{ fontFamily: b.num, fontWeight: 700, fontSize: 130, lineHeight: 1, color: b.accent, letterSpacing: -4 }}>{center ?? `${Math.round((h.p.value / sum) * 100)}${unit}`}</div>
        <div style={{ fontFamily: b.head, fontWeight: 800, fontSize: 40, color: b.ink, marginTop: 8 }}>{h.p.label}</div>
      </div> : null}
      <div style={{ position: "absolute", left: X0, top: cy + R + 110, width: W, display: "flex", flexWrap: "wrap", gap: "14px 36px", ...(enterStyle(b, d, at + 1.0) ?? { opacity: 0 }) }}>
        {arcs.map((a) => <div key={a.i} style={{ display: "flex", alignItems: "center", gap: 12, fontFamily: b.head, fontWeight: 700, fontSize: 34, color: a.i === hi ? b.accent : b.ink }}>
          <span style={{ width: 26, height: 26, background: a.i === hi ? b.accent : grey(a.i), display: "inline-block", borderRadius: b.id === "D" ? 13 : 0 }} />{a.p.label} {a.p.value}{unit}</div>)}
      </div>
    </Ground>
  );
};

// ── 排名变化：一张榜，hi 那一项从 from 名挪到现在的位置 ──
// 11-29：行高、名次、名字、数值都按行数放大，榜顶到字幕上沿；挪位放到第二拍
export const Rank: React.FC<D & { items: { label: string; value?: string }[]; hi: number; from?: number; title?: string; say?: string; sayHl?: string; at?: number; sayAt?: number }> =
  ({ d, items, hi, from, title, say, sayHl, at: at0, sayAt }) => {
  const tSay = useBeat(sayAt, 2, 0.05);   // 结论大字落在第二拍
  const b = useBase(); const sh = useShot(); const its = items.slice(0, 6);
  const at = at0 ?? (sh ? Math.max(0.6, sh.t2 - 0.3) : 0.6);
  const top = say ? 590 : 330, rh = Math.min(200, (1310 - top) / its.length);
  const sN = Math.min(100, rh * 0.52), sL = Math.min(86, rh * 0.46), sV = Math.min(68, rh * 0.36);
  const p = from === undefined ? 1 : ease(d, at, 0.8);
  const yOf = (i: number) => {   // hi 从 from 位置移到 hi 位置，中间的往下让
    if (from === undefined) return top + i * rh;
    if (i === hi) return top + (from + (hi - from) * p) * rh;
    // 上升：最后排在 hi+1…from 的那几项，开头各在上一格；下降反过来（11-29 全盘检查改正：原来方向写反，开头几行叠在一起）
    const shift = from > hi && i > hi && i <= from ? -(1 - p) : from < hi && i >= from && i < hi ? 1 - p : 0;
    return top + (i + shift) * rh;
  };
  return (
    <Ground>
      {title ? <Tag d={d} text={title} x={X0} y={196} strong /> : null}
      {say ? <Head d={d} text={say} hl={sayHl} main x={X0} y={250} w={W} max={120} at={tSay} /> : null}
      {its.map((it, i) => { const e = enterStyle(b, d, 0.1 + i * 0.09); if (!e) return null; const on = i === hi;
        const room = W - 56 - sN * 0.95 - 56 - (it.value ? units(it.value) * sV * 1.04 : 0);
        const lift = on && from !== undefined ? 1 + 0.035 * Math.sin(Math.PI * p) : 1;   // 挪位的那一行路上抬起来一点
        return <div key={i} style={{ position: "absolute", left: X0, top: yOf(i), width: W, height: rh - 14, display: "flex", alignItems: "center", gap: 28, boxSizing: "border-box", padding: "0 28px",
          background: on ? b.accent : b.id === "A" ? b.card : b.id === "B" || b.id === "C" ? "transparent" : b.bg, borderBottom: on || b.id === "A" ? undefined : `${b.id === "C" ? 5 : 3}px solid ${b.id === "D" ? b.faint : b.ink}`, zIndex: on ? 2 : 1,
          boxShadow: on && lift > 1.004 ? "0 18px 40px rgba(0,0,0,0.35)" : undefined, ...e, transform: [e.transform, lift > 1 ? `scale(${lift})` : ""].filter(Boolean).join(" ") || undefined }}>
          <span style={{ fontFamily: b.num, fontWeight: 700, fontSize: sN, width: sN * 0.95, color: on ? b.onAccent : b.mute }}>{i + 1}</span>
          <span style={{ flex: 1, fontFamily: b.head, fontWeight: 800, fontSize: Math.min(sL, fit(it.label, sL, room)), color: on ? b.onAccent : b.ink, whiteSpace: "nowrap" }}>{it.label}</span>
          {it.value ? <span style={{ fontFamily: b.num, fontWeight: 700, fontSize: sV, color: on ? b.onAccent : b.ink, whiteSpace: "nowrap" }}>{it.value}</span> : null}
        </div>; })}
    </Ground>
  );
};

// ── 聊天记录：几条消息一条条冒出来（通用样子，不仿任何真实 App） ──
// 11-29：字按条数放大（最大 72），几条消息摊开顶到字幕上沿；一条一拍，冒到的那条亮着、前面的暗一点
export const Chat: React.FC<D & { msgs: { who: string; text: string; me?: boolean }[]; title?: string; say?: string; sayHl?: string; at?: number; gap?: number }> =
  ({ d, msgs, title, say, sayHl, at = 0.1, gap: gap0 }) => {
  const b = useBase(); const sh = useShot(); const ms = msgs.slice(0, 5), n = ms.length;
  const gap = gap0 ?? spread(sh, n + (say ? 1 : 0), at, 0.55);   // 结论那句排在最后一条消息之后，一起摊
  const top0 = say ? 600 : 300, room = 1310 - top0, MAXW = 900;
  const lay = (fs: number) => ms.map((m) => fs * 0.5 + 12 + Math.ceil(units(m.text) / Math.floor((MAXW - 72) / fs)) * fs * 1.22 + 44);   // 名字一行 + 气泡
  let fs = 72; while (fs > 46 && lay(fs).reduce((a, c) => a + c, 0) + (n - 1) * 24 > room) fs -= 4;
  const hs = lay(fs), sp = Math.min(72, Math.max(24, (room - hs.reduce((a, c) => a + c, 0)) / Math.max(1, n - 1)));
  const now = Math.min(n - 1, Math.max(0, Math.floor((d - at) / gap)));
  let y = top0;
  return (
    <Ground>
      {title ? <Tag d={d} text={title} x={X0} y={196} strong /> : null}
      {say ? <Head d={d} text={say} hl={sayHl} main x={X0} y={250} w={W} max={120} at={n * gap + at} /> : null}
      {ms.map((m, i) => {
        const top = y; y += hs[i] + sp;
        const e = hitStyle(b, d, at + i * gap, m.me ? "100% 50%" : "0 50%"); if (!e) return null;
        const bubble: React.CSSProperties = m.me
          ? { background: b.accent, color: b.onAccent }
          : b.id === "A" ? { background: b.card, color: b.ink } : b.id === "B" || b.id === "C" ? { background: b.ink, color: b.bg } : { background: b.bg, color: b.ink, border: `3px solid ${b.ink}` };
        return <div key={i} style={{ position: "absolute", top, left: m.me ? undefined : X0, right: m.me ? 1080 - X0 - W : undefined, maxWidth: MAXW, ...e, opacity: Number(e.opacity ?? 1) * (i === now || m.me ? 1 : 0.86) }}>
          <div style={{ fontFamily: b.mono, fontSize: fs * 0.5, fontWeight: 600, color: b.mute, textAlign: m.me ? "right" : "left", marginBottom: 12 }}>{m.who}</div>
          <div style={{ ...bubble, padding: "22px 36px", borderRadius: b.id === "B" || b.id === "E" ? 0 : 30, fontFamily: b.body, fontWeight: 700, fontSize: fs, lineHeight: 1.22 }}>{m.text}</div>
        </div>;
      })}
    </Ground>
  );
};

export const ROUTES2 = { Sat, Crowd, BigWord, Chapter, Sankey, Share, Rank, Chat } as const;
