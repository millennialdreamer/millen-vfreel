// 学习：manga —— 漫画/日漫效果四招（2026-11-26 G 组，只学不融合）
// 思路来源：
//   - erutobusiness/react-manga-effects（MIT）：SpeedLines 集中线 = 中心向外的细三角形、内圈留白、每几帧重新随机；IrisWipe 圆形遮罩转场。本文件按思路重写，未搬代码。
//   - MirzaBeig/Anime-Speed-Lines（Unlicense）：极坐标思路——角度方向随机决定线、半径方向决定从哪开始（内圈留白）。
//   - sensai7/screentone-generator（未声明许可，只学思路）：网点 = 格子 + 角度 + 点径，按明暗分档；渐变网点 = 点径随位置变。
//   - desandro/breathing-halftone（未声明许可，只学思路）：取样图片亮度 → 网点半径，网点随时间“呼吸”。
// 硬规矩：每帧只由帧号决定（remotion random(seed)），无 Math.random / Date.now / CSS 动画 / 外链图。
import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, Easing, cancelRender, continueRender, delayRender, random, staticFile, useCurrentFrame } from "remotion";
import { fontStack, serifStack } from "../lib/fonts";

type Demo = { id: string; component: React.FC<{ theme?: string }>; frames: number };
const W = 1080, H = 1920;
const INK = "#15120f", PAPER = "#f6f1e6";
const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
const prog = (f: number, a: number, b: number) => clamp01((f - a) / (b - a));
const backOut = (x: number) => { const c = 2.2, y = clamp01(x) - 1; return 1 + (c + 1) * y * y * y + c * y * y; };

// ============ 招式①：集中线 ============
/**
 * 集中线：n 根楔形（尖朝里、底朝外的细三角），角度带抖动、粗细随机（平方分布 → 大多数细、少数粗），
 * 内圈半径随机（椭圆留白给主体）。seed 每 3 帧换一次 → 线会“闪”。
 */
export function speedLines(seed: number, cx: number, cy: number, rIn: number, n = 150, ky = 1.25, rOut = 2600): string {
  let d = "";
  for (let i = 0; i < n; i++) {
    const a = ((i + random(`sa${seed}-${i}`) * 0.95) / n) * Math.PI * 2;
    const hw = ((0.12 + Math.pow(random(`sw${seed}-${i}`), 2) * 0.95) * Math.PI) / 180; // 半角宽 0.12°–1.07°
    const r0 = rIn * (1 + random(`sr${seed}-${i}`) * 0.55);
    const tip = [cx + r0 * Math.cos(a), cy + r0 * ky * Math.sin(a)];
    const b1 = [cx + rOut * Math.cos(a - hw), cy + rOut * Math.sin(a - hw)];
    const b2 = [cx + rOut * Math.cos(a + hw), cy + rOut * Math.sin(a + hw)];
    d += `M${tip[0].toFixed(1)} ${tip[1].toFixed(1)}L${b1[0].toFixed(1)} ${b1[1].toFixed(1)}L${b2[0].toFixed(1)} ${b2[1].toFixed(1)}Z`;
  }
  return d;
}

const Panel: React.FC<{ children: React.ReactNode; id: string; bg?: string }> = ({ children, id, bg = "#fff" }) => (
  <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ position: "absolute", inset: 0 }}>
    <rect width={W} height={H} fill={PAPER} />
    <defs>
      <clipPath id={`pn-${id}`}><rect x={48} y={150} width={W - 96} height={H - 300} /></clipPath>
    </defs>
    <g clipPath={`url(#pn-${id})`}>
      <rect x={48} y={150} width={W - 96} height={H - 300} fill={bg} />
      {children}
    </g>
    <rect x={48} y={150} width={W - 96} height={H - 300} fill="none" stroke={INK} strokeWidth={9} />
  </svg>
);

