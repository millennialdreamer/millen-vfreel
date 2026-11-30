import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { themeKind, withAlpha } from "../lib/theme";
import type { Theme } from "../lib/theme";
import { fontStack, loraStack, serifStack } from "../lib/fonts";
import { BaseCtx } from "../shots/parts";
import { captionChunks, clampBoth, isLatinText, splitCaption } from "../lib/anim";

export type CapMode = "full" | "quiet" | "hidden" | "pop" | "plain";
type Props = { text: string; speechFrames: number; theme: Theme; bottom?: number; en?: string; emph?: string; charAt?: number[] | null; mode?: CapMode };

/**
 * 底部字幕，按说话进度逐字点亮：有 charAt（字级对齐）就按真实开口时刻，没有就整句线性推进。
 * 文字用 geometricPrecision 渲染、位移以基线为轴（snapcn：缩放/位移时字形不逐帧吸附像素网格，抖动 0.284→0.014px）。
 * nocturne：一行宋体（≤18 字不换行）+ 英文 Lora Italic 第二行，emph 词染金，无底框（对标 Vibe知识大赏）。
 * editorial / datanews / chalk（2026-11-19 风格卡 docs/styles/）：同一套逐字点亮，字体/对齐/位置/颜色跟主题走——
 *   亮底用深色字、不加黑投影（改用纸色描边防压图）；editorial/datanews 左对齐到网格左边距（capX）。
 * 英文副字幕：暗底 fg 80% 不透明、亮底 fg 74%（theme.capEn 可覆盖），不再用 muted（55% 太灰）。
 * mode（每句 capMode）：full=现状；quiet=只显示中文、小一号、不染金、无英文（顶部已有大字的句子用，避免三重重复）；hidden=不显示。
 * pop没念到的字不出现，念到一个字弹一个（放大回弹），重点词大一号染色，不配英文；整段一屏不超过 8 字。
 * plain白字 50 号、3px 黑细边，一段（≤12 字）整段出现、不跳不染色，按配音换段。
 * 其它主题（classic）：黑体 + 毛玻璃框。位置在 9:16 安全区内（避开平台底部 UI）。
 */
