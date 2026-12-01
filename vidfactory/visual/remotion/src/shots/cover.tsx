// 发布封面。
// 统一的是骨架：一律深底白字、同一套字（特粗黑体）、同一个位置的主体名小标、同一条强调色带压第二行、所有字都在中间 3:4 里（抖音主页把封面居中裁成 3:4）。
// 深底是 11-29 全盘检查后定的：底座有黑有白有米色，封面跟着换底的话主页九宫格会花；片子里面仍然各用各的底座。
// 因题材变的是：强调色（跟这条片的底座走，底座本来就是按题材选的）、主体（kind）：
//   face 人物或现场照满屏 / versus 两方对峙 / number 一个大数 / post 一张原帖截图 / word 只有字。
// 版式只有一种：主体在上，两行字在下，第二行压色带。
// 规矩在 .claude/skills/millen-vfreel/4b-cover.md；选 kind、查字数和「和标题重不重复」在 vidfactory/cover.py。
import React from "react";
import { AbsoluteFill, Img } from "remotion";
import { fontStack, LANG } from "../lib/fonts";
import { BASES, type BaseId } from "./bases";
import { rnd, src, units } from "./parts";

export type CoverKind = "face" | "versus" | "number" | "post" | "word";
export type BaseCoverProps = { base: BaseId; kind?: CoverKind; lines: string[]; kicker?: string; img?: string; img2?: string; shot?: string;
  big?: string; sign?: string; bed?: "bars" | "people" | "grid"; fy?: number; fy2?: number };

const X0 = 60, W = 960;                    // 字的左右边界
const SAFE_TOP = 240;                       // 中间 3:4（y 240–1680）：主页格子只露这一段，字都放在里面
const F: React.CSSProperties = { fontFamily: fontStack, fontWeight: 900, whiteSpace: "nowrap" };
const JA_DROP = LANG === "ja" ? 0.1 : 0;      // 日文用系统的 Hiragino，字在行里偏上，往下挪 0.1 个字高才和色带对齐
const fitc = (t: string, max: number, room = W) => Math.max(60, Math.min(max, Math.floor(room / Math.max(1, units(t)) / 1.03)));