const DemoSpeedLines: React.FC = () => {
  const f = useCurrentFrame();
  const seed = Math.floor(f / 3); // 每 3 帧重新随机一次
  const punch = Easing.out(Easing.cubic)(prog(f, 0, 12));
  const rIn = 760 - 400 * punch; // 开场内圈从大收小 = 镜头往里冲
  const cx = 540, cy = 900;
  const s = 1.5 - 0.5 * backOut(prog(f, 2, 14));
  return (
    <AbsoluteFill>
      <Panel id="sl">
        <path d={speedLines(seed + 999, cx, cy, rIn * 0.92, 70, 1.25)} fill={INK} opacity={0.35} />
        <path d={speedLines(seed, cx, cy, rIn, 150, 1.25)} fill={INK} />
        {/* 主体：大字 + 白描边（paint-order 让描边在填色下面） */}
        <g transform={`translate(${cx} ${cy}) scale(${s})`}>
          <text textAnchor="middle" y={-20} fontFamily={fontStack} fontWeight={900} fontSize={290} fill={INK} stroke="#fff" strokeWidth={26} paintOrder="stroke" strokeLinejoin="round">暴涨</text>
          <text textAnchor="middle" y={130} fontFamily={fontStack} fontWeight={900} fontSize={110} fill={INK} stroke="#fff" strokeWidth={18} paintOrder="stroke">三百倍</text>
        </g>
        {/* 竖排旁白框 */}
        <g transform="translate(830 230)" opacity={prog(f, 18, 26)}>
          <rect width={150} height={430} fill="#fff" stroke={INK} strokeWidth={5} />
          <text x={75} y={40} fontFamily={serifStack} fontWeight={700} fontSize={50} fill={INK} style={{ writingMode: "vertical-rl" }}>那一刻全场愣住</text>
        </g>
      </Panel>
      <div style={{ position: "absolute", left: 60, top: 60, fontFamily: fontStack, fontSize: 40, fontWeight: 700, color: INK }}>集中线 · 每 3 帧换一次排布</div>
    </AbsoluteFill>
  );
};

// ============ 招式②：圆形光圈转场（iris wipe） ============
/** 整屏黑 + 圆洞（evenodd），洞半径随时间缩/放 */
export const irisPath = (cx: number, cy: number, r: number) =>
  `M0 0H${W}V${H}H0Z M${cx - r} ${cy}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`;

const ToneDefs: React.FC<{ id: string }> = ({ id }) => (
  <defs>
    {[0.1, 0.2, 0.3, 0.4, 0.55, 0.7].map((t) => {
      const sp = 13;
      const r = sp * Math.sqrt(t / Math.PI); // 覆盖率 = πr²/sp²
      return (
        <pattern key={t} id={`${id}-t${Math.round(t * 100)}`} patternUnits="userSpaceOnUse" width={sp} height={sp} patternTransform="rotate(45)">
          <rect width={sp} height={sp} fill="#fff" />
          <circle cx={sp / 2} cy={sp / 2} r={Math.min(r, sp * 0.7)} fill={INK} />
        </pattern>
      );
    })}
    <pattern id={`${id}-line`} patternUnits="userSpaceOnUse" width={10} height={10} patternTransform="rotate(-30)">
      <rect width={10} height={10} fill="#fff" />
      <rect width={10} height={2.4} fill={INK} />
    </pattern>
  </defs>
);

const NightCity: React.FC<{ id: string }> = ({ id }) => {
  const bs = useMemo(() => {
    const out: { x: number; w: number; h: number }[] = [];
    let x = 30;
    let i = 0;
    while (x < W) {
      const w = 110 + random(`bw${i}`) * 150, h = 380 + random(`bh${i}`) * 700;
      out.push({ x, w, h });
      x += w + 6;
      i++;
    }
    return out;
  }, []);
  return (
    <g>
      <rect x={0} y={150} width={W} height={H} fill={`url(#${id}-t40)`} />
      <circle cx={760} cy={430} r={110} fill="#fff" stroke={INK} strokeWidth={5} />
      {bs.map((b, i) => (
        <g key={i}>
          <rect x={b.x} y={H - 150 - b.h} width={b.w} height={b.h} fill={INK} />
          {Array.from({ length: Math.floor(b.h / 70) }).map((_, r) =>
            Array.from({ length: Math.floor(b.w / 46) }).map((__, c) =>
              random(`win${i}-${r}-${c}`) < 0.22 ? <rect key={`${r}-${c}`} x={b.x + 14 + c * 46} y={H - 150 - b.h + 24 + r * 70} width={22} height={34} fill="#fff" /> : null,
            ),
          )}
        </g>
      ))}
    </g>
  );
};

