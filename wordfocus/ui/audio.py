"""特效音效播放：开始 / 攻击 / 结束三个动画各自对应的 WAV。

Windows 上直接用标准库 winsound 播放 assets 中的 wav，无需额外依赖；
非 Windows 或音效文件缺失时静默跳过，不影响特效本身。
项目中已有的「开启提示音」设置（user.sound）同样作用于这些特效音。
"""

from __future__ import annotations

import sys
from typing import Any, Optional

from ..config import ASSET_DIR

if sys.platform == "win32":
    import winsound
else:  # pragma: no cover - 本项目主要面向 Windows
    winsound = None  # type: ignore[assignment]

# 特效类型 -> 音频文件
_SOUND_FILES = {
    "intro": "start.wav",
    "battle": "attack.wav",
    "outro": "end.wav",
}


def play(kind: str, app: Optional[Any] = None) -> None:
    """异步播放对应特效音；文件不存在或用户关闭提示音时不做任何事。"""
    if winsound is None:
        return
    user = getattr(app, "user", None) if app is not None else None
    if user is not None and not getattr(user, "sound", True):
        return
    name = _SOUND_FILES.get(kind)
    if not name:
        return
    path = ASSET_DIR / name
    if not path.is_file():
        return
    try:
        winsound.PlaySound(
            str(path),
            winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
        )
    except (RuntimeError, OSError):
        pass


def stop() -> None:
    """立刻停止正在播放的特效音（取消特效 / 关闭页面时调用）。"""
    if winsound is None:
        return
    try:
        winsound.PlaySound(None, winsound.SND_PURGE)
    except (RuntimeError, OSError):
        pass
