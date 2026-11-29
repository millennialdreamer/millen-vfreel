// 公开版的画面入口：只注册出片要用的两个画面（整条片 Episode、单张封面 Cover）。
// 打公开版时（tools/release.py）这个文件会顶替 Root.tsx；Root.tsx 里多出来的那些只是作者自己看的演示页。
import React from "react";
import { Composition } from "remotion";
import type { CalculateMetadataFunction } from "remotion";
import { Episode } from "./Episode";
import type { EpisodeProps } from "./types";
import currentProps from "./current-props.json";
import { Cover } from "./explain/cover";

// 时长/尺寸/帧率全部来自 props（props 来自 audio/segments.json），这里不写死
const calculateMetadata: CalculateMetadataFunction<EpisodeProps> = async ({ props }) => ({
  durationInFrames: Math.max(1, props.durationInFrames),
  fps: props.fps,
  width: props.width,
  height: props.height,
});

export const RemotionRoot: React.FC = () => {
  const p = currentProps as EpisodeProps;
  return (
    <>
      <Composition id="Cover" component={Cover} durationInFrames={1} fps={30} width={1080} height={1920} defaultProps={{ lines: ["封面"] }} />
      <Composition
        id="Episode"
        component={Episode}
        defaultProps={p}
        durationInFrames={Math.max(1, p.durationInFrames)}
        fps={p.fps}
        width={p.width}
        height={p.height}
        calculateMetadata={calculateMetadata}
      />
    </>
  );
};
