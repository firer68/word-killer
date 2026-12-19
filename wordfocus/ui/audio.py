"""音效与背景音乐播放。

- 短音效（开始 / 攻击 / 结束）：Windows 标准库 winsound 播放 assets 里的 WAV。
  攻击音效有两段，每次随机选一段，避免连续答对时听感重复。
- 背景音乐：用 winmm 的 MCI 接口直接循环播放 assets/bgm.mp3，和 winsound 相互独立，
  所以音效响起时背景音乐不会被打断；音量单独设为较低值，不盖过音效。

非 Windows 平台或文件缺失时静默跳过，不影响游戏本身。
项目已有的「开启提示音」设置（user.sound）同时控制音效与背景音乐。
"""

from __future__ import annotations

import random
import sys
from ctypes import windll
from typing import Any, Optional

from ..config import ASSET_DIR

if sys.platform == "win32":
    import winsound
else:  # pragma: no cover - 本项目主要面向 Windows
    winsound = None  # type: ignore[assignment]

# 特效类型 -> 音频文件（攻击为两段，随机播放）
_SOUND_FILES: dict[str, tuple[str, ...]] = {
    "intro": ("start.wav",),
    "battle": ("attack1.wav", "attack2.wav"),
    "outro": ("end.wav",),
}

_BGM_ALIAS = "focusword_bgm"
_BGM_VOLUME = 300  # 0~1000，压低背景音乐，突出特效音
_bgm_playing = False


def _sound_enabled(app: Optional[Any]) -> bool:
    user = getattr(app, "user", None) if app is not None else None
    return user is None or bool(getattr(user, "sound", True))


def play(kind: str, app: Optional[Any] = None) -> None:
    """异步播放对应特效音；文件不存在或用户关闭提示音时不做任何事。"""
    if winsound is None or not _sound_enabled(app):
        return
    names = _SOUND_FILES.get(kind)
    if not names:
        return
    path = ASSET_DIR / random.choice(names)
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


def _mci(command: str) -> int:
    """执行一条 MCI 命令，返回错误码（0 为成功）。"""
    if sys.platform != "win32":
        return 1
    try:
        return int(windll.winmm.mciSendStringW(command, None, 0, 0))
    except (AttributeError, OSError):
        return 1


def start_bgm(app: Optional[Any] = None) -> None:
    """循环播放背景音乐；重复调用不会叠加音轨。"""
    global _bgm_playing
    if not _sound_enabled(app):
        return
    path = ASSET_DIR / "bgm.mp3"
    if sys.platform != "win32" or not path.is_file():
        return
    _mci(f"close {_BGM_ALIAS}")  # 清理可能残留的旧别名
    if _mci(f'open "{path}" type mpegvideo alias {_BGM_ALIAS}') != 0:
        return
    _mci(f"setaudio {_BGM_ALIAS} volume to {_BGM_VOLUME}")
    if _mci(f"play {_BGM_ALIAS} repeat") == 0:
        _bgm_playing = True


def stop_bgm() -> None:
    """停止背景音乐并释放 MCI 设备。"""
    global _bgm_playing
    if sys.platform != "win32":
        return
    _mci(f"stop {_BGM_ALIAS}")
    _mci(f"close {_BGM_ALIAS}")
    _bgm_playing = False


def set_bgm_enabled(app: Optional[Any], enabled: bool) -> None:
    """设置页切换提示音开关时调用，立即生效。"""
    if enabled:
        start_bgm(app)
    else:
        stop_bgm()


def is_bgm_playing() -> bool:
    return _bgm_playing
