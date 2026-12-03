// 热点成片的通用镜头每句画面只由 script.json 里这句的 visual 决定，不写代码。
// visual 写法：{"tpl": "Slam" | "Quote" | "Closeup" | "Compare" | "Steps" | "Mosaic", "heat": "cold" | "hot", ...模板字段}
// 第一句可以是 {"component": "newsphoto.NewsPhoto", "src", "headline", "kicker", "credit"} → 满屏新闻原图 + 纸条大标题（第 0 帧就完整）。
// 写不出 tpl 的句子退成：纸底 + 一条提炼大字（visual.say，没有就用 onScreen），保证不空屏。
import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import type { SceneComponent } from "../types";
import { Opener, PaperBg, Say, TEMPLATES, type Heat } from "./vtplA";
import { PLUS } from "./vtplPlus";   // 11-28 第二批模板：Timeline / Line / Balance / Dots / Bars
import { BaseCtx, ShotCtx, beatsOf } from "../shots/parts";
import { Opener as BOpener, SHOTS, SayOnly } from "../shots/shots";
import { ROUTES } from "../shots/routes";
import { ROUTES2 } from "../shots/routes2";   // 第二批：卫星、三维大场面、重音字、换段、分流、占比、排名、聊天   // 学过的画法接成的镜头：小人、地图、图标、机制链

const ALL = { ...TEMPLATES, ...PLUS } as Record<string, React.FC<any>>;

type V = Record<string, unknown> & { tpl?: string; component?: string; heat?: Heat; say?: string; sayHl?: string; bed?: string; band?: boolean };

export const CollageShot: SceneComponent = ({ line }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const v = ((line as unknown as { visual?: V }).visual ?? {}) as V;
  const base = React.useContext(BaseCtx);
  // 第一句跳过进场（12-04）：timeline.py 按 vidfactory/picture.py 的 lead_in 写了 visual.pre，这句的钟从那一秒开演，
  // 成片第 0 帧（片头定格也是这一帧）就是第二拍已经站稳的样子；第三拍的东西照样后进来。
  const d = f / fps + (base && typeof v.pre === "number" ? v.pre : 0);
  if (base) {   // 11-28 起：剧本写了 base，就按底座画（字段和旧模板一样）
    if (v.component === "newsphoto.NewsPhoto" || v.tpl === "Opener") {
      return <BOpener d={d} src={String(v.src ?? "news.jpg")} headline={String(v.headline ?? line.onScreen ?? "")} kicker={v.kicker as string | undefined} credit={String(v.credit ?? "")} />;
    }
    // 11-29 画面升级：告诉零件这一句多长（分拍、镜头运动用）、铺什么底、结论要不要压色带。
    // 铺底和色带：出片时 timeline.py 已按每句内容配好写进 visual（规则只在 vidfactory/picture.py 一处）；没写的（自查合成）铺网格、不压色带。
    const len = (line.speechFrames || line.durationInFrames || 120) / fps;
    const bt = beatsOf(len);
    const num = (x: unknown) => (typeof x === "number" ? x : undefined);
    // 砸点（镜头在这些时刻顶一下）：出片时 timeline.py 按 vidfactory/picture.py 的 hits 算好写进 visual.hits，声音用的是同一份；
    // 没写的（自查合成）用通用的第二、三拍。
    const info = { len, bed: v.bed === "none" ? null : (v.bed as string | undefined) ?? "grid", ...bt,
      hits: Array.isArray(v.hits) ? (v.hits as unknown[]).filter((x): x is number => typeof x === "number") : [num(v.sayAt) ?? bt.t2, num(v.noteAt) ?? num(v.stampAt) ?? bt.t3],
      band: v.band === true };
    const S = v.tpl ? ({ ...SHOTS, ...ROUTES, ...ROUTES2 } as Record<string, React.FC<any>>)[v.tpl] : undefined;
    if (S) { const { tpl: _t, bed: _b, band: _n, hits: _h, pre: _p, ...p } = v; return <ShotCtx.Provider value={info}><S d={d} {...p} /></ShotCtx.Provider>; }
    const say0 = String(v.say ?? line.onScreen ?? "").trim() || Array.from(line.text).slice(0, 10).join("");
    return <ShotCtx.Provider value={info}><SayOnly d={d} say={say0} sayHl={v.sayHl} /></ShotCtx.Provider>;
  }
  if (v.component === "newsphoto.NewsPhoto" || v.tpl === "Opener") {
    return <Opener d={d} src={String(v.src ?? "news.jpg")} headline={String(v.headline ?? line.onScreen ?? "")} kicker={v.kicker as string | undefined} credit={String(v.credit ?? "")} />;
  }
  const T = v.tpl ? ALL[v.tpl] : undefined;
  if (T) { const { tpl: _t, ...p } = v; return <T d={d} {...p} />; }
  const say = String(v.say ?? line.onScreen ?? "").trim() || Array.from(line.text).slice(0, 10).join("");
  return <PaperBg heat={v.heat ?? "hot"}><Say d={d} text={say} hl={v.sayHl} y={560} at={0.05} /></PaperBg>;
};

/** 给 ids 里的每一句都挂 CollageShot */
export const collageScenes = (ids: string[]) => Object.fromEntries(ids.map((id) => [id, CollageShot]));
