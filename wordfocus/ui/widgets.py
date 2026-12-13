"""可复用界面控件：按钮、进度条、生命值、图表、滚动容器等。"""

from __future__ import annotations

import tkinter as tk
from typing import Callable, Optional

from . import theme
from .theme import BG, DIM, INK, LINE, MUTED, PAPER, SOFT


class CanvasButton(tk.Canvas):
    """扁平圆角按钮，支持禁用与换色。"""

    def __init__(self, parent: tk.Widget, text: str, command: Optional[Callable] = None,
                 width: int = 320, height: int = 46, fill: str = theme.ACCENT,
                 fg: str = "#FFFFFF", bg: str = BG, radius: int = 14,
                 font_size: int = 13, bold: bool = True, outline: str = "",
                 wrap: int = 0) -> None:
        super().__init__(parent, width=width, height=height, bg=bg,
                         highlightthickness=0, bd=0)
        self._text = text
        self._command = command
        self._fill = fill
        self._fg = fg
        self._radius = radius
        self._font = theme.font(font_size, "bold" if bold else "normal")
        self._outline = outline
        self._enabled = True
        self._wrap = wrap
        self._width = width
        self._height = height
        self._draw()
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.configure(cursor="hand2")

    def _draw(self) -> None:
        self.delete("all")
        fill = self._fill if self._enabled else DIM
        fg = self._fg if self._enabled else "#A8A59C"
        theme.round_rect(self, 1, 1, self._width - 1, self._height - 1,
                         self._radius, fill=fill,
                         outline=self._outline or fill)
        self.create_text(self._width / 2, self._height / 2, text=self._text,
                         fill=fg, font=self._font, width=self._wrap or 0,
                         justify="center")

    def _on_click(self, _event) -> None:
        if self._enabled and self._command:
            self._command()

    def _on_enter(self, _event) -> None:
        if self._enabled:
            self.configure(cursor="hand2")

    def _on_leave(self, _event) -> None:
        self.configure(cursor="")

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self._draw()

    def set_text(self, text: str) -> None:
        self._text = text
        self._draw()

    def set_style(self, fill: str, fg: str = "#FFFFFF", outline: str = "") -> None:
        self._fill, self._fg, self._outline = fill, fg, outline
        self._draw()

    @property
    def enabled(self) -> bool:
        return self._enabled


class ProgressBar(tk.Canvas):
    def __init__(self, parent: tk.Widget, width: int = 320, height: int = 8,
                 bg: str = BG, track: str = LINE, color: str = theme.ACCENT) -> None:
        super().__init__(parent, width=width, height=height, bg=bg,
                         highlightthickness=0, bd=0)
        self._width = width
        self._height = height
        self._track = track
        self._color = color
        self._value = 0.0
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        theme.round_rect(self, 0, 0, self._width, self._height,
                         self._height / 2, fill=self._track, outline=self._track)
        width = max(0.0, min(1.0, self._value)) * self._width
        if width > 2:
            theme.round_rect(self, 0, 0, width, self._height,
                             self._height / 2, fill=self._color, outline=self._color)

    def set(self, value: float) -> None:
        self._value = max(0.0, min(1.0, value))
        self._draw()

    def set_color(self, color: str) -> None:
        self._color = color
        self._draw()


class Hearts(tk.Canvas):
    def __init__(self, parent: tk.Widget, total: int = 3, size: int = 22,
                 bg: str = BG) -> None:
        super().__init__(parent, width=size * total + 6 * (total - 1),
                         height=size + 6, bg=bg, highlightthickness=0, bd=0)
        self.total = total
        self.size = size
        self.bg = bg
        self.lives = total
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        for i in range(self.total):
            x = i * (self.size + 6) + self.size / 2
            alive = i < self.lives
            self.create_text(x, self.size / 2 + 2, text="♥",
                             fill=theme.DANGER if alive else "#D7D3C8",
                             font=(theme.FONT_CN, self.size - 4, "bold"))

    def set_lives(self, lives: int) -> None:
        self.lives = max(0, min(self.total, lives))
        self._draw()


class StatCard(tk.Frame):
    """小型指标卡：数值 + 说明。"""

    def __init__(self, parent: tk.Widget, label: str, value: str = "0",
                 hint: str = "", bg: str = PAPER, width: int = 96) -> None:
        super().__init__(parent, bg=bg, highlightbackground=LINE,
                         highlightthickness=1, width=width, height=86)
        self.pack_propagate(False)
        self._label = tk.Label(self, text=label, bg=bg, fg=MUTED,
                               font=theme.font(10))
        self._label.pack(anchor="w", padx=12, pady=(10, 0))
        self._value = tk.Label(self, text=value, bg=bg, fg=INK,
                               font=theme.font(19, "bold"))
        self._value.pack(anchor="w", padx=12)
        self._hint = tk.Label(self, text=hint, bg=bg, fg=MUTED,
                              font=theme.font(9))
        self._hint.pack(anchor="w", padx=12)

    def update_value(self, value: str, hint: Optional[str] = None) -> None:
        self._value.configure(text=value)
        if hint is not None:
            self._hint.configure(text=hint)


