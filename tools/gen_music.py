"""ACE-Step 1.5 本机生成配乐（MIT，可商用）。用 ACE-Step 自己的 Python 环境跑：
<ACE-Step 安装目录>/.venv/bin/python tools/gen_music.py <slug> [--n 2] [--seed 7]
安装目录用 VF_ACE_HOME 指定（环境变量或 ~/.config/vidfactory/local.env，见 vidfactory/local.py）。
读 script.json 的 music.gen（caption/lyrics/key）+ bpm，输出 episodes/<slug>/audio/gen/*.wav，选哪条由 mux 对齐时打分。"""
import argparse, json, os, sys
from pathlib import Path

VF = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(VF))
from vidfactory import local   # 只用标准库，ACE-Step 的环境里也能导入
from vidfactory.ui import t    # 同上，只用标准库
ACE = local.ace_home()
if not ACE.exists():
    sys.exit(t(f"找不到 ACE-Step 的安装目录 {ACE}（用 VF_ACE_HOME 指定）", f"Cannot find the ACE-Step install folder {ACE}. Set it with VF_ACE_HOME"))
sys.path.insert(0, str(ACE))
os.chdir(ACE)

ap = argparse.ArgumentParser()
ap.add_argument("slug"); ap.add_argument("--n", type=int, default=2); ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--no-lm", action="store_true")
a = ap.parse_args()

ep = VF / "episodes" / a.slug
script = json.loads((ep / "script.json").read_text())
seg = json.loads((ep / "audio" / "segments.json").read_text())
m = script["music"]; g = m.get("gen", {})
dur = float(seg["duration"]) + float(g.get("tail", 10))   # 多生成一截，留给对齐时前后挪
out = ep / "audio" / "gen"; out.mkdir(parents=True, exist_ok=True)

from acestep.handler import AceStepHandler
from acestep.llm_inference import LLMHandler
from acestep.inference import GenerationParams, GenerationConfig, generate_music

dit = AceStepHandler(); llm = LLMHandler()
dit.initialize_service(project_root=str(ACE), config_path="acestep-v15-turbo", device="mps")
use_lm = not a.no_lm
if use_lm:
    try:
        llm.initialize(checkpoint_dir=str(ACE / "checkpoints"), lm_model_path="acestep-5Hz-lm-1.7B", backend="mlx", device="mps")
    except Exception as e:
        print(t("LM 初始化失败，改纯 DiT：", "LM failed to start, using DiT only:"), e); use_lm = False

params = GenerationParams(
    caption=g.get("caption", "catchy mandopop instrumental, punchy drums, piano and synth hook, emotional build and big chorus drop"),
    lyrics=g.get("lyrics", "[Intro]\n\n[Build]\n\n[Chorus]\n\n[Verse]\n\n[Pre-Chorus]\n\n[Chorus]\n\n[Outro]"),
    instrumental=True, bpm=int(round(float(m.get("bpm", 110)))), keyscale=g.get("key", ""), timesignature="4",
    duration=dur, seed=a.seed, thinking=use_lm,
)
cfg = GenerationConfig(batch_size=a.n, audio_format="wav", use_random_seed=False, seeds=[a.seed + i for i in range(a.n)])
r = generate_music(dit, llm if use_lm else None, params, cfg, save_dir=str(out))
if not r.success:
    print(t("生成失败：", "Generation failed:"), r.error); sys.exit(1)
for x in r.audios:
    print("GEN", x["path"], x["params"].get("seed"))