const DemoIris: React.FC = () => {
  const f = useCurrentFrame();
  // A：夜城 → 光圈收到一扇亮窗；黑场；B：光圈从中心打开
  const close = Easing.in(Easing.cubic)(prog(f, 6, 34));
  const open = Easing.out(Easing.cubic)(prog(f, 48, 74));
  const showB = f >= 46;
  const R = 2300;
  const r = showB ? R * open : R * (1 - close);
  const cx = showB ? 540 : 610, cy = showB ? 960 : 1180;
  return (
    <AbsoluteFill>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ position: "absolute" }}>
        <ToneDefs id="ir" />
        <rect width={W} height={H} fill="#fff" />
        {!showB ? (
          <g>
            <NightCity id="ir" />
            <rect x={590} y={1160} width={40} height={50} fill="#fff" stroke={INK} strokeWidth={3} />
            <g transform="translate(70 200)">
              <rect width={130} height={420} fill="#fff" stroke={INK} strokeWidth={5} />
              <text x={65} y={34} fontFamily={serifStack} fontWeight={700} fontSize={48} fill={INK} style={{ writingMode: "vertical-rl" }}>那天夜里，</text>
            </g>
          </g>
        ) : (
          <g>
            <rect width={W} height={H} fill={`url(#ir-line)`} opacity={0.35} />
            <rect x={120} y={700} width={840} height={520} fill="#fff" stroke={INK} strokeWidth={8} />
            <text x={540} y={1000} textAnchor="middle" fontFamily={serifStack} fontWeight={900} fontSize={230} fill={INK}>三年后</text>
            <text x={540} y={1130} textAnchor="middle" fontFamily={fontStack} fontWeight={700} fontSize={52} fill={INK}>同一扇窗，再也没亮过</text>
          </g>
        )}
        <path d={irisPath(cx, cy, Math.max(0, r))} fill={INK} fillRule="evenodd" />
        {r > 2 && r < 600 ? <circle cx={cx} cy={cy} r={r} fill="none" stroke="#fff" strokeWidth={4} /> : null}
      </svg>
      <div style={{ position: "absolute", left: 60, top: 60, fontFamily: fontStack, fontSize: 40, fontWeight: 700, color: f > 30 && f < 60 ? "#fff" : INK }}>圆形光圈转场 · 收到一点 → 黑场 → 打开</div>
    </AbsoluteFill>
  );
};

// ============ 招式③：网点纸阴影 ============
/** 渐变网点：点径随 y 变化（上密下疏），直接逐点画 */
function gradientDots(x0: number, y0: number, w: number, h: number, sp: number, toneAt: (y: number) => number): string {
  let d = "";
  const c = Math.SQRT1_2;
  // 45° 网格：在旋转坐标里遍历
  const diag = Math.hypot(w, h);
  for (let u = -diag; u < diag; u += sp) {
    for (let v = -diag; v < diag; v += sp) {
      const x = x0 + w / 2 + (u - v) * c, y = y0 + h / 2 + (u + v) * c;
      if (x < x0 - sp || x > x0 + w + sp || y < y0 - sp || y > y0 + h + sp) continue;
      const t = toneAt(y);
      if (t <= 0.01) continue;
      const r = sp * Math.sqrt(t / Math.PI);
      d += `M${(x - r).toFixed(1)} ${y.toFixed(1)}a${r.toFixed(2)} ${r.toFixed(2)} 0 1 0 ${(2 * r).toFixed(2)} 0a${r.toFixed(2)} ${r.toFixed(2)} 0 1 0 ${(-2 * r).toFixed(2)} 0Z`;
    }
  }
  return d;
}

