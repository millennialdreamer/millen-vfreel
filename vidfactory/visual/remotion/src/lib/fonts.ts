import { cancelRender, continueRender, delayRender, getInputProps, staticFile } from "remotion";

/**
 * 全部 OFL 1.1 字体，文件在 public/fonts/。
 * 不用 @remotion/fonts 的 loadFont：2026-11-06 验收发现整片并发渲染时个别标签页 24MB 宋体没加载上，悄悄退回黑体
 * （S10 金币标签全镜黑体、S11 首帧黑体半秒后变宋体）。这里每个字体都必须加载成功并通过 document.fonts.check，
 * 否则 cancelRender 让整次渲染报错，绝不静默回退。宋体用 GB2312 6763 字子集（2.4MB woff2，字表见 public/fonts/README）。
 */
export const FONT_FAMILY = "Noto Sans SC";
export const SERIF_FAMILY = "Noto Serif SC";
export const LORA_FAMILY = "Lora";

type Spec = { family: string; file: string; weight: string; style?: string; probe: string; probeWeight: number };
const SPECS: Spec[] = [
  { family: FONT_FAMILY, file: "fonts/NotoSansSC-Variable.ttf", weight: "100 900", probe: "本金利息", probeWeight: 600 },
  { family: SERIF_FAMILY, file: "fonts/NotoSerifSC-GB.woff2", weight: "200 900", probe: "本金利息的万年", probeWeight: 500 },
  { family: LORA_FAMILY, file: "fonts/Lora[wght].ttf", weight: "400 700", probe: "Ten years", probeWeight: 400 },
  { family: LORA_FAMILY, file: "fonts/Lora-Italic[wght].ttf", weight: "400 700", style: "italic", probe: "Ten years", probeWeight: 400 },
];

const loadOne = async (s: Spec, attempt = 0): Promise<void> => {
  try {
    const face = new FontFace(s.family, `url("${staticFile(s.file)}")`, { weight: s.weight, style: s.style ?? "normal" });
    await face.load();
    document.fonts.add(face);
    const q = `${s.style === "italic" ? "italic " : ""}${s.probeWeight} 40px "${s.family}"`;
    await document.fonts.load(q, s.probe);
    if (!document.fonts.check(q, s.probe)) throw new Error(`字体 ${s.family} 加载后 check 不通过`);
  } catch (e) {
    if (attempt < 2) return loadOne(s, attempt + 1);
    throw e;
  }
};

const handle = typeof document !== "undefined" ? delayRender("加载字体（宋体/黑体/Lora）", { timeoutInMilliseconds: 120000 }) : null;
export const fontReady =
  typeof document !== "undefined"
    ? Promise.all(SPECS.map((s) => loadOne(s)))
        .then(() => handle !== null && continueRender(handle))
        .catch((e) => cancelRender(e))
    : Promise.resolve();

/**
 * 这条片的语言（props 顶层的 lang，来自 script.json）：zh 中文（默认）/ en 英文 / ja 日文。
 * 日文片把系统自带的日文字体排在前面：随带的两套字体是简体中文的字形，同一个汉字日文写法不一样（直、海、今…），
 * 日本观众一眼看得出来。macOS 有 Hiragino，Windows 有 Yu Gothic / Yu Mincho，Linux 要自己装 Noto Sans CJK JP，
 * 都没有才退回随带的中文字形。英文片的拉丁字母用随带字体自己的就行，不用换。
 */
export const LANG: "zh" | "en" | "ja" = (() => {
  try {
    const head = String((getInputProps() as { lang?: unknown })?.lang ?? "").toLowerCase().split(/[-_]/)[0];
    return head === "en" || head === "ja" ? head : "zh";
  } catch { return "zh"; }
})();
/** 画面里程序自己加的几个固定小字（图片署名的前缀这类）按片子的语言出 */
export const byLang = (zh: string, en: string, ja: string): string => (LANG === "en" ? en : LANG === "ja" ? ja : zh);
export const CREDIT_PREFIX = byLang("图源：", "Image: ", "画像：");
const JA_SANS = LANG === "ja" ? `"Hiragino Sans", "Hiragino Kaku Gothic ProN", "Yu Gothic", "Noto Sans CJK JP", "Noto Sans JP", ` : "";
const JA_SERIF = LANG === "ja" ? `"Hiragino Mincho ProN", "Yu Mincho", "Noto Serif CJK JP", "Noto Serif JP", ` : "";

export const fontStack = `${JA_SANS}"${FONT_FAMILY}", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif`;
export const serifStack = `${JA_SERIF}"${SERIF_FAMILY}", "Songti SC", "STSong", "SimSun", serif`;
export const loraStack = `"${LORA_FAMILY}", "Georgia", "Times New Roman", serif`;
