"""游戏过程特效：开始/结束缩放动画、单词完成后的攻击动画。

实现方式：创建一个覆盖在应用窗口上方的透明置顶 Toplevel，用颜色键
（transparentcolor）把背景抠掉，只留下 PNG 精灵，因此特效不会挡住游戏界面，
动画结束后窗口自动销毁。若系统不支持颜色键，则自动退化为无特效，不影响游戏。
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from typing import Callable, Optional

from PIL import Image, ImageTk

from ..config import ASSET_DIR
from .audio import play as play_effect, stop as stop_effect

KEY_COLOR = "#010203"
_image_cache: dict[str, Image.Image] = {}


def _load(name: str) -> Optional[Image.Image]:
    """加载素材并按原始尺寸缓存，缺失文件时返回 None。"""
    if name in _image_cache:
        return _image_cache[name]
    path: Path = ASSET_DIR / name
    if not path.exists():
        return None
    try:
        image = Image.open(path).convert("RGBA")
        bbox = image.getbbox()
        if bbox:
            image = image.crop(bbox)      # 去掉四周透明留白，保证放大后的画面真正占满窗口
    except OSError:
        return None
    _image_cache[name] = image
    return image


def _scaled(name: str, width: int, flip: bool = False) -> Optional[ImageTk.PhotoImage]:
    image = _load(name)
    if image is None:
        return None
    ratio = width / image.width
    resized = image.resize((max(1, width), max(1, int(image.height * ratio))),
                          Image.LANCZOS)
    if flip:
        resized = resized.transpose(Image.FLIP_LEFT_RIGHT)
    return ImageTk.PhotoImage(resized)


class _FxWindow:
    """覆盖整个应用窗口的透明绘图窗口。margin 用于让素材略微超出窗口边缘。"""

    def __init__(self, app, margin: int = 0) -> None:
        self.app = app
        self.closed = False
        self.margin = margin
        self.win = tk.Toplevel(app)
        self.win.overrideredirect(True)
        for name, value in (("-topmost", True), ("-transparentcolor", KEY_COLOR),
                            ("-disabled", True)):
            try:
                self.win.attributes(name, value)
            except tk.TclError:
                pass
        self.width = max(240, app.winfo_width()) + margin * 2
        self.height = max(320, app.winfo_height()) + margin * 2
        x = app.winfo_rootx() - margin
        y = app.winfo_rooty() - margin
        self.win.geometry(f"{self.width}x{self.height}+{x}+{y}")
        self.win.configure(bg=KEY_COLOR)
        self.canvas = tk.Canvas(self.win, width=self.width, height=self.height,
                                bg=KEY_COLOR, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self._photos: list[ImageTk.PhotoImage] = []

    def keep(self, photo: ImageTk.PhotoImage) -> ImageTk.PhotoImage:
        self._photos.append(photo)
        return photo

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        try:
            self.win.destroy()
        except tk.TclError:
            pass


class ZoomInEffect:
    """图片由小放大到目标尺寸，停留片刻后缩小消失。"""

    def __init__(self, app, filename: str, width_ratio: float = 0.86,
                 hold_ms: int = 750, on_done: Optional[Callable] = None) -> None:
        self.fx = _FxWindow(app, margin=40)      # 留出余量，让画面可以略超出软件窗口
        self.app = app
        self.on_done = on_done
        self.closed = False
        image = _load(filename)
        if image is None:
            self.fx.close()
            self.closed = True
            return
        target_w = int(app.winfo_width() * width_ratio)
        target_h = max(1, int(image.height * target_w / image.width))
        self.base = image.resize((target_w, target_h), Image.LANCZOS)
        self.item = self.fx.canvas.create_image(
            self.fx.width / 2, self.fx.height * 0.42, anchor="center")
        self.frames = 13
        self.index = 0
        self.hold_ms = hold_ms
        self._animate()

    def _animate(self) -> None:
        if self.fx.closed:
            return
        total = self.frames - 1
        t = self.index / total
        eased = 1 - (1 - t) ** 3                    # 先快后慢的放大
        scale = 0.16 + 0.84 * eased
        width = max(12, int(self.base.width * scale))
        height = max(6, int(self.base.height * scale))
        photo = ImageTk.PhotoImage(self.base.resize((width, height), Image.BILINEAR))
        self.fx.keep(photo)
        self.fx.canvas.itemconfigure(self.item, image=photo)
        self.index += 1
        if self.index < self.frames:
            self.fx.canvas.after(28, self._animate)
        else:
            self.fx.canvas.after(self.hold_ms, self._shrink)

    def _shrink(self) -> None:
        if self.fx.closed:
            return
        for step in (0.75, 0.5, 0.25, 0.05):
            width = max(8, int(self.base.width * step))
            height = max(4, int(self.base.height * step))
            photo = ImageTk.PhotoImage(self.base.resize((width, height), Image.BILINEAR))
            self.fx.keep(photo)
            self.fx.canvas.itemconfigure(self.item, image=photo)
            self.fx.canvas.update()
        self.close()

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.fx.close()
        if self.on_done:
            self.on_done()


class BattleEffect:
    """人物1（左上）向人物2（右下）发射火焰特效，逐渐加速并产生命中闪光。"""

    def __init__(self, app, on_done: Optional[Callable] = None) -> None:
        self.fx = _FxWindow(app)
        self.app = app
        self.on_done = on_done
        self.closed = False
        fx = self.fx
        canvas = fx.canvas
        self.char1 = _scaled("人物1.png", 132)
        self.char2 = _scaled("人物2.png", 136, flip=True)
        self.attack = _scaled("攻击特效.png", 210)
        if not (self.char1 and self.char2 and self.attack):
            fx.close()
            self.closed = True
            return
        for photo in (self.char1, self.char2, self.attack):
            fx.keep(photo)

        self.start = (int(fx.width * 0.17), int(fx.height * 0.14))
        self.target = (int(fx.width * 0.83), int(fx.height * 0.80))
        canvas.create_image(*self.start, image=self.char1, anchor="center")
        self.char2_item = canvas.create_image(*self.target, image=self.char2,
                                              anchor="center")
        self.attack_item = canvas.create_image(*self.start, image=self.attack,
                                               anchor="center", state="hidden")
        self.frames = 26
        self.index = 0
        self._flash_items: list[int] = []
        self._step()

    def _step(self) -> None:
        if self.fx.closed:
            return
        total = self.frames - 1
        t = min(1.0, self.index / total)
        eased = t ** 2.2                                  # 逐渐加速
        x = self.start[0] + (self.target[0] - self.start[0]) * eased
        y = self.start[1] + (self.target[1] - self.start[1]) * eased
        self.fx.canvas.coords(self.attack_item, x, y)
        if self.index == 2:
            self.fx.canvas.itemconfigure(self.attack_item, state="normal")
        if self.index < self.frames:
            self.index += 1
            self.fx.canvas.after(22, self._step)
        else:
            self.fx.canvas.itemconfigure(self.attack_item, state="hidden")
            self._impact()

    def _impact(self) -> None:
        canvas = self.fx.canvas
        x, y = self.target
        for radius, color in ((26, "#FFF3C4"), (40, "#F6B23F"), (54, "#D9542F")):
            item = canvas.create_oval(x - radius, y - radius, x + radius, y + radius,
                                      outline=color, width=4)
            self._flash_items.append(item)
        canvas.itemconfigure(self.char2_item, state="normal")
        shake = [(10, -8), (-6, 10), (8, 4), (-4, -6), (0, 0)]
        for step, (dx, dy) in enumerate(shake):
            canvas.after(step * 45, lambda a=dx, b=dy: canvas.coords(
                self.char2_item, self.target[0] + a, self.target[1] + b))
        canvas.after(120, lambda: [canvas.delete(i) for i in self._flash_items])
        canvas.after(420, self.close)

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.fx.close()
        if self.on_done:
            self.on_done()


class EffectPlayer:
    """页面级特效管理器：特效排队播放，保证每一个动画都完整播完再播下一个。

    连续答对时如果后一个特效立刻盖上来，前一个会看起来「停在中途」，因此这里
    用队列串行播放；页面销毁时统一关闭所有窗口。
    """

    def __init__(self, app) -> None:
        self.app = app
        self._queue: list[str] = []
        self._current = None
        self._closed = False

    def intro(self) -> None:
        self._enqueue("intro")

    def outro(self) -> None:
        self._enqueue("outro")

    def battle(self) -> None:
        self._enqueue("battle")

    # ------------------------------------------------------------------ 内部
    def _enqueue(self, kind: str) -> None:
        self._queue.append(kind)
        self._pump()

    def _pump(self) -> None:
        if self._closed or self._current is not None or not self._queue:
            return
        kind = self._queue.pop(0)
        if kind == "intro":
            effect = ZoomInEffect(self.app, "开始.png", width_ratio=1.10,
                                  hold_ms=700, on_done=self._finished)
        elif kind == "outro":
            effect = ZoomInEffect(self.app, "结束.png", width_ratio=1.12,
                                  hold_ms=900, on_done=self._finished)
        else:
            effect = BattleEffect(self.app, on_done=self._finished)
        if getattr(effect, "closed", False):
            self._finished()
            return
        play_effect(kind, self.app)
        self._current = effect

    def _finished(self) -> None:
        self._current = None
        self._pump()

    def cancel(self) -> None:
        """立刻结束当前特效并清空队列（如失败后选择复活时），不关闭播放器。"""
        self._queue.clear()
        stop_effect()
        if self._current is not None:
            self._current.on_done = None
            try:
                self._current.close()
            except Exception:
                pass
            self._current = None

    def close_all(self) -> None:
        self._closed = True
        self._queue.clear()
        stop_effect()
        if self._current is not None:
            self._current.on_done = None
            try:
                self._current.close()
            except Exception:
                pass
            self._current = None
