"""页面基类与通用头部。"""

from __future__ import annotations

import tkinter as tk

from . import theme
from .theme import BG, INK, LINE, MUTED, PAPER


class BasePage(tk.Frame):
    def __init__(self, app, parent: tk.Widget, **kwargs) -> None:
        super().__init__(parent, bg=BG)
        self.app = app
        self.options = kwargs
        self.build()

    def build(self) -> None:  # pragma: no cover - 由子类实现
        raise NotImplementedError

    # ------------------------------------------------------------------ 通用组件
    def header(self, title: str, subtitle: str = "", back: str | None = None) -> tk.Frame:
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=20, pady=(18, 6))
        if back:
            btn = tk.Label(bar, text="‹", bg=BG, fg=INK, font=theme.font(24))
            btn.pack(side="left", padx=(0, 8))
            btn.bind("<Button-1>", lambda _e: self.app.show(back))
            btn.configure(cursor="hand2")
        box = tk.Frame(bar, bg=BG)
        box.pack(side="left")
        tk.Label(box, text=title, bg=BG, fg=INK,
                 font=theme.font(19, "bold"), anchor="w").pack(anchor="w")
        if subtitle:
            tk.Label(box, text=subtitle, bg=BG, fg=MUTED,
                     font=theme.font(10), anchor="w").pack(anchor="w")
        return bar

    def section(self, text: str, sub: str = "") -> tk.Frame:
        box = tk.Frame(self, bg=BG)
        box.pack(fill="x", padx=20, pady=(14, 6))
        row = tk.Frame(box, bg=BG)
        row.pack(fill="x")
        tk.Label(row, text=text, bg=BG, fg=INK,
                 font=theme.font(13, "bold")).pack(side="left")
        if sub:
            tk.Label(row, text=sub, bg=BG, fg=MUTED,
                     font=theme.font(9)).pack(side="right")
        return box

    def card(self, parent: tk.Widget | None = None, padx: int = 20) -> tk.Frame:
        frame = tk.Frame(parent or self, bg=PAPER,
                         highlightbackground=LINE, highlightthickness=1)
        return frame


def money(value: int) -> str:
    return f"{value:,}"
