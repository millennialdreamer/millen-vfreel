// 发布封面不再截成片第 0.5 秒，单独渲一张。
// 两种：有人物/现场照 → 满屏照片 + 两条冲突大字；没有照 → 红卡纸 + 一个砸下来的大数字。
// 写法：script.json 顶层 "cover": {"img": "news.jpg"?, "lines": ["11天", "又被请回来"], "kicker": "英伟达", "big": "7000亿"?, "ask": "规则输给了谁？"?}
// 图片由 vf publish 读成 data URL 传进来（不依赖 public/episode 当前是哪一集）。
import React from "react";
import { AbsoluteFill, Img } from "remotion";
import { fontStack } from "./core";
import { INK, PAPER, PaperBg, RED, YEL } from "./vtplA";
import { isBaseId } from "../shots/bases";
import { BaseCover, type BaseCoverProps } from "../shots/cover";

export type CoverProps = { img?: string; lines: string[]; kicker?: string; big?: string; ask?: string; fy?: number; base?: string } & Partial<Pick<BaseCoverProps, "kind" | "img2" | "shot" | "sign" | "bed" | "fy2">>;

const Bar: React.FC<{ text: string; size: number; bg: string; color: string; rot: number; top: number; left?: number }> = ({ text, size, bg, color, rot, top, left = 50 }) => (
  <div style={{ position: "absolute", left, top, transform: `rotate(${rot}deg)`, filter: "drop-shadow(0 14px 16px rgba(0,0,0,.5))" }}>
    <div style={{ background: bg, padding: `${size * 0.1}px ${size * 0.26}px`, fontFamily: fontStack, fontWeight: 900, fontSize: size, lineHeight: 1.08, color, whiteSpace: "nowrap", letterSpacing: -size * 0.03 }}>{text}</div>
  </div>
);

const fit = (t: string, max: number, room = 960) => Math.min(max, Math.floor(room / Math.max(1, Array.from(t).reduce((s, c) => s + (/[0-9.%+\-]/.test(c) ? 0.58 : 1), 0)) / 1.02));

export const Cover: React.FC<CoverProps> = ({ img, lines, kicker, big, ask, fy = 0.25, base, ...rest }) => {
  if (isBaseId(base)) {   // 有底座的片：统一骨架的封面（src/shots/cover.tsx），强调色跟底座走
    return <BaseCover {...(rest as object)} base={base} img={img} lines={lines} kicker={kicker} big={big} fy={fy} />;
  }
  const ls = lines.slice(0, 2);
  const body = <>
    {kicker ? <div style={{ position: "absolute", left: 50, top: 110, background: RED, color: "#fff", fontFamily: fontStack, fontWeight: 900, fontSize: 52, padding: "10px 28px", transform: "rotate(-3deg)" }}>{kicker}</div> : null}
    {big ? <div style={{ position: "absolute", left: 0, right: 0, top: img ? 560 : 380, display: "flex", justifyContent: "center", transform: "rotate(-4deg)" }}>
      <div style={{ background: PAPER, padding: "6px 40px", fontFamily: fontStack, fontWeight: 900, fontSize: fit(big, 360, 900), color: INK, letterSpacing: -10, filter: "drop-shadow(0 18px 20px rgba(0,0,0,.5))" }}>{big}</div></div> : null}
    {ls.map((t, i) => <Bar key={i} text={t} size={fit(t, 190)} bg={i === 0 ? PAPER : YEL} color={INK} rot={i ? 2 : -3} top={(big ? 1000 : 900) + i * 230} left={i ? 90 : 40} />)}
    {ask ? <Bar text={ask} size={fit(ask, 80, 900)} bg={INK} color={PAPER} rot={-2} top={(big ? 1000 : 900) + ls.length * 230 + 20} left={70} /> : null}
  </>;
  if (!img) return <PaperBg heat="hot">{body}</PaperBg>;
  return <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
    <Img src={img} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", objectPosition: `50% ${fy * 100}%`, filter: "contrast(1.1) saturate(1.1)" }} />
    <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.35) 0%, rgba(0,0,0,0) 25%, rgba(0,0,0,.15) 45%, rgba(0,0,0,.7) 80%)" }} />
    {body}
  </AbsoluteFill>;
};