const DemoScreentone: React.FC = () => {
  const f = useCurrentFrame();
  const sky = useMemo(() => gradientDots(48, 150, W - 96, 760, 14, (y) => clamp01(0.75 - ((y - 150) / 760) * 0.75)), []);
  const cx = 540, cy = 1060, R = 330;
  // 每张网点纸一层层“贴上去”：用斜向扫过的裁切矩形揭开
  const layer = (a: number) => Easing.inOut(Easing.cubic)(prog(f, a, a + 12));
  const sweep = (id: string, p: number) => (
    <clipPath id={id}>
      <rect x={-400} y={-400} width={(W + 1600) * p} height={H + 800} transform="rotate(-20 540 960)" />
    </clipPath>
  );
  return (
    <AbsoluteFill>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ position: "absolute" }}>
        <ToneDefs id="st" />
        <defs>
          {sweep("sw0", layer(4))}
          {sweep("sw1", layer(14))}
          {sweep("sw2", layer(26))}
          {sweep("sw3", layer(38))}
          {sweep("sw4", layer(50))}
          <clipPath id="ball"><circle cx={cx} cy={cy} r={R} /></clipPath>
        </defs>
        <rect width={W} height={H} fill={PAPER} />
        <rect x={48} y={150} width={W - 96} height={H - 300} fill="#fff" />
        {/* 天空：渐变网点 */}
        <path d={sky} fill={INK} clipPath="url(#sw0)" />
        {/* 桌面：线网 */}
        <g clipPath="url(#sw1)">
          <rect x={48} y={1300} width={W - 96} height={470} fill="url(#st-line)" />
        </g>
        <line x1={48} y1={1300} x2={W - 48} y2={1300} stroke={INK} strokeWidth={5} />
        {/* 投影 */}
        <g clipPath="url(#sw2)">
          <ellipse cx={cx + 120} cy={1395} rx={360} ry={70} fill="url(#st-t70)" />
          <ellipse cx={cx + 40} cy={1388} rx={210} ry={40} fill={INK} />
        </g>
        {/* 球：白底 → 深 → 中 → 浅 → 高光，四档网点 */}
        <circle cx={cx} cy={cy} r={R} fill="#fff" />
        <g clipPath="url(#ball)">
          <g clipPath="url(#sw2)"><circle cx={cx} cy={cy} r={R} fill="url(#st-t55)" /></g>
          <g clipPath="url(#sw3)">
            <circle cx={cx - 0.16 * R} cy={cy - 0.16 * R} r={1.0 * R} fill="url(#st-t30)" />
          </g>
          <g clipPath="url(#sw4)">
            <circle cx={cx - 0.32 * R} cy={cy - 0.34 * R} r={0.78 * R} fill="url(#st-t10)" />
            <circle cx={cx - 0.42 * R} cy={cy - 0.46 * R} r={0.2 * R} fill="#fff" />
          </g>
        </g>
        <circle cx={cx} cy={cy} r={R} fill="none" stroke={INK} strokeWidth={7} />
        <rect x={48} y={150} width={W - 96} height={H - 300} fill="none" stroke={INK} strokeWidth={9} />
        {/* 色票 */}
        {[10, 30, 55, 70].map((t, i) => (
          <g key={t} transform={`translate(${110 + i * 230} 1630)`} opacity={prog(f, 60 + i * 4, 66 + i * 4)}>
            <rect width={170} height={80} fill={`url(#st-t${t})`} stroke={INK} strokeWidth={3} />
            <text x={85} y={124} textAnchor="middle" fontFamily={fontStack} fontWeight={700} fontSize={36} fill={INK}>{t}%</text>
          </g>
        ))}
      </svg>
      <div style={{ position: "absolute", left: 60, top: 60, fontFamily: fontStack, fontSize: 40, fontWeight: 700, color: INK }}>网点纸 · 按明暗分四档一层层贴</div>
    </AbsoluteFill>
  );
};

// ============ 招式④：照片网点化 + 拟声大字 ============
/** 读本地图：delayRender 等图片加载完 */
export const useImg = (src: string) => {
  const [img, setImg] = useState<HTMLImageElement | null>(null);
  const [handle] = useState(() => delayRender(`加载图片 ${src}`));
  useEffect(() => {
    const i = new Image();
    i.onload = () => { setImg(i); continueRender(handle); };
    i.onerror = () => cancelRender(new Error(`图片加载失败 ${src}`));
    i.src = src;
  }, [src, handle]);
  return img;
};

/** 照片 cover 裁进 w×h，返回灰度数组（0 黑 – 1 白） */
export function lumaOf(img: HTMLImageElement, w: number, h: number, zoom = 1): Float32Array {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  const ctx = c.getContext("2d")!;
  const s = Math.max(w / img.width, h / img.height) * zoom;
  ctx.drawImage(img, (w - img.width * s) / 2, (h - img.height * s) / 2, img.width * s, img.height * s);
  const d = ctx.getImageData(0, 0, w, h).data;
  const out = new Float32Array(w * h);
  for (let i = 0; i < w * h; i++) out[i] = (0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2]) / 255;
  return out;
}

