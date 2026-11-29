import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { clampBoth, easeOut } from "../lib/anim";

/**
 * 每句画面的统一外壳：硬切，进场从 40% 不透明淡到全显并上浮；exitFrames 默认 0（不做出场淡出）。内容区避开顶栏和字幕区。
 * 在 <Sequence> 内使用，useVideoConfig().durationInFrames 就是这句的时长。
 */
export const Scene: React.FC<{ children: React.ReactNode; padTop?: number; padBottom?: number; exitFrames?: number; float?: boolean }> = ({
  children, padTop = 300, padBottom = 540, exitFrames = 0, float = true,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  // 外壳不叠加淡入（组件自己从 ENTER_FLOOR 起步；两层相乘会让第 0 帧只剩 12% → 肉眼空画面），只做上浮
  const enter = interpolate(frame, [0, 0.35 * fps], [0, 1], { ...clampBoth, easing: easeOut });
  // 只在和下一句重叠的最后 exitFrames 帧里淡出：下一句同时淡入，任何一帧都不会是空画面
  const exit = exitFrames > 0 ? interpolate(frame, [durationInFrames - exitFrames, durationInFrames], [1, 0], clampBoth) : 1;
  return (
    <AbsoluteFill
      style={{
        opacity: exit,
        // 夜曲版关掉（2026-11-06 验收：首帧整张图比后面低 20px，S09/S11/S13/S14 被判"跳变"）
        translate: float ? `0px ${(1 - enter) * 40}px` : undefined,
        paddingTop: padTop, paddingBottom: padBottom, paddingLeft: 72, paddingRight: 72,
        display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: 48,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};
