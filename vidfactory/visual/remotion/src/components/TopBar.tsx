import React from "react";
import { useCurrentFrame } from "remotion";
import type { Theme } from "../lib/theme";
import type { LineProps } from "../types";

/** 顶部：标题 + 每句一格的进度条（当前句高亮、已过句填满） */
export const TopBar: React.FC<{ title: string; lines: LineProps[]; theme: Theme }> = ({ title, lines, theme }) => {
  const frame = useCurrentFrame();
  return (
    <div style={{ position: "absolute", top: 150, left: 72, right: 72, display: "flex", flexDirection: "column", gap: 22 }}>
      <div style={{ display: "flex", gap: 8 }}>
        {lines.map((l) => {
          const p = Math.min(1, Math.max(0, (frame - l.from) / l.durationInFrames));
          return (
            <div key={l.id} style={{ flex: 1, height: 8, borderRadius: 4, background: theme.surface, overflow: "hidden" }}>
              <div style={{ width: `${p * 100}%`, height: "100%", background: theme.accent }} />
            </div>
          );
        })}
      </div>
      <div style={{ fontSize: 34, fontWeight: 600, color: theme.muted, letterSpacing: 4 }}>{title}</div>
    </div>
  );
};
