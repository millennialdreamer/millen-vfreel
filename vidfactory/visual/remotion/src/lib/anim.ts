import { Easing, interpolate, spring } from "remotion";

export const clampBoth = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
export const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
export const easeInOut = Easing.bezier(0.65, 0, 0.35, 1);
/** 离场加速（2026-11-08 motionmaxxing 实测：落地减速、离场加速） */
export const easeIn = Easing.bezier(0.7, 0, 0.84, 0);
/** 入场：从偏大的尺寸减速落位（绝不从零长出），p=0→1。返回 SVG transform 片段 */
export const arriveTransform = (p: number, x: number, y: number, k = 0.35, dy = 26) => {
  const q = 1 - Math.max(0, Math.min(1, p));
  return `translate(${x} ${y + dy * q}) scale(${1 + k * q}) translate(${-x} ${-y})`;
};

/** 入场最低不透明度：每句第一帧就有内容（淡影），切句时不会闪出空画面 */
export const ENTER_FLOOR = 0.3;

/** delay 帧后，用 dur 秒从 ENTER_FLOOR 淡到 1 */
export const fadeIn = (frame: number, fps: number, delay = 0, dur = 0.4) =>
  interpolate(frame, [delay, delay + dur * fps], [ENTER_FLOOR, 1], { ...clampBoth, easing: easeOut });

/** 把 0→1 的弹簧值映射成不透明度（带 ENTER_FLOOR 下限） */
export const enterOpacity = (s: number) => ENTER_FLOOR + (1 - ENTER_FLOOR) * Math.max(0, Math.min(1, s));

/** 无回弹的弹簧，delay 帧后开始 */
export const springIn = (frame: number, fps: number, delay = 0, damping = 200) =>
  spring({ frame: frame - delay, fps, config: { damping, stiffness: 120, mass: 0.8 } });

/** 有一点回弹的弹簧，适合图标/徽章 */
export const pop = (frame: number, fps: number, delay = 0) =>
  spring({ frame: frame - delay, fps, config: { damping: 14, stiffness: 160, mass: 0.6 } });

/** 0→1 的进度，delay 帧后用 dur 帧走完，缓出 */
export const progress = (frame: number, delay: number, dur: number) =>
  interpolate(frame, [delay, delay + dur], [0, 1], { ...clampBoth, easing: easeOut });

export const formatNumber = (n: number, decimals = 0, sep = ",") => {
  const fixed = Math.abs(n).toFixed(decimals);
  const [int, frac] = fixed.split(".");
  const grouped = int.replace(/\B(?=(\d{3})+(?!\d))/g, sep);
  return (n < 0 ? "-" : "") + grouped + (frac ? "." + frac : "");
};

/** 字幕分屏（11-19 对标爆款：永远单行、一屏 ≤ max 字、跟着口播一段段换）：
 *  先在句内标点处切成短语（标点留在前一段），超长的再对半切；返回每段的 [起始下标, 结束下标)（按原文字符下标）。 */
/** 这句是不是拉丁字母为主（英文片的字幕）：字母占一半以上 */
export const isLatinText = (text: string): boolean => {
  const body = Array.from(text).filter((c) => !/\s/.test(c));
  return body.length > 0 && body.filter((c) => /[A-Za-z]/.test(c)).length / body.length > 0.5;
};

/**
 * 英文字幕分屏：按词切，不把词拦腰切开；一屏最多 max 个字符（含空格），几屏尽量一样长。
 * 逗号、句号后面先切一刀（小数点、缩写里的点后面没有空格，不会被当成句读）。返回的区间和中文一样是「第几个字符到第几个字符」。
 */