// 封面自己的底：不跟底座走
const G = { bg: "#0B0C0E", ink: "#FFFFFF", faint: "#4A4F57", rule: "#2E3238" };
/** 强调色太暗（瑞士网格的深蓝、财经报纸的酒红）时，压在深底上的大数改用白色，色带照用强调色 */
const bright = (hex: string) => { const [r, g, b] = [1, 3, 5].map((i) => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.1; };

/** 代码画的底：没有照片时不留空底（和片里的铺底是同一套：柱子讲钱、小人讲人数、网格讲数据） */
const Bed: React.FC<{ accent: string; kind: "bars" | "people" | "grid" }> = ({ accent, kind }) => (
  <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
    {kind === "bars" ? Array.from({ length: 12 }, (_, i) => { const h = 300 + rnd(i + 3) * 420 + i * 62; const on = i === 11 || i === 8;
      return <rect key={i} x={i * 90 + 12} y={1500 - h} width={66} height={h} fill={on ? accent : G.faint} opacity={on ? 0.6 : 0.26} />; })
    : kind === "people" ? Array.from({ length: 14 * 19 }, (_, i) => { const c = i % 14, r = Math.floor(i / 14); const x = c * 80 + (r % 2 ? 40 : 0) + 10, y = r * 76 + 60; const on = rnd(i * 3 + 1) > 0.66;
      return <g key={i} opacity={on ? 0.75 : 0.26} fill={on ? accent : G.faint}><circle cx={x} cy={y} r={11} /><rect x={x - 14} y={y + 14} width={28} height={26} rx={11} /></g>; })
    : <>{Array.from({ length: 13 }, (_, i) => <line key={`v${i}`} x1={i * 90} x2={i * 90} y1={0} y2={1920} stroke={G.rule} strokeWidth={i % 4 === 0 ? 3 : 1.5} />)}
        {Array.from({ length: 22 }, (_, i) => <line key={`h${i}`} x1={0} x2={1080} y1={i * 90} y2={i * 90} stroke={G.rule} strokeWidth={i % 4 === 0 ? 3 : 1.5} />)}</>}
  </svg>
);

const Photo: React.FC<{ s: string; fy: number; style?: React.CSSProperties }> = ({ s, fy, style }) =>
  <Img src={src(s)} style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", objectFit: "cover", objectPosition: `50% ${fy * 100}%`, filter: "contrast(1.08) saturate(1.06)", ...style }} />;

/** 大数：数字特大，后面的单位（亿、%、天）小一号 */
const Big: React.FC<{ value: string; top: number; h: number; color: string }> = ({ value, top, h, color }) => {
  const m = value.match(/^([-+−]?[\d.,]+)(.*)$/); const n = m ? m[1] : value, u = m ? m[2] : "";
  const fs = Math.min(h * 0.86, Math.floor((W + 20) / Math.max(1, units(n) + units(u) * 0.52) / 1.02));
  return <div style={{ position: "absolute", left: X0 - 10, top, width: W + 20, height: h, display: "flex", alignItems: "center", ...F, fontSize: fs, lineHeight: 1, letterSpacing: -fs * 0.04, color }}>
    <span>{n}</span>{u ? <span style={{ fontSize: fs * 0.52, marginLeft: fs * 0.03, letterSpacing: 0, alignSelf: "flex-end", paddingBottom: fs * 0.1 }}>{u}</span> : null}
  </div>;
};

export const BaseCover: React.FC<BaseCoverProps> = (p) => {
  const b = BASES[p.base];
  const kind: CoverKind = p.kind ?? (p.img && p.img2 ? "versus" : p.img ? "face" : p.shot ? "post" : p.big ? "number" : "word");
  const [l1 = "", l2 = ""] = p.lines.map((t) => t.trim()).filter(Boolean);
  const photo = kind === "face" || kind === "versus";
  const bg = photo ? "#000" : G.bg, ink = G.ink;                     // 一律深底白字
  const hero = { top: SAFE_TOP + 110, h: 720 };                      // 主体（大数、截图卡片）占的那一段
  const photoH = 1920, y1 = 1108, y2 = 1330;                         // 两行字的位置；色带底边约 1610，在主页格子（到 1680）以内
  const s1 = fitc(l1, kind === "word" ? 340 : 190), s2 = fitc(l2 || l1, kind === "word" ? 300 : 216, W - 40);
  const wy = 960 - (s1 * 1.2 + s2 * 1.3) / 2;   // 纯字版：两行在中间 3:4 里上下居中
  const shadow = photo ? "0 6px 26px rgba(0,0,0,.75), 0 0 3px rgba(0,0,0,.9)" : undefined;

  const subject = kind === "face" ? <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: photoH, overflow: "hidden" }}><Photo s={p.img!} fy={p.fy ?? 0.2} /></div>
    : kind === "versus" ? <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: photoH, overflow: "hidden" }}>
        <Photo s={p.img!} fy={p.fy ?? 0.2} style={{ width: "62%", clipPath: "polygon(0 0, 100% 0, 80% 100%, 0 100%)" }} />
        <Photo s={p.img2!} fy={p.fy2 ?? 0.2} style={{ left: "38%", width: "62%", clipPath: "polygon(20% 0, 100% 0, 100% 100%, 0 100%)", filter: "grayscale(1) contrast(1.15)" }} />
        <svg width={1080} height={photoH} style={{ position: "absolute", inset: 0 }}><line x1={1080 * 0.62} y1={0} x2={1080 * 0.38 + 1080 * 0.62 * 0.0} y2={photoH} stroke={b.accent} strokeWidth={14} /></svg>
        <div style={{ position: "absolute", left: 540 - 86, top: 640 - 86, width: 172, height: 172, borderRadius: 86, background: b.accent, color: b.onAccent, display: "flex", alignItems: "center", justifyContent: "center", ...F, fontSize: fitc(p.sign ?? "VS", 96, 140), boxShadow: "0 10px 30px rgba(0,0,0,.5)" }}>{p.sign ?? "VS"}</div>
      </div>
    : kind === "number" ? <><Bed accent={b.accent} kind={p.bed ?? "grid"} /><Big value={p.big ?? ""} top={hero.top} h={hero.h} color={bright(b.accent) ? b.accent : G.ink} /></>
    : kind === "post" ? <><Bed accent={b.accent} kind="grid" />
        <div style={{ position: "absolute", left: 0, top: hero.top, width: 1080, height: hero.h, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <div style={{ width: 930, maxHeight: hero.h - 40, transform: "rotate(-3deg)", borderRadius: 26, overflow: "hidden", background: "#fff", display: "flex", boxShadow: "0 30px 70px rgba(0,0,0,.7)" }}>
            <Img src={src(p.shot!)} style={{ width: "100%", height: "auto", alignSelf: "flex-start" }} /></div></div></>
    : <Bed accent={b.accent} kind={p.bed ?? "grid"} />;

  return <AbsoluteFill style={{ background: bg, overflow: "hidden" }}>
    {subject}
    {photo ? <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.42) 0%, rgba(0,0,0,0) 20%, rgba(0,0,0,0) 44%, rgba(0,0,0,.84) 62%, #000 86%)" }} /> : null}
    {!photo ? <AbsoluteFill style={{ background: `linear-gradient(to top, ${G.bg} 0%, ${G.bg} 22%, transparent 50%)` }} /> : null}
    {p.kicker ? <div style={{ position: "absolute", left: X0, top: SAFE_TOP + 22, background: b.accent, color: b.onAccent, ...F, fontSize: 50, lineHeight: 1, padding: "14px 24px 16px" }}>{p.kicker}</div> : null}
    {l1 ? <div style={{ position: "absolute", left: X0, top: (kind === "word" ? wy : y1) + s1 * JA_DROP, ...F, fontSize: s1, lineHeight: 1.06, letterSpacing: -s1 * 0.03, color: ink, textShadow: shadow }}>{l1}</div> : null}
    {l2 ? <>
      <div style={{ position: "absolute", left: -60, top: (kind === "word" ? wy + s1 * 1.2 : y2) - s2 * 0.1, width: 1200, height: s2 * 1.3, background: b.accent, transform: "rotate(-2deg)", boxShadow: photo ? "0 14px 34px rgba(0,0,0,.45)" : undefined }} />
      {/* 上下各留 0.3 个字高的空：这行是转过角度的，字体的字形比它自己报的行高还高时（日文的 Hiragino），不留空会被削掉顶 */}
      <div style={{ position: "absolute", left: X0, top: (kind === "word" ? wy + s1 * 1.2 : y2) + s2 * (JA_DROP - 0.3), padding: `${s2 * 0.3}px 0`, ...F, fontSize: s2, lineHeight: 1.1, letterSpacing: -s2 * 0.03, color: b.onAccent, transform: "rotate(-2deg)", transformOrigin: "0 50%" }}>{l2}</div>
    </> : null}
  </AbsoluteFill>;
};
