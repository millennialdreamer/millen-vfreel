import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "../lib/theme";
import { springIn, enterOpacity } from "../lib/anim";

type Props = {
  text: string;                 // 用 \n 分行
  theme: Theme;
  highlight?: string[];         // 这些子串用强调色
  size?: number;
  weight?: number;
  align?: "left" | "center";
  stagger?: number;             // 每个字间隔帧数
  delay?: number;
  color?: string;
};

/** 大字逐字弹入；中文按字拆，英文/数字按词拆 */
export const KineticText: React.FC<Props> = ({
  text, theme, highlight = [], size = 96, weight = 800, align = "center", stagger = 2, delay = 0, color,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const rows = text.split("\n");
  let i = 0;
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: size * 0.25, alignItems: align === "center" ? "center" : "flex-start", width: "100%" }}>
      {rows.map((row, ri) => {
        const tokens = tokenize(row);
        const marks = markHighlights(row, highlight);
        let pos = 0;
        return (
          <div key={ri} style={{ display: "flex", flexWrap: "wrap", justifyContent: align === "center" ? "center" : "flex-start",
            fontSize: size, fontWeight: weight, lineHeight: 1.2, letterSpacing: size * 0.02 }}>
            {tokens.map((tok, ti) => {
              const start = pos; pos += tok.length;
              const hl = marks.slice(start, start + tok.length).some(Boolean);
              const s = springIn(frame, fps, delay + i++ * stagger);
              return (
                <span key={ti} style={{ display: "inline-block", whiteSpace: "pre",
                  color: hl ? theme.accent : (color ?? theme.fg),
                  opacity: enterOpacity(s), translate: `0px ${(1 - s) * 0.5 * size}px`, scale: `${0.8 + 0.2 * s}` }}>
                  {tok}
                </span>
              );
            })}
          </div>
        );
      })}
    </div>
  );
};

const UNIT = /[万亿千百元年岁倍%]/;   // 数字后面紧跟的单位并进同一块，弹入时不会在「100」和「万」之间露缝（2026-11-06 验收）
const tokenize = (row: string): string[] => {
  const out: string[] = [];
  let buf = "";
  for (const ch of Array.from(row)) {
    if (/[A-Za-z0-9.%,$€¥+\-]/.test(ch)) { buf += ch; continue; }
    if (buf && /[0-9]$/.test(buf) && UNIT.test(ch)) { buf += ch; continue; }
    if (buf) { out.push(buf); buf = ""; }
    out.push(ch);
  }
  if (buf) out.push(buf);
  return out;
};

const markHighlights = (row: string, highlight: string[]): boolean[] => {
  const marks = new Array(row.length).fill(false);
  for (const h of highlight) {
    if (!h) continue;
    let from = 0;
    for (;;) {
      const idx = row.indexOf(h, from);
      if (idx === -1) break;
      for (let k = idx; k < idx + h.length; k++) marks[k] = true;
      from = idx + h.length;
    }
  }
  return marks;
};