const latinChunks = (text: string, max: number): [number, number][] => {
  const t = Array.from(text);
  const clauses: [number, number][] = [];
  let s = 0;
  for (let i = 0; i < t.length; i++) {
    const end = i === t.length - 1;
    if (end || (",.;:!?—".includes(t[i]) && /\s/.test(t[i + 1] ?? ""))) { clauses.push([s, i + 1]); s = i + 1; }
  }
  const res: [number, number][] = [];
  for (const [a, b] of clauses) {
    const words: [number, number][] = [];
    let w = -1;
    for (let i = a; i <= b; i++) {
      const sp = i === b || /\s/.test(t[i]);
      if (!sp && w < 0) w = i;
      if (sp && w >= 0) { words.push([w, i]); w = -1; }
    }
    if (!words.length) continue;
    // 分成几屏先定下来（刚好放得下的最少屏数），再挑让各屏长度最接近的切法——贪心切会在最后剩一个「of words」这样的零头
    const len = (i: number, j: number) => words[j][1] - words[i][0];        // 第 i 个词到第 j 个词连起来多长
    const W = words.length;
    let n = Math.max(1, Math.ceil(len(0, W - 1) / max));
    let cuts: number[] | null = null;
    for (; n <= W && !cuts; n++) {
      // best[k][j]：前 j+1 个词分成 k+1 屏的最小「长度平方和」
      const best: number[][] = Array.from({ length: n }, () => new Array(W).fill(Infinity));
      const from: number[][] = Array.from({ length: n }, () => new Array(W).fill(-1));
      for (let j = 0; j < W; j++) if (len(0, j) <= max) best[0][j] = len(0, j) ** 2;
      for (let k = 1; k < n; k++) for (let j = k; j < W; j++) for (let i = k; i <= j; i++) {
        if (len(i, j) > max || best[k - 1][i - 1] === Infinity) continue;
        const v = best[k - 1][i - 1] + len(i, j) ** 2;
        if (v < best[k][j]) { best[k][j] = v; from[k][j] = i; }
      }
      if (best[n - 1][W - 1] === Infinity) continue;                        // 这个屏数放不下（有超长的词），多分一屏再试
      cuts = [];
      for (let k = n - 1, j = W - 1; k > 0; k--) { const i = from[k][j]; cuts.unshift(i); j = i - 1; }
    }
    let startWord = 0;
    for (const c of cuts ?? []) { res.push([words[startWord][0], words[c - 1][1]]); startWord = c; }
    res.push([words[startWord][0], words[W - 1][1]]);
  }
  // 太短的零头（不到 8 个字符）并到前一屏，只要并完不超长
  const merged: [number, number][] = [];
  for (const r of res) {
    const last = merged[merged.length - 1];
    if (last && r[1] - r[0] < 8 && r[1] - last[0] <= max) last[1] = r[1]; else merged.push([...r] as [number, number]);
  }
  return merged.length ? merged : [[0, t.length]];
};

