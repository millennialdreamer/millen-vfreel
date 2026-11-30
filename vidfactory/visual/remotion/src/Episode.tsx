import React from "react";
import { AbsoluteFill, Audio, Freeze, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { fontStack, serifStack } from "./lib/fonts";
import { getTheme, themeKind } from "./lib/theme";
import { Backdrop, paletteFor } from "./lib/kit";
import type { EpisodeProps } from "./types";
import { AutoScene, Background, Caption, Scene, TopBar } from "./components";
import { NocturneBackground } from "./components/Nocturne";
import { registry } from "./episodes/registry";
import { BASES, isBaseId } from "./shots/bases";
import { BaseCtx } from "./shots/parts";

/**
 * 一集 = 背景 + 每句一个 <Sequence>（起止帧来自 audio/segments.json）+ 字幕（+ 非夜曲主题的顶栏）。
 * 句子的画面组件来自 src/episodes/<slug>/index.tsx；没登记的走 AutoScene。
 * 硬切：句与句之间不做交叉淡化（切点由 audio.py 吸附在拍上）。
 */
export const Episode: React.FC<EpisodeProps> = (props) => {
  const theme = getTheme(props.theme);
  const scenes = registry[props.slug] ?? {};
  const { fps } = useVideoConfig();
  const kind = themeKind(theme);
  const nocturne = kind !== "classic";          // 夜曲/档案 + 2026-11-19 三套新风格：无浮动、无顶栏、无框字幕
  const styled = kind === "editorial" || kind === "datanews" || kind === "chalk";
  const World = scenes.__world as unknown as React.FC<{ lines: EpisodeProps["lines"]; theme: typeof theme }> | undefined;
  const base = isBaseId(props.base) ? BASES[props.base] : null;   // 有底座：热点镜头按底座画（src/shots/）
  const first = props.lines[0];
  const FirstComp = (first && scenes[first.id]) || AutoScene;
  return (
    <BaseCtx.Provider value={base}>
    <AbsoluteFill style={{ background: base ? base.bg : theme.bg, color: theme.fg, fontFamily: theme.sans ? fontStack : nocturne ? serifStack : fontStack }}>
      {/* 有底座的片：整片底色就是底座的纸色，片头静音那几帧不会闪一下别的颜色 */}
      {base ? null : styled ? <StyleBackground theme={theme.name} /> : nocturne ? <NocturneBackground theme={theme} /> : <Background theme={theme} />}
      {props.audioSrc ? <Audio src={staticFile(props.audioSrc)} /> : null}
      {/* 「一个世界」模式：这一集导出了 __world，就整片只画这一个世界，句子只叠登记过的卡片（标题卡/结尾卡），不再每句换图 */}
      {World ? <World lines={props.lines} theme={theme} /> : null}
      {/* 片头静音那几帧（配音前留的 0.3 秒）：把第一句的画面定在它自己的第一帧上先摆出来，接下去正好连上、不跳。
          不然成片头几帧只有底色——看片的人每轮都报「首帧空白」，而这不是改剧本能修的（11-30 真跑查出，旧片也都这样）。 */}
      {!World && first && first.from > 0 ? (
        <Sequence name="片头" from={0} durationInFrames={first.from}>
          <Freeze frame={0}>
            <Scene float={!nocturne && !base}>
              <FirstComp line={first} theme={theme} index={0} total={props.lines.length} />
            </Scene>
          </Freeze>
        </Sequence>
      ) : null}
      {props.lines.filter((line) => !World || scenes[line.id]).map((line, i) => {
        const Comp = scenes[line.id] ?? AutoScene;
        return (
          <Sequence key={line.id} name={`${line.id} ${line.text}`} from={line.from} durationInFrames={line.durationInFrames} premountFor={fps}>
            <Scene float={!nocturne && !base}>
              <Comp line={line} theme={theme} index={i} total={props.lines.length} />
            </Scene>
          </Sequence>
        );
      })}
      {props.lines.filter((l) => !l.silent && l.capMode !== "hidden").map((line) => (
        <Sequence key={`cap-${line.id}`} name={`字幕 ${line.id}`} from={line.from} durationInFrames={line.durationInFrames} layout="none">
          <Caption text={line.text} speechFrames={line.speechFrames} theme={theme} en={line.en} emph={line.emph} charAt={line.charAt} mode={line.capMode ?? "full"} />
        </Sequence>
      ))}
      {nocturne || base ? null : <TopBar title={props.title} lines={props.lines} theme={theme} />}   {/* 有底座的片不要顶栏：镜头自己有小标题，叠在一起会打架 */}
    </AbsoluteFill>
    </BaseCtx.Provider>
  );
};

/** 新风格的整片底：纸面/黑板（kit Backdrop，无子内容）。各集自己的 Backdrop 叠在上面也不冲突（同一底色）。 */
const StyleBackground: React.FC<{ theme: string }> = ({ theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return <AbsoluteFill><Backdrop frame={frame} fps={fps} pal={paletteFor(theme)} /></AbsoluteFill>;
};
