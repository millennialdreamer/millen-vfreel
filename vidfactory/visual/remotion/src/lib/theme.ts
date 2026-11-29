export type Theme = {
  name: string;
  bg: string;        // 背景底色
  bg2: string;       // 背景渐变第二色
  surface: string;   // 卡片底
  fg: string;        // 主文字
  muted: string;     // 次要文字
  accent: string;    // 强调色（数字、高亮）
  accent2: string;   // 第二强调色（对比项）
  grid: string;      // 背景网格线
  radius: number;
  serif?: boolean;   // 夜曲风：全片宋体
  gold?: string;     // 夜曲风：金线/金字
  gold2?: string;    // 夜曲风：暗金
  red?: string;      // 夜曲风：危险/反例
  // 2026-11-19 风格升级（docs/styles/）：以下全可选，缺省 = 旧行为
  kind?: "classic" | "nocturne" | "editorial" | "datanews" | "chalk"; // 背景/字幕/版式走哪一套；缺省 serif→nocturne，否则 classic
  light?: boolean;   // 亮底：字幕用深色、不加黑色投影、背景无暗角光团
  sans?: boolean;    // 全片黑体（Noto Sans SC）
  capAlign?: "center" | "left"; // 字幕对齐
  capX?: number;     // 左对齐时字幕左边距（px）
  capBottom?: number; // 字幕底边距（px），缺省 400
  capSize?: number;  // 中文字幕字号，缺省 64（11-19：对标爆款 ≥60px、单行）
  capEn?: string;    // 英文副字幕颜色（缺省：暗底=fg 80% 不透明，亮底=fg 78%）
  cool?: string;     // 发散色另一极（数据新闻风：青）
};

export const THEMES: Record<string, Theme> = {
  ink: {
    name: "ink",
    bg: "#0b1020", bg2: "#141b34", surface: "rgba(255,255,255,0.06)",
    fg: "#f5f7ff", muted: "rgba(245,247,255,0.6)",
    accent: "#ffb648", accent2: "#5ad1ff", grid: "rgba(255,255,255,0.05)", radius: 28,
  },
  paper: {
    name: "paper",
    bg: "#f6f1e7", bg2: "#efe6d4", surface: "rgba(0,0,0,0.05)",
    fg: "#1d1a16", muted: "rgba(29,26,22,0.6)",
    accent: "#d9480f", accent2: "#1c7ed6", grid: "rgba(0,0,0,0.05)", radius: 24,
  },
  neon: {
    name: "neon",
    bg: "#050507", bg2: "#140a1f", surface: "rgba(255,255,255,0.07)",
    fg: "#ffffff", muted: "rgba(255,255,255,0.55)",
    accent: "#39ff88", accent2: "#ff4d8d", grid: "rgba(255,255,255,0.06)", radius: 20,
  },

  // 对标 Vibe知识大赏「夜曲」：近黑底 + 暖白宋体 + 金线；见 docs/vibe-style.md
  nocturne: {
    name: "nocturne",
    bg: "#0b0b11", bg2: "#17161f", surface: "rgba(245,241,232,0.06)",
    fg: "#F5F1E8", muted: "rgba(245,241,232,0.55)",
    accent: "#D7B979", accent2: "#8FA3B8", grid: "rgba(245,241,232,0.04)", radius: 8,
    serif: true, gold: "#D7B979", gold2: "#B8944A", red: "#C8553D",
  },
  // 2026-11-19 调研升级「档案」：暖棕黑 + 象牙白 + 香槟金 + 印章红（对标 Iwanau《运气的形状》、三四猫《不可能中的奖》）；禁蓝紫/霓虹/渐变
  archive: {
    name: "archive",
    bg: "#120e0a", bg2: "#1d1610", surface: "rgba(237,227,207,0.06)",
    fg: "#EDE3CF", muted: "rgba(237,227,207,0.55)",
    accent: "#D9B26A", accent2: "#9C8F7A", grid: "rgba(237,227,207,0.05)", radius: 6,
    serif: true, gold: "#D9B26A", gold2: "#A8823F", red: "#C2432F",
  },
  // ① 纸面编辑风 EDITORIAL（docs/styles/editorial.md）：暖白纸 + 墨黑 + 单一信号红，瑞士网格、超大字、左对齐（lemo Swiss Motion 参数）
  editorial: {
    name: "editorial", kind: "editorial", light: true, sans: true,
    bg: "#EAE9E5", bg2: "#F1F0EC", surface: "rgba(17,17,17,0.05)",
    fg: "#111111", muted: "rgba(17,17,17,0.58)",
    accent: "#E30613", accent2: "#6B6862", grid: "rgba(17,17,17,0.07)", radius: 0,
    gold: "#E30613", gold2: "#9E0410", red: "#E30613",
    capAlign: "left", capX: 96, capBottom: 380, capSize: 64, capEn: "rgba(17,17,17,0.74)",
  },
  // ② 数据新闻风 DATANEWS（docs/styles/datanews.md）：奶油纸 + 深墨 + 红/青发散色，图表即画面（lemo Data Storytelling）
  datanews: {
    name: "datanews", kind: "datanews", light: true, sans: true,
    bg: "#F3EBDD", bg2: "#EADFCB", surface: "rgba(31,26,23,0.05)",
    fg: "#1F1A17", muted: "rgba(31,26,23,0.58)",
    accent: "#B2182B", accent2: "#16707A", grid: "rgba(31,26,23,0.10)", radius: 4,
    gold: "#B2182B", gold2: "#7F1120", red: "#B2182B", cool: "#16707A",
    capAlign: "left", capX: 96, capBottom: 360, capSize: 62, capEn: "rgba(31,26,23,0.74)",
  },
  // ③ 黑板手绘风 CHALK（docs/styles/chalk.md）：深绿黑板 + 粉笔白 + 粉笔黄/珊瑚，线条手画感（lemo Whiteboard 书写节奏）
  chalk: {
    name: "chalk", kind: "chalk", sans: true,
    bg: "#2A4234", bg2: "#335040", surface: "rgba(242,239,228,0.07)",
    fg: "#F2EFE4", muted: "rgba(242,239,228,0.62)",
    accent: "#F4D35E", accent2: "#F08A7E", grid: "rgba(242,239,228,0.05)", radius: 10,
    gold: "#F4D35E", gold2: "#C9A93A", red: "#F08A7E", cool: "#9FD3C7",
    capAlign: "center", capBottom: 390, capSize: 64, capEn: "rgba(242,239,228,0.82)",
  },
};

/** 背景/字幕/版式套路：缺省 serif→nocturne（含 archive），否则 classic */
export const themeKind = (t: Theme) => t.kind ?? (t.serif ? "nocturne" : "classic");
/** #rrggbb → rgba(r,g,b,a)；不是 6 位 hex 原样返回 */
export const withAlpha = (hex: string, a: number) => {
  const m = /^#([0-9a-f]{6})$/i.exec(hex); if (!m) return hex;
  const n = parseInt(m[1], 16); return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
};

export const getTheme = (name: string): Theme => THEMES[name] ?? THEMES.ink;