export const captionChunks = (text: string, max = 12): [number, number][] => {
  if (isLatinText(text)) return latinChunks(text, Math.round(max * 2.7));
  const t = Array.from(text), out: [number, number][] = [];
  const isDigit = (c?: string) => !!c && /[0-9]/.test(c);
  let s = 0;
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    const cut = "，。；：！？、,;:!?".includes(c) && !(c === "," && isDigit(t[i - 1]) && isDigit(t[i + 1]));
    if (cut || i === t.length - 1) { if (i + 1 > s) out.push([s, i + 1]); s = i + 1; }
  }
  // 词边界（浏览器自带的中文分词）：对半切的那一刀挪到最近的词边界上，不把一个词拦腰切开
  // （11-30 真跑：「到时只有半个地｜球看得见月亮」，「地球」被拆成两屏）。环境里没有分词就照旧对半切。
  const wordCuts: Set<number> | null = (() => {
    try {
      const Seg = (Intl as unknown as { Segmenter?: new (l: string, o: { granularity: string }) => { segment(x: string): Iterable<{ segment: string }> } }).Segmenter;
      if (!Seg) return null;
      const cuts = new Set<number>(); let pos = 0;
      const locale = /[\u3040-\u30ff]/.test(text) ? "ja" : "zh";     // 有假名就按日文分词
      for (const w of new Seg(locale, { granularity: "word" }).segment(text)) { pos += Array.from(w.segment).length; cuts.add(pos); }
      return cuts;
    } catch { return null; }
  })();
  // 日文：分词会把「回っている」切成 回｜って｜いる，照它断屏会把一个词拦腰切开（11-30 真跑：「ちょうどよく回｜っている証拠だ」）。
  // 改成只在「假名后面接汉字、片假名、字母、数字」的地方断——那里基本是下一个词组的开头。
  const isJa = /[\u3040-\u30ff]/.test(text);
  const isHira = (c?: string) => !!c && c >= "\u3040" && c <= "\u309f";
  // 12-01 真跑：「だいち4号」被断成「…「だいち」｜「4号」も使う」——引号里的名字不断开
  const inQuote = (i: number) => { let d = 0; for (let k = 0; k < i; k++) { if ("「『".includes(t[k])) d++; else if ("」』".includes(t[k])) d = Math.max(0, d - 1); } return d > 0; };
  const jaCut = (i: number) => isHira(t[i - 1]) && !!t[i] && !isHira(t[i]) && !"，。；：、,;:！？!?ー・」』）)".includes(t[i]) && !"っゃゅょ".includes(t[i - 1]) && !inQuote(i);
  const res: [number, number][] = [];
  const split = (a: number, b: number) => {
    const body = t.slice(a, b).filter((c) => !"，。；：、,;:".includes(c)).length;
    if (body <= max) { res.push([a, b]); return; }
    let e = b; while (e > a && "，。；：、,;:！？!?".includes(t[e - 1])) e--;   // 按去掉句尾标点后的字数对半切
    let m = a + Math.ceil((e - a) / 2);
    if (isJa && !jaCut(m)) {
      let found = false;
      for (const k of [1, -1, 2, -2, 3, -3, 4, -4, 5, -5]) if (m + k > a + 1 && m + k < e - 1 && jaCut(m + k)) { m += k; found = true; break; }
      if (!found && inQuote(m)) {   // 落在引号里又找不到好断点：断在引号外面（「之前或」之后，挑近的）
        let best = -1;
        for (let k = a + 1; k < e; k++) if (("「『".includes(t[k]) || "」』".includes(t[k - 1])) && !inQuote(k) && (best < 0 || Math.abs(k - m) < Math.abs(best - m))) best = k;
        if (best > 0) m = best;
      }
    }
    else if (wordCuts && !wordCuts.has(m)) for (const k of [1, -1, 2, -2]) if (m + k > a + 1 && m + k < e - 1 && wordCuts.has(m + k)) { m += k; break; }
    const isAz = (c?: string) => !!c && /[A-Za-z]/.test(c);
    while (m < b && (isDigit(t[m - 1]) && (isDigit(t[m]) || t[m] === "." || t[m] === "%") || t[m - 1] === "." || t[m] === "%" || (isAz(t[m - 1]) && isAz(t[m])))) m++;   // 数字/小数/百分号不拆开；英文单词也不拦腰切（11-28：Meta 被切成 Me｜ta）
    split(a, m); split(m, b);
  };
  for (const [a, b] of out) split(a, b);
  // 太短的段（≤2 字，比如"错了。"之外的零头）并到前一段，只要合起来不超长
  const merged: [number, number][] = [];
  for (const r of res) {
    const len = (x: [number, number]) => t.slice(x[0], x[1]).filter((c) => !"，。；：、,;:".includes(c)).length;
    const last = merged[merged.length - 1];
    if (last && (len(r) <= 2 || len([last[0], r[1]]) <= 8) && len([last[0], r[1]]) <= max) last[1] = r[1]; else merged.push([...r] as [number, number]);   // 合起来 ≤8 字的短句不拆屏
  }
  return merged;
};

/** 中文字幕断行：优先在标点处断成两行，否则按字数硬断 */
export const splitCaption = (text: string, maxChars = 16): string[] => {
  const t = text.trim();
  if (t.length <= maxChars) return [t];
  const puncts = "，。；：！？、,.;:!? ";
  let best = -1;
  const isDigit = (c: string) => /[0-9]/.test(c);
  for (let i = 1; i < t.length - 1; i++) {
    if (!puncts.includes(t[i])) continue;
    if (".,".includes(t[i]) && isDigit(t[i - 1]) && isDigit(t[i + 1])) continue; // 小数点/千分位不断
    if (Math.abs(i + 1 - t.length / 2) < Math.abs(best - t.length / 2)) best = i + 1;
  }
  if (best <= 0 || best >= t.length) best = Math.ceil(t.length / 2);
  return [t.slice(0, best).trim(), t.slice(best).trim()].filter(Boolean);
};
