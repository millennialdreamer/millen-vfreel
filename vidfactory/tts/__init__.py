"""配音 provider 注册表。每个 provider 提供 synthesize(text, out_wav, **opts)；可选 synthesize_batch(items, **opts) 一次合成多句。"""
from __future__ import annotations
from . import macos_say, breeze, qwen3, qwen3_clone, volc, azure
from ..ui import t

PROVIDERS = {
    "say": macos_say,      # 零依赖，开发占位
    "breeze": breeze,      # Breeze TTS 2（本机，模型是非商业许可）
    "qwen3": qwen3,        # Qwen3-TTS 1.7B CustomVoice（本机，Apache-2.0）
    "qwen3_clone": qwen3_clone,   # 千问复刻版（本机）：照一段参考音的嗓音和腔调读；声音放在本机配音模型目录的 voices/ 下
    "volc": volc,          # 火山引擎豆包语音（官方接口，抖音/剪映同款音色，按字符收费，要自己的钥匙）
    "azure": azure,        # 微软 Azure 语音（官方接口，云希/云健/云扬，要钥匙）
}


def get(name: str):
    try:
        return PROVIDERS[name]
    except KeyError:
        raise ValueError(t(f"未知 TTS provider {name!r}，可选: {', '.join(PROVIDERS)}",
                           f"Unknown TTS provider {name!r}. Use one of: {', '.join(PROVIDERS)}"))