export const Caption: React.FC<Props> = ({ text, speechFrames, theme, bottom: bottomProp, en, emph: emphProp, charAt, mode = "full" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const baseNow = React.useContext(BaseCtx);
  const lightBase = !!baseNow && baseNow.id !== "A";
  if (mode === "hidden") return null;
  const kind = themeKind(theme);
  const nocturne = kind !== "classic";
  const quiet = mode === "quiet";
  const emph = quiet ? undefined : emphProp;
  const bottom = bottomProp ?? theme.capBottom ?? 400;
  const left = theme.capAlign === "left";
  const size = Math.round((theme.capSize ?? 56) * (quiet ? 0.74 : 1));
  const oneLine = left ? Math.floor(860 / (size + 3)) : 18;        // 左对齐只有 capX..984 的宽度，按字号算一行能放几个字
  const rows = nocturne && text.length <= oneLine ? [text] : splitCaption(text, left ? oneLine : 16);
  const chars = rows.join("");
  const revealed = Math.ceil(interpolate(frame, [0.1 * fps, speechFrames], [0, chars.length], clampBoth));
  const emphAt = emph ? text.indexOf(emph) : -1;
  const isEmph = (idx: number) => emphAt >= 0 && idx >= emphAt && idx < emphAt + (emph?.length ?? 0);
  const enIn = interpolate(frame, [0.2 * fps, 0.7 * fps], [0, 1], clampBoth);
  let seen = 0;
  // chars 第 i 个字 → text 去掉空白后的第几个字（charAt 按这个编号）
  const nsIndex: number[] = []; { let k = 0; for (const ch of Array.from(chars)) nsIndex.push(/\s/.test(ch) ? -1 : k++); }
  const gold = theme.gold ?? theme.accent;
  const light = !!theme.light;
  const enColor = theme.capEn ?? withAlpha(theme.fg, light ? 0.74 : 0.8);
  // 亮底：纸色描边（4 向 0 模糊投影）防止字压在图上糊掉；暗底：沿用黑色柔影
  const halo = light ? `0 0 3px ${theme.bg}, 0 0 8px ${theme.bg}, 0 0 14px ${theme.bg}` : "0 2px 18px rgba(0,0,0,0.9)";
  const enHalo = light ? `0 0 3px ${theme.bg}, 0 0 10px ${theme.bg}` : "0 2px 14px rgba(0,0,0,0.9)";
  const capFont = theme.sans ? fontStack : serifStack;
  if (mode === "plain") {
    // 11-28：浅色底座（B–E）上白字黑边太淡，黑边加粗到 7px；字还是白字黑边（全账号不变）
    const all = Array.from(text);
    const nsAll: number[] = []; { let k = 0; for (const ch of all) nsAll.push(/\s/.test(ch) ? -1 : k++); }
    const onset = (i: number) => (charAt && nsAll[i] >= 0 && charAt[nsAll[i]] != null ? charAt[nsAll[i]] * fps : 0.05 * fps + (i / Math.max(1, all.length)) * Math.max(1, speechFrames - 0.1 * fps));
    const chunks = captionChunks(text, 12);
    let cur = 0;
    for (let c = 1; c < chunks.length; c++) if (frame >= onset(chunks[c][0]) - 2) cur = c;
    const [c0, c1] = chunks[cur];
    const latin = isLatinText(text);
    const shown = all.slice(c0, c1).join("").trim().replace(latin ? /[,.;:]+$/ : /[，。；：、,;:]+$/, "");
    return (
      <div style={{ position: "absolute", left: 0, right: 0, bottom: 420, textAlign: "center", fontFamily: fontStack, fontWeight: 800, fontSize: latin ? 44 : 50,
        color: "#fff", WebkitTextStroke: `${lightBase ? (latin ? 6 : 7) : 3}px #111`, paintOrder: "stroke fill", letterSpacing: latin ? 2 : 1, whiteSpace: "pre", textRendering: "geometricPrecision" }}>{shown}</div>
    );
  }
  if (mode === "pop") {
    const all = Array.from(text);
    const nsAll: number[] = []; { let k = 0; for (const ch of all) nsAll.push(/\s/.test(ch) ? -1 : k++); }
    const onset = (i: number) => (charAt && nsAll[i] >= 0 && charAt[nsAll[i]] != null ? charAt[nsAll[i]] * fps : 0.05 * fps + (i / Math.max(1, all.length)) * Math.max(1, speechFrames - 0.1 * fps));
    const chunks = captionChunks(text, 8);
    let cur = 0;
    for (let c = 1; c < chunks.length; c++) if (frame >= onset(chunks[c][0]) - 1) cur = c;
    const [c0, c1] = chunks[cur];
    const popSize = Math.round((theme.capSize ?? 56) * 1.25);
    const ink = light ? "#111" : "#fff", edge = light ? "#fff" : "#000";
    return (
      <div style={{ position: "absolute", left: 0, right: 0, bottom, display: "flex", justifyContent: "center", alignItems: "flex-end" }}>
        <div key={cur} style={{ fontFamily: fontStack, fontWeight: 900, fontSize: popSize, letterSpacing: 1, whiteSpace: "pre", lineHeight: 1.2,
          WebkitTextStroke: `10px ${edge}`, paintOrder: "stroke fill", textRendering: "geometricPrecision" }}>
          {all.slice(c0, c1).map((ch, ci) => {
            const idx = c0 + ci;
            if ("，。；：、,;:".includes(ch)) return null;
            let src = idx; while (src > c0 && "！？!?".includes(all[src])) src--;
            const at = onset(src);
            if (frame < at) return null;                                   // 没念到的字不出现
            const k = interpolate(frame, [at, at + 2, at + 5], [1.45, 0.92, 1], clampBoth);
            const e = isEmph(idx);
            return <span key={ci} style={{ display: "inline-block", color: e ? gold : ink, fontSize: e ? popSize * 1.3 : popSize,
              transform: `scale(${k})`, transformOrigin: "50% 80%" }}>{ch}</span>;
          })}
        </div>
      </div>
    );
  }
  if (nocturne) {
    // 分屏（11-19 对标爆款）：句子按句内标点切成短语，一屏只显示当前这段、永远单行；段的起止跟逐字时间轴走
    const all = Array.from(text);
    const nsAll: number[] = []; { let k = 0; for (const ch of all) nsAll.push(/\s/.test(ch) ? -1 : k++); }
    const onset = (i: number) => (charAt && nsAll[i] >= 0 && charAt[nsAll[i]] != null ? charAt[nsAll[i]] * fps : 0.1 * fps + (i / Math.max(1, all.length)) * Math.max(1, speechFrames - 0.1 * fps));
    const maxCh = Math.max(6, Math.min(12, Math.floor(860 / (size + 4))));
    const chunks = captionChunks(text, maxCh);
    let cur = 0;
    for (let c = 1; c < chunks.length; c++) if (frame >= onset(chunks[c][0]) - 2) cur = c;   // 下一段开口前 2 帧换屏
    const [c0, c1] = chunks[cur];
    const trim = (s: string) => s.replace(/[，。；：、,;:]+$/, "");
    const shown = trim(all.slice(c0, c1).join(""));
    const enSize = en ? Math.min(34, Math.floor(880 / Math.max(1, en.length * 0.5))) : 34;
    return (
      <div style={{ position: "absolute", left: left ? theme.capX ?? 96 : 0, right: left ? undefined : 0, bottom, display: "flex", flexDirection: "column", alignItems: left ? "flex-start" : "center", gap: quiet ? 8 : 12 }}>
        {[shown].map((row, ri) => (
          <div key={`${ri}-${cur}`} style={{ fontFamily: capFont, fontSize: size, fontWeight: theme.sans ? (quiet ? 600 : 800) : 600, letterSpacing: theme.sans ? 1 : 2, whiteSpace: "pre", lineHeight: 1.25, textRendering: "geometricPrecision",
            textShadow: halo }}>
            {Array.from(row).map((ch, ci) => {
              const idx = c0 + ci;
              const e = isEmph(idx);
              const ns = nsAll[idx];
              // 逐字模糊浮现（Remocn caption-blur-in）：这个字被读到后 5 帧内 模糊 6px→0、上浮 10px→0、暗→亮
              let src = idx; while (src > c0 && "，。；：、,;:！？!?".includes(all[src])) src--;   // 标点跟前一个字一起亮（句末"？"后面没有字可借时间，原来一直是灰的）
              const at = onset(src);
              const k = interpolate(frame, [at, at + 5], [0, 1], clampBoth);
              const base = quiet ? 0.8 * k : 0.62 + 0.38 * k;   // quiet：整体压暗一档、没读到的字不显示（11-19 评审：大数字句字幕提前泄题）
              return <span key={ci} style={{ display: "inline-block", color: e ? gold : theme.fg, opacity: base,
                filter: k > 0 && k < 1 ? `blur(${6 * (1 - k)}px)` : undefined, transform: `translateY(${k > 0 ? 10 * (1 - k) : 0}px)`,   // 只在亮起那 5 帧里模糊上浮；没读到的字清楚、只是暗
                borderBottom: e ? `${theme.sans ? 5 : 2}px solid ${gold}` : "none", paddingBottom: e ? 4 : 0 }}>{ch}</span>;
            })}
          </div>
        ))}
        {en && !quiet ? (
          <div style={{ fontFamily: loraStack, fontStyle: "italic", fontSize: enSize, fontWeight: light ? 500 : 400, color: enColor, letterSpacing: 0.3, opacity: enIn,
            whiteSpace: "nowrap", textAlign: left ? "left" : "center", textShadow: enHalo }}>{en}</div>   /* 英文永远一行：按长度缩字号 */
        ) : null}
      </div>
    );
  }
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom, display: "flex", justifyContent: "center" }}>
      <div style={{ background: "rgba(0,0,0,0.45)", backdropFilter: "blur(14px)", borderRadius: 24,
        padding: "22px 40px", maxWidth: 940, textAlign: "center", lineHeight: 1.35 }}>
        {rows.map((row, ri) => (
          <div key={ri} style={{ fontSize: 54, fontWeight: 600, letterSpacing: 2, whiteSpace: "pre" }}>
            {Array.from(row).map((ch, ci) => {
              const idx = seen++;
              const on = idx < revealed;
              return <span key={ci} style={{ color: on ? theme.fg : theme.muted, opacity: on ? 1 : 0.55 }}>{ch}</span>;
            })}
          </div>
        ))}
      </div>
    </div>
  );
};
