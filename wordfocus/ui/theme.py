"""界面主题：颜色、字体与通用绘制工具。"""

from __future__ import annotations

import tkinter as tk

BG = "#F4F2EC"
PAPER = "#FFFFFF"
INK = "#1F2328"
MUTED = "#7C8189"
LINE = "#E1DED5"
ACCENT = "#2E6B5E"
ACCENT_DARK = "#235548"
SOFT = "#E8F0EC"
WARN = "#A96B3A"
DANGER = "#B4574E"
GOLD = "#A88334"
DIM = "#E9E6DD"

FONT_CN = "Microsoft YaHei UI"
FONT_EN = "Georgia"


def font(size: int, weight: str = "normal", family: str = FONT_CN) -> tuple:
    return (family, size, weight)


def en_font(size: int, weight: str = "normal") -> tuple:
    return (FONT_EN, size, weight)


def round_rect(canvas: tk.Canvas, x1: float, y1: float, x2: float, y2: float,
               radius: float = 12, **kwargs) -> int:
    """在 Canvas 上绘制圆角矩形（平滑多边形近似）。"""
    r = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    points = [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


def clear(widget: tk.Widget) -> None:
    for child in widget.winfo_children():
        child.destroy()
