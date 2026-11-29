import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import type { Theme } from "../lib/theme";

/** 渐变底 + 细网格 + 两团缓慢漂移的光斑，全程确定性，不读随机源 */
export const Background: React.FC<{ theme: Theme }> = ({ theme }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const t = frame / 900; // 30 秒一个呼吸周期
  const b1x = width * (0.25 + 0.1 * Math.sin(t * Math.PI * 2));
  const b1y = height * (0.3 + 0.08 * Math.cos(t * Math.PI * 2));
  const b2x = width * (0.8 - 0.1 * Math.cos(t * Math.PI * 2 + 1));
  const b2y = height * (0.75 + 0.06 * Math.sin(t * Math.PI * 2 + 1));
  return (
    <AbsoluteFill style={{ background: `linear-gradient(160deg, ${theme.bg} 0%, ${theme.bg2} 100%)` }}>
      <AbsoluteFill
        style={{
          backgroundImage: `linear-gradient(${theme.grid} 1px, transparent 1px), linear-gradient(90deg, ${theme.grid} 1px, transparent 1px)`,
          backgroundSize: "90px 90px",
        }}
      />
      <div style={{ position: "absolute", left: b1x - 420, top: b1y - 420, width: 840, height: 840, borderRadius: "50%",
        background: theme.accent, opacity: 0.12, filter: "blur(120px)" }} />
      <div style={{ position: "absolute", left: b2x - 360, top: b2y - 360, width: 720, height: 720, borderRadius: "50%",
        background: theme.accent2, opacity: 0.10, filter: "blur(120px)" }} />
    </AbsoluteFill>
  );
};
