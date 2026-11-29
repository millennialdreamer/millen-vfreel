import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "../lib/theme";
import { springIn, enterOpacity } from "../lib/anim";

/** 一排小标签（关键词 chips），依次弹入 */
export const Tags: React.FC<{ items: string[]; theme: Theme; delay?: number }> = ({ items, theme, delay = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div style={{ display: "flex", gap: 16, flexWrap: "wrap", justifyContent: "center" }}>
      {items.map((t, i) => {
        const s = springIn(frame, fps, delay + i * 4);
        return (
          <div key={i} style={{ padding: "12px 28px", borderRadius: 999, background: theme.surface, border: `2px solid ${theme.accent}55`,
            fontSize: 34, fontWeight: 600, color: theme.fg, opacity: enterOpacity(s), translate: `0px ${(1 - s) * 20}px` }}>#{t}</div>
        );
      })}
    </div>
  );
};
