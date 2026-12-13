"""学习统计：累计指标、正确率趋势、专注度趋势与每日时长。"""

from __future__ import annotations

import tkinter as tk

from ...config import BANKS
from .. import theme
from ..base import BasePage
from ..theme import ACCENT, BG, INK, LINE, MUTED, PAPER
from ..widgets import BarChart, Chip, LineChart, ScrollFrame, StatCard


class StatsPage(BasePage):
    def build(self) -> None:
        user = self.app.user
        summary = self.app.stats.summary(user.id)
        trend = self.app.stats.trend(user.id, days=14)

        self.header("学习统计", f"累计学习 {summary['total_seconds'] // 60} 分钟 · "
                                f"{summary['sessions']} 次练习")

        cards = tk.Frame(self, bg=BG)
        cards.pack(fill="x", padx=20, pady=(2, 6))
        rows = [
            [("累计词数", str(int(summary["lifetime_words"])), "含复习"),
             ("正确率", f"{summary['accuracy'] * 100:.0f}%", "全部作答")],
            [("平均专注", f"{summary['avg_focus']:.0f}", "专注度均值"),
             ("已通关卡", str(summary["cleared"]), f"共 {self.app.db.total_levels()} 关")],
        ]
        for row_items in rows:
            row = tk.Frame(cards, bg=BG)
            row.pack(fill="x", pady=3)
            for idx, (label, value, hint) in enumerate(row_items):
                StatCard(row, label, value, hint, width=190).pack(
                    side="left", expand=True, padx=(0 if idx == 0 else 6, 0))

        scroll = ScrollFrame(self, height=560)
        scroll.pack(fill="both", expand=True, padx=20)
        body = scroll.inner

        self._chart_block(body, "正确率趋势（近 14 天）", "每日答题正确率",
                          lambda parent: self._accuracy_chart(parent, trend))
        self._chart_block(body, "专注度趋势（近 14 天）", "单日均值",
                          lambda parent: self._focus_chart(parent, trend))
        self._chart_block(body, "每日学习时长", "分钟",
                          lambda parent: self._minutes_chart(parent, trend))
        self._bank_block(body)

        tk.Label(body, text="数据来自本机 SQLite，可在「我的 - 设置」导出 CSV。",
                 bg=BG, fg=MUTED, font=theme.font(9)).pack(anchor="w", pady=(4, 16))

    # ------------------------------------------------------------------ 图表
    def _chart_block(self, parent: tk.Widget, title: str, subtitle: str, factory) -> None:
        box = tk.Frame(parent, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        box.pack(fill="x", pady=(6, 2))
        head = tk.Frame(box, bg=PAPER)
        head.pack(fill="x", padx=12, pady=(10, 0))
        tk.Label(head, text=title, bg=PAPER, fg=INK,
                 font=theme.font(11, "bold")).pack(side="left")
        tk.Label(head, text=subtitle, bg=PAPER, fg=MUTED,
                 font=theme.font(8)).pack(side="right")
        chart = factory(box)
        chart.pack(padx=6, pady=(2, 8))

    def _accuracy_chart(self, parent: tk.Widget, trend: dict) -> LineChart:
        chart = LineChart(parent, width=392, height=150)
        chart.draw(trend["labels"], trend["accuracy"])
        return chart

    def _focus_chart(self, parent: tk.Widget, trend: dict) -> LineChart:
        chart = LineChart(parent, width=392, height=150)
        chart.draw(trend["labels"], trend["focus"])
        return chart

    def _minutes_chart(self, parent: tk.Widget, trend: dict) -> BarChart:
        chart = BarChart(parent, width=392, height=140)
        chart.draw(trend["labels"], trend["minutes"])
        return chart

    def _bank_block(self, parent: tk.Widget) -> None:
        box = tk.Frame(parent, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        box.pack(fill="x", pady=(6, 4))
        tk.Label(box, text="词库进度", bg=PAPER, fg=INK,
                 font=theme.font(11, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        overview = self.app.stats.bank_overview(self.app.user.id)
        for item in overview:
            row = tk.Frame(box, bg=PAPER)
            row.pack(fill="x", padx=12, pady=3)
            tk.Label(row, text=item["name"], bg=PAPER, fg=INK,
                     font=theme.font(9), width=5, anchor="w").pack(side="left")
            from ..widgets import ProgressBar

            bar = ProgressBar(row, width=250, bg=PAPER, height=6)
            bar.pack(side="left", padx=6)
            bar.set(item["cleared"] / 50)
            tk.Label(row, text=f"{item['cleared']}/50", bg=PAPER, fg=MUTED,
                     font=theme.font(8)).pack(side="right")
        tk.Frame(box, bg=PAPER, height=8).pack()
