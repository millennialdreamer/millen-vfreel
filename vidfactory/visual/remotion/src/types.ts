import type React from "react";
import type { Theme } from "./lib/theme";

/** 一句旁白在时间轴上的全部信息，由 vidfactory/timeline.py 生成，帧数以音频为准 */
export type LineProps = {
  id: string;
  index: number;
  text: string;            // 旁白原文 = 字幕
  onScreen: string;        // 屏幕大字
  visualPrompt: string;    // 画面描述（给写组件的人看，运行时不用）
  brollKeywords: string[];
  data: Record<string, unknown>;  // 图表数字等，组件按需取
  from: number;            // 全局起始帧
  durationInFrames: number;
  speechFrames: number;    // 真正在说话的帧数（不含停顿）
  startSec: number;
  endSec: number;
  speechEndSec: number;
  en?: string;             // 英文副字幕
  emph?: string;           // 字幕里唯一染金的词
  silent?: boolean;        // 无旁白卡
  capMode?: "full" | "quiet" | "hidden" | "pop" | "plain"; // 字幕显示方式：full=现状（缺省）｜quiet=只中文小号不染金（顶部已有大字时）｜hidden=不显示
  beat?: string;
  charAt?: number[] | null; // 字幕每个非空白字的开口时刻（秒，句内；tools/word_align.py 字级对齐）
  emphAt?: number;         // 染金词开口时刻（秒，相对本句起点），大字盖章锚在这一刻           // 情绪角色 hook/build/drop/breath/payoff
  sfx?: { at: number; name: string; frame: number }[];
};

export type EpisodeProps = {
  slug: string;
  title: string;
  theme: string;
  lang: string;
  fps: number;
  width: number;
  height: number;
  durationInFrames: number;
  audioSrc: string;
  lines: LineProps[];
  music?: { bpm: number; beatFrames: number; [k: string]: unknown };
  /** 底座A–E，见 src/shots/bases.ts；不写 = 旧剪贴本 */
  base?: string;
};

export type SceneProps = {
  line: LineProps;
  theme: Theme;
  index: number;
  total: number;
};

export type SceneComponent = React.FC<SceneProps>;
/** line id → 该句的画面组件；没登记的 id 走 AutoScene */
export type SceneRegistry = Record<string, SceneComponent>;
