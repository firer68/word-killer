"""复习中心：艾宾浩斯到期词列表与复习入口。"""

from __future__ import annotations

import tkinter as tk

from ...config import EBBINGHAUS_DAYS
from .. import theme
from ..base import BasePage
from ..theme import ACCENT, BG, INK, LINE, MUTED, PAPER, SOFT
from ..widgets import CanvasButton, Chip, ScrollFrame


class ReviewPage(BasePage):
    def build(self) -> None:
        user = self.app.user
        due = self.app.db.due_cards(user.id, limit=200)
        learned = self.app.db.learned_words(user.id)
        overdue = sum(1 for card in due if card.overdue_days >= 1)
        self.header("复习中心", "按遗忘曲线安排，今天该复习的单词都在这里")

        summary = tk.Frame(self, bg=BG)
        summary.pack(fill="x", padx=20, pady=(2, 8))
        boxes = [("今日到期", str(len(due)), "个"), ("逾期", str(overdue), "个"),
                 ("已进入记忆卡", str(learned), "个")]
        for idx, (label, value, unit) in enumerate(boxes):
            box = tk.Frame(summary, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
            box.pack(side="left", expand=True, fill="x", padx=(0 if idx == 0 else 6, 0))
            tk.Label(box, text=label, bg=PAPER, fg=MUTED, font=theme.font(9)).pack(
                anchor="w", padx=10, pady=(8, 0))
            row = tk.Frame(box, bg=PAPER)
            row.pack(anchor="w", padx=10, pady=(0, 8))
            tk.Label(row, text=value, bg=PAPER, fg=INK,
                     font=theme.font(18, "bold")).pack(side="left")
            tk.Label(row, text=f" {unit}", bg=PAPER, fg=MUTED,
                     font=theme.font(9)).pack(side="left", pady=(6, 0))

        explain = tk.Frame(self, bg=SOFT)
        explain.pack(fill="x", padx=20, pady=(0, 10))
        tk.Label(explain, text="复习规则", bg=SOFT, fg=theme.ACCENT_DARK,
                 font=theme.font(10, "bold")).pack(anchor="w", padx=12, pady=(8, 0))
        tk.Label(explain,
                 text="答对后按 " + " / ".join(str(d) for d in EBBINGHAUS_DAYS) +
                      " 天递增间隔；答错立即回到明天，并在本轮重新入队。",
                 bg=SOFT, fg=theme.ACCENT_DARK, font=theme.font(9),
                 wraplength=336, justify="left").pack(anchor="w", padx=12, pady=(2, 10))

        CanvasButton(self, f"开始复习（{min(20, len(due))} 词）" if due else "今天没有到期词",
                     self._start, width=400, height=46,
                     fill=theme.ACCENT if due else "#D9D5CA",
                     fg="#FFFFFF" if due else "#8F8B80").pack(padx=20, pady=(0, 10))

        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=20)
        tk.Label(header, text="到期单词", bg=BG, fg=INK,
                 font=theme.font(12, "bold")).pack(side="left")
        tk.Label(header, text=f"共 {len(due)} 个", bg=BG, fg=MUTED,
                 font=theme.font(9)).pack(side="right")

        scroll = ScrollFrame(self, height=400)
        scroll.pack(fill="both", expand=True, padx=20, pady=(4, 12))
        body = scroll.inner
        if not due:
            empty = tk.Frame(body, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
            empty.pack(fill="x", pady=4)
            tk.Label(empty, text="今天没有需要复习的单词", bg=PAPER, fg=INK,
                     font=theme.font(11, "bold")).pack(anchor="w", padx=14, pady=(14, 2))
            tk.Label(empty, text="去闯关学习新词，明天这里会出现第一批复习卡。",
                     bg=PAPER, fg=MUTED, font=theme.font(9)).pack(anchor="w", padx=14, pady=(0, 14))
        for card in due[:40]:
            word = self.app.bank.lookup(card.word)
            row = tk.Frame(body, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
            row.pack(fill="x", pady=3)
            left = tk.Frame(row, bg=PAPER)
            left.pack(side="left", fill="x", expand=True, padx=12, pady=8)
            tk.Label(left, text=f"{card.word}", bg=PAPER, fg=INK,
                     font=(theme.FONT_EN, 12, "bold"), anchor="w").pack(anchor="w")
            meaning = word.meaning if word else ""
            tk.Label(left, text=meaning, bg=PAPER, fg=MUTED, font=theme.font(9),
                     anchor="w").pack(anchor="w")
            right = tk.Frame(row, bg=PAPER)
            right.pack(side="right", padx=12)
            due_text = f"逾期 {card.overdue_days} 天" if card.overdue_days else "今天到期"
            color = theme.DANGER if card.overdue_days else ACCENT
            Chip(right, due_text, bg=PAPER, fg=color).pack(anchor="e")
            tk.Label(right, text=f"第 {card.stage} 阶段", bg=PAPER, fg=MUTED,
                     font=theme.font(8)).pack(anchor="e")

    def _start(self) -> None:
        due = self.app.db.due_cards(self.app.user.id, limit=20)
        if not due:
            self.app.toast("今天没有到期单词，先去闯关吧")
            return
        words = [w for w in (self.app.bank.lookup(card.word) for card in due) if w]
        if len(words) < 4:
            self.app.toast("到期词不足，先去闯关积累一些单词")
            return
        self.app.show("game", bank=self.app.user.current_bank, level_no=0,
                      kind="review", words=words)