class ScrollFrame(tk.Frame):
    """支持鼠标滚轮的纵向滚动容器。"""

    def __init__(self, parent: tk.Widget, bg: str = BG, height: int = 600) -> None:
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, height=height)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._on_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_wheel)
        self._enabled = True

    def _on_configure(self, _event) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event) -> None:
        self.canvas.itemconfigure(self._window, width=event.width)

    def _on_wheel(self, event) -> None:
        if not self._enabled or not self.winfo_exists():
            return
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def destroy(self) -> None:
        try:
            self.canvas.unbind_all("<MouseWheel>")
        except tk.TclError:
            pass
        super().destroy()


class LineChart(tk.Canvas):
    """轻量折线图（支持双序列）。"""

    def __init__(self, parent: tk.Widget, width: int = 380, height: int = 150,
                 bg: str = PAPER, y_max: float = 100.0, unit: str = "%") -> None:
        super().__init__(parent, width=width, height=height, bg=bg,
                         highlightthickness=0, bd=0)
        self._width = width
        self._height = height
        self._y_max = y_max
        self._unit = unit
        self._labels: list[str] = []
        self.draw([], [], [])

    def draw(self, labels: list[str], series_a: list[float],
             series_b: Optional[list[float]] = None) -> None:
        self.delete("all")
        self._labels = labels
        left, right, top, bottom = 34, 10, 16, 26
        plot_w = self._width - left - right
        plot_h = self._height - top - bottom

        for i in range(4):
            y = top + plot_h * i / 3
            self.create_line(left, y, left + plot_w, y, fill=LINE, dash=(2, 3))
            self.create_text(left - 6, y, text=f"{int(self._y_max * (3 - i) / 3)}",
                             anchor="e", fill=MUTED, font=theme.font(8))
        if not series_a:
            self.create_text(self._width / 2, self._height / 2, text="暂无数据",
                             fill=MUTED, font=theme.font(10))
            return

        count = len(series_a)
        step = plot_w / max(1, count - 1)
        for series, color in ((series_a, theme.ACCENT), (series_b or [], theme.WARN)):
            if not series:
                continue
            points = []
            for idx, value in enumerate(series):
                x = left + idx * step
                y = top + plot_h * (1 - min(1.0, value / self._y_max))
                points.extend([x, y])
            if len(points) >= 4:
                self.create_line(*points, fill=color, width=2, smooth=True)
            for idx in range(0, len(points), 2):
                self.create_oval(points[idx] - 2.5, points[idx + 1] - 2.5,
                                 points[idx] + 2.5, points[idx + 1] + 2.5,
                                 fill=color, outline=color)
        if labels:
            for idx in (0, count // 2, count - 1):
                if 0 <= idx < len(labels):
                    x = left + idx * step
                    anchor = "w" if idx == 0 else ("e" if idx == count - 1 else "center")
                    self.create_text(x, self._height - 10, text=labels[idx],
                                     fill=MUTED, font=theme.font(8), anchor=anchor)


class BarChart(tk.Canvas):
    def __init__(self, parent: tk.Widget, width: int = 380, height: int = 140,
                 bg: str = PAPER, unit: str = "分钟") -> None:
        super().__init__(parent, width=width, height=height, bg=bg,
                         highlightthickness=0, bd=0)
        self._width = width
        self._height = height
        self._unit = unit
        self.draw([], [])

    def draw(self, labels: list[str], values: list[float]) -> None:
        self.delete("all")
        left, right, top, bottom = 34, 10, 14, 26
        plot_w = self._width - left - right
        plot_h = self._height - top - bottom
        for i in range(3):
            y = top + plot_h * i / 2
            self.create_line(left, y, left + plot_w, y, fill=LINE, dash=(2, 3))
        if not values or max(values) <= 0:
            self.create_text(self._width / 2, self._height / 2, text="暂无数据",
                             fill=MUTED, font=theme.font(10))
            return
        peak = max(values)
        self.create_text(left - 6, top, text=f"{peak:.0f}", anchor="e",
                         fill=MUTED, font=theme.font(8))
        self.create_text(left - 6, top + plot_h, text="0", anchor="e",
                         fill=MUTED, font=theme.font(8))
        count = len(values)
        slot = plot_w / count
        bar_w = slot * 0.55
        for idx, value in enumerate(values):
            x = left + slot * idx + slot / 2
            h = plot_h * (value / peak) if peak else 0
            if h > 0:
                theme.round_rect(self, x - bar_w / 2, top + plot_h - h,
                                 x + bar_w / 2, top + plot_h, 4,
                                 fill=theme.ACCENT, outline=theme.ACCENT)
            if idx % 2 == 0 and idx < len(labels):
                anchor = "w" if idx == 0 else ("e" if idx >= count - 2 else "center")
                self.create_text(x, self._height - 10, text=labels[idx],
                                 fill=MUTED, font=theme.font(8), anchor=anchor)


class Chip(tk.Label):
    """标签胶囊。"""

    def __init__(self, parent: tk.Widget, text: str, bg: str = SOFT,
                 fg: str = theme.ACCENT_DARK, padx: int = 10, pady: int = 3,
                 size: int = 10, bold: bool = False) -> None:
        super().__init__(parent, text=text, bg=bg, fg=fg,
                         font=theme.font(size, "bold" if bold else "normal"),
                         padx=padx, pady=pady)


def hairline(parent: tk.Widget, color: str = LINE) -> tk.Frame:
    frame = tk.Frame(parent, bg=color, height=1)
    return frame
