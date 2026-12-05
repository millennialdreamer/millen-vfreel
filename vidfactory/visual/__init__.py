"""画面 provider 注册表。provider.render(ep, props, **opts) -> 无声 video.mp4 路径。"""
from __future__ import annotations
from .remotion import provider as remotion
from .. import ui

PROVIDERS = {"remotion": remotion}


def get(name: str):
    try:
        return PROVIDERS[name]
    except KeyError:
        raise ValueError(ui.t(f"未知画面 provider {name!r}，可选: {', '.join(PROVIDERS)}", f"Unknown picture provider {name!r}; choose from: {', '.join(PROVIDERS)}"))