const burst = (cx: number, cy: number, r1: number, r2: number, n: number, seed: string) => {
  let d = "";
  for (let i = 0; i < n * 2; i++) {
    const a = (i / (n * 2)) * Math.PI * 2;
    const r = i % 2 === 0 ? r2 * (0.8 + random(`${seed}${i}`) * 0.4) : r1;
    d += `${i === 0 ? "M" : "L"}${(cx + r * Math.cos(a)).toFixed(1)} ${(cy + r * Math.sin(a)).toFixed(1)}`;
  }
  return d + "Z";
};

const Sfx: React.FC<{ ch: string; f: number; at: number; x: number; y: number; size: number; rot: number; seed: string }> = ({ ch, f, at, x, y, size, rot, seed }) => {
  if (f < at) return null;
  const p = prog(f, at, at + 7);
  const s = 3 - 2 * backOut(p); // 从 3 倍砸到 1 倍，带过冲
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`} opacity={clamp01(p * 3)}>
      <path d={burst(0, 0, size * 0.45, size * 0.78, 14, seed)} fill="#fff" stroke={INK} strokeWidth={8} />
      <text y={size * 0.36} textAnchor="middle" fontFamily={fontStack} fontWeight={900} fontSize={size} fill={INK} stroke="#fff" strokeWidth={size * 0.06} paintOrder="stroke" strokeLinejoin="round">{ch}</text>
    </g>
  );
};

const DemoHalftone: React.FC = () => {
  const f = useCurrentFrame();
  const img = useImg(staticFile("learn/sample/news.jpg"));
  const ref = useRef<HTMLCanvasElement>(null);
  const L = useMemo(() => (img ? lumaOf(img, W, H, 1.0) : null), [img]);
  useLayoutEffect(() => {
    const cv = ref.current;
    if (!cv || !L) return;
    const ctx = cv.getContext("2d")!;
    ctx.fillStyle = PAPER;
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = "#1a2236";
    const sp = 17, c = Math.SQRT1_2, diag = Math.hypot(W, H);
    const reveal = Easing.out(Easing.cubic)(prog(f, 0, 14));
    for (let u = -diag / 2; u < diag / 2; u += sp) {
      for (let v = -diag / 2; v < diag / 2; v += sp) {
        const x = W / 2 + (u - v) * c, y = H / 2 + (u + v) * c;
        if (x < -sp || x > W + sp || y < -sp || y > H + sp) continue;
        const xi = Math.min(W - 1, Math.max(0, x | 0)), yi = Math.min(H - 1, Math.max(0, y | 0));
        // 对比拉开：原图偏亮，压一下
        let dk = clamp01((1 - L[yi * W + xi] - 0.08) * 1.35);
        dk *= 0.86 + 0.14 * Math.sin(f * 0.18 + x * 0.011 + y * 0.006); // “呼吸”
        const r = sp * 0.62 * Math.sqrt(dk) * reveal;
        if (r < 0.4) continue;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }, [f, L]);
  // 砸字时整屏震
  const shakeAmp = (a: number) => (f >= a && f < a + 9 ? (1 - (f - a) / 9) * 26 : 0);
  const amp = shakeAmp(24) + shakeAmp(54);
  const sx = (random(`hx${f}`) - 0.5) * 2 * amp, sy = (random(`hy${f}`) - 0.5) * 2 * amp;
  return (
    <AbsoluteFill style={{ background: PAPER }}>
      <div style={{ position: "absolute", inset: 0, transform: `translate(${sx}px, ${sy}px)` }}>
        <canvas ref={ref} width={W} height={H} style={{ position: "absolute", inset: 0 }} />
        <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
          <Sfx ch="轰" f={f} at={24} x={420} y={1380} size={430} rot={-9} seed="b1" />
          <Sfx ch="咔" f={f} at={54} x={800} y={470} size={260} rot={12} seed="b2" />
        </svg>
      </div>
      <div style={{ position: "absolute", left: 60, top: 60, fontFamily: fontStack, fontSize: 40, fontWeight: 700, color: INK, background: PAPER, padding: "6px 14px" }}>照片网点化 · 拟声大字砸下</div>
    </AbsoluteFill>
  );
};

export const demos: Demo[] = [
  { id: "L-manga-speedlines", component: DemoSpeedLines, frames: 90 },
  { id: "L-manga-iris", component: DemoIris, frames: 90 },
  { id: "L-manga-screentone", component: DemoScreentone, frames: 90 },
  { id: "L-manga-halftone", component: DemoHalftone, frames: 90 },
];
