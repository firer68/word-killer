"""关卡地图：50 关网格、解锁状态与三星记录。"""

from __future__ import annotations

import tkinter as tk

from ...config import BANKS
from .. import theme
from ..base import BasePage
from ..theme import ACCENT, BG, INK, LINE, MUTED, PAPER, SOFT
from ..widgets import ProgressBar, ScrollFrame


class LevelMapPage(BasePage):
    def build(self) -> None:
        bank = self.options.get("bank") or self.app.user.current_bank
        self.bank = bank
        self.bank_info = BANKS[bank]
        progress = self.app.db.progress_map(self.app.user.id, bank)
        self.progress = progress
        max_cleared = max(progress.keys()) if progress else 0
        size = self.app.user.level_word_count
        available = self.app.bank.levels_available(bank, size)

        self.header("关卡地图", f"{self.bank_info['name']} · {self.bank_info['desc']} · 每关 {size} 词")

        tabs = tk.Frame(self, bg=BG)
        tabs.pack(fill="x", padx=16)
        for idx, (key, info) in enumerate(BANKS.items()):
            selected = key == bank
            chip = tk.Label(tabs, text=info["name"], bg=SOFT if selected else PAPER,
                            fg=ACCENT if selected else INK,
                            font=theme.font(9, "bold" if selected else "normal"),
                            highlightbackground=LINE, highlightthickness=1,
                            padx=7, pady=5, cursor="hand2")
            chip.grid(row=idx // 4, column=idx % 4, padx=2, pady=2, sticky="ew")
            chip.bind("<Button-1>", lambda _e, k=key: self._switch(k))
        for col in range(4):
            tabs.columnconfigure(col, weight=1)

        stat = tk.Frame(self, bg=BG)
        stat.pack(fill="x", padx=20, pady=(12, 4))
        cleared = sum(1 for p in progress.values() if p.stars > 0)
        tk.Label(stat, text=f"已通关 {cleared}/{available} 关", bg=BG, fg=INK,
                 font=theme.font(10, "bold")).pack(side="left")
        stars = sum(p.stars for p in progress.values())
        tk.Label(stat, text=f"累计 {stars} 星", bg=BG, fg=MUTED,
                 font=theme.font(9)).pack(side="right")
        bar = ProgressBar(self, width=400, height=6)
        bar.pack(fill="x", padx=20, pady=(2, 8))
        bar.set(cleared / max(1, available))

        scroll = ScrollFrame(self, height=520)
        scroll.pack(fill="both", expand=True, padx=16)
        grid = scroll.inner
        for level in range(1, 51):
            unlocked = level <= max(max_cleared + 1, 1) and level <= available
            record = progress.get(level)
            stars_count = record.stars if record else 0
            node = tk.Canvas(grid, width=66, height=78, bg=BG,
                             highlightthickness=0, bd=0, cursor="hand2")
            node.grid(row=(level - 1) // 5, column=(level - 1) % 5, padx=2, pady=4)
            self._draw_node(node, level, stars_count, unlocked)
            node.bind("<Button-1>",
                      lambda _e, lv=level, ok=unlocked: self._open_level(lv, ok))
        for col in range(5):
            grid.columnconfigure(col, weight=1)

        tk.Label(self, text="提示：通过当前关卡后自动解锁下一关；三星需要正确率 ≥ 90%",
                 bg=BG, fg=MUTED, font=theme.font(9)).pack(pady=(4, 10))

    def _draw_node(self, canvas: tk.Canvas, level: int, stars: int, unlocked: bool) -> None:
        canvas.delete("all")
        if stars > 0:
            fill, outline, fg = SOFT, ACCENT, ACCENT
        elif unlocked:
            fill, outline, fg = PAPER, LINE, INK
        else:
            fill, outline, fg = "#EFECE4", "#EFECE4", "#B7B2A7"
        theme.round_rect(canvas, 4, 4, 62, 62, 12, fill=fill, outline=outline)
        canvas.create_text(33, 29, text=str(level), fill=fg,
                           font=theme.font(15, "bold"))
        star_text = "★" * stars + "☆" * (3 - stars) if stars else ("未解锁" if not unlocked else "未通关")
        canvas.create_text(33, 52, text=star_text, fill=fg if stars else MUTED,
                           font=theme.font(8 if not stars else 10,
                                           "bold" if stars else "normal"))

    def _switch(self, bank: str) -> None:
        self.app.switch_bank(bank)
        self.app.show("levels")

    def _open_level(self, level: int, unlocked: bool) -> None:
        if not unlocked:
            self.app.toast("先通过前一关才能解锁")
            return
        self.app.show("game", bank=self.bank, level_no=level, kind="level")
