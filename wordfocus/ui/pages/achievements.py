"""成就页：徽章进度可视化。"""

from __future__ import annotations

import tkinter as tk

from .. import theme
from ..base import BasePage
from ..theme import ACCENT, BG, INK, LINE, MUTED, PAPER, SOFT
from ..widgets import Chip, ProgressBar, ScrollFrame


class AchievementsPage(BasePage):
    def build(self) -> None:
        snapshot = self.app.achievements.snapshot(self.app.db, self.app.user.id)
        unlocked = sum(1 for _, _, flag in snapshot if flag)
        self.header("成就", f"已解锁 {unlocked}/{len(snapshot)} · 进度自动保存")

        scroll = ScrollFrame(self, height=740)
        scroll.pack(fill="both", expand=True, padx=20, pady=(2, 10))
        body = scroll.inner
        for achievement, progress, flag in snapshot:
            card = tk.Frame(body, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
            card.pack(fill="x", pady=4)
            row = tk.Frame(card, bg=PAPER)
            row.pack(fill="x", padx=14, pady=(12, 4))
            badge = tk.Canvas(row, width=40, height=40, bg=SOFT if flag else "#EFECE4",
                              highlightthickness=0, bd=0)
            badge.pack(side="left")
            badge.create_oval(4, 4, 36, 36, outline=ACCENT if flag else "#C9C4B8", width=2)
            badge.create_text(20, 20, text=achievement.icon,
                              fill=ACCENT if flag else "#B0ABA0",
                              font=theme.font(15, "bold"))
            text_box = tk.Frame(row, bg=PAPER)
            text_box.pack(side="left", fill="x", expand=True, padx=(10, 6))
            tk.Label(text_box, text=achievement.title, bg=PAPER, fg=INK,
                     font=theme.font(11, "bold"), anchor="w").pack(anchor="w")
            tk.Label(text_box, text=achievement.description, bg=PAPER, fg=MUTED,
                     font=theme.font(9), anchor="w", wraplength=250,
                     justify="left").pack(anchor="w")
            Chip(row, "已解锁" if flag else "进行中",
                 bg=SOFT if flag else "#F1EEE6",
                 fg=ACCENT if flag else MUTED).pack(side="right", anchor="n", pady=4)
            bar_row = tk.Frame(card, bg=PAPER)
            bar_row.pack(fill="x", padx=14, pady=(4, 12))
            bar = ProgressBar(bar_row, width=300, height=6)
            bar.pack(side="left")
            bar.set(progress)
            tk.Label(bar_row, text=f"{int(progress * achievement.target)}/"
                                   f"{int(achievement.target)}{achievement.unit}",
                     bg=PAPER, fg=MUTED, font=theme.font(8)).pack(side="right")
