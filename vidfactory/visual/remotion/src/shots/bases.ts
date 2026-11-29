// 五个底座的配置。
// 镜头（shots.tsx）只认内容，长什么样全从这里取：颜色、字体、原件怎么放、强调怎么做、元素怎么出场。
// 一条片只用一个底座：script.json 顶层 "base": "A"…"E"；不写 = 旧的剪贴本（explain/collage.tsx 原样）。
// 加一个底座 = 在 BASES 里加一张配置，镜头不用改。
import { fontStack, serifStack } from "../lib/fonts";

export type BaseId = "A" | "B" | "C" | "D" | "E";
export type Base = {
  id: BaseId;
  name: string;
  /** 最适合的选题（选底座时用；同样写在技能说明里） */
  forTopics: string;
  bg: string; card: string; ink: string; mute: string; faint: string; rule: string;
  accent: string; onAccent: string;
  head: string; headWeight: number; num: string; numWeight: number; numSpacing: number; mono: string; body: string;
  /** 原件怎么放：frame 黑白装框带颗粒 / plain 黑白直角 / halftone 网点歪贴 / line 细框彩色 / figure 图题式 */
  photo: "frame" | "plain" | "halftone" | "line" | "figure";
  /** 元素怎么出场：cut 硬切白闪 / wipe 擦出 / slam 砸下 / rise 上浮 */
  enter: "cut" | "wipe" | "slam" | "rise";
  /** 歪斜程度（0 = 全部横平竖直） */
  tilt: number;
  /** 整屏颗粒 */
  grain: number; grainBlend: "overlay" | "multiply";
  /** 重点词怎么标：color 换强调色 / underline 强调色下划线 */
  hl: "color" | "underline";
};

const MONO = `ui-monospace, Menlo, "Noto Sans SC", monospace`;
const HEL = `"Helvetica Neue", Helvetica, Arial, "Noto Sans SC", sans-serif`;

export const BASES: Record<BaseId, Base> = {
  A: {
    id: "A", name: "调查档案", forTopics: "查证、争议、「到底是不是真的」、技术细节对不上",
    bg: "#0B0C0E", card: "#141619", ink: "#ECEAE4", mute: "#8B9097", faint: "#4A4F57", rule: "#2E3238", accent: "#FF4A2E", onAccent: "#FFFFFF",
    head: fontStack, headWeight: 800, num: fontStack, numWeight: 800, numSpacing: -0.03, mono: MONO, body: fontStack,
    photo: "frame", enter: "cut", tilt: 0, grain: 0, grainBlend: "overlay", hl: "color",
  },
  B: {
    id: "B", name: "瑞士网格", forTopics: "科技发布、产品参数、一个观点或一个数字说透",
    bg: "#F1F0EC", card: "#FFFFFF", ink: "#0B0B0B", mute: "#8A8984", faint: "#D5D3CC", rule: "#0B0B0B", accent: "#002FA7", onAccent: "#F1F0EC",
    head: fontStack, headWeight: 900, num: HEL, numWeight: 700, numSpacing: -0.035, mono: HEL, body: HEL,
    photo: "plain", enter: "wipe", tilt: 0, grain: 0, grainBlend: "overlay", hl: "color",
  },
  C: {
    id: "C", name: "构成蒙太奇", forTopics: "历史、冲突、社会情绪、群体事件、大叙事",
    bg: "#EDE4D0", card: "#EDE4D0", ink: "#141210", mute: "#5A5148", faint: "#CDBFA6", rule: "#141210", accent: "#D52B1E", onAccent: "#EDE4D0",
    head: fontStack, headWeight: 900, num: `"DIN Condensed", "Avenir Next Condensed", Impact, "Noto Sans SC", sans-serif`, numWeight: 700, numSpacing: -0.01, mono: MONO, body: fontStack,
    photo: "halftone", enter: "slam", tilt: 1, grain: 0.28, grainBlend: "multiply", hl: "color",
  },
  D: {
    id: "D", name: "白纸线稿", forTopics: "原理、机制、「它怎么运作」、日常现象",
    bg: "#F3F0EA", card: "#F3F0EA", ink: "#24242C", mute: "#9C978C", faint: "#DDD7CA", rule: "#DDD7CA", accent: "#EB4A2A", onAccent: "#F3F0EA",
    head: fontStack, headWeight: 700, num: `"Avenir Next", Futura, "Noto Sans SC", sans-serif`, numWeight: 700, numSpacing: -0.03, mono: fontStack, body: fontStack,
    photo: "line", enter: "rise", tilt: 0, grain: 0, grainBlend: "overlay", hl: "color",
  },
  E: {
    id: "E", name: "财经报纸", forTopics: "经济、市场、公司、数据对比",
    bg: "#FFF1E5", card: "#FFF1E5", ink: "#1F1B18", mute: "#6B635C", faint: "#E8D6C6", rule: "#CDBFB2", accent: "#990F3D", onAccent: "#FFF1E5",
    head: serifStack, headWeight: 900, num: `Didot, "Bodoni 72", "Noto Serif SC", serif`, numWeight: 700, numSpacing: -0.01, mono: fontStack, body: serifStack,
    photo: "figure", enter: "rise", tilt: 0, grain: 0.1, grainBlend: "multiply", hl: "underline",
  },
};

export const isBaseId = (v: unknown): v is BaseId => typeof v === "string" && v in BASES;
