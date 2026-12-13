"""首页：今日概览、智能体提示、继续闯关与词库入口。"""

from __future__ import annotations

import tkinter as tk
from datetime import date

from ...config import BANKS, WEEKDAY_CN
from .. import theme
from ..base import BasePage
from ..theme import ACCENT, BG, DIM, INK, LINE, MUTED, PAPER, SOFT
from ..widgets import CanvasButton, Chip, ProgressBar, ScrollFrame, StatCard


class HomePage(BasePage):
    def build(self) -> None:
        self.scroll = ScrollFrame(self, height=800)
        self.scroll.pack(fill="both", expand=True)
        body = self.scroll.inner
        user = self.app.user
        summary = self.app.stats.summary(user.id)
        bank = user.current_bank
        bank_info = BANKS.get(bank, BANKS["cet4"])
        next_level = self.app.next_level(bank)
        size = user.level_word_count
        total_levels = self.app.bank.levels_available(bank, size)

        # ------------------------------------------------------------ 顶部
        top = tk.Frame(body, bg=BG)
        top.pack(fill="x", padx=20, pady=(18, 4))
        tk.Label(top, text="专注单词", bg=BG, fg=INK,
                 font=theme.font(22, "bold")).pack(side="left")
        info = tk.Frame(top, bg=BG)
        info.pack(side="right")
        Chip(info, f"连续 {user.streak_days} 天", bg=SOFT, fg=ACCENT).pack(side="left", padx=4)
        Chip(info, f"金币 {user.coins}", bg="#F3EEE2", fg=theme.GOLD).pack(side="left", padx=4)

        today = date.today()
        tk.Label(body, text=f"{today.month} 月 {today.day} 日 星期{WEEKDAY_CN[today.weekday()]}"
                            f" · 今天也要专注地记住每个词",
                 bg=BG, fg=MUTED, font=theme.font(10)).pack(anchor="w", padx=20, pady=(0, 10))

        # ------------------------------------------------------------ 智能体提示
        agent_card = tk.Frame(body, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        agent_card.pack(fill="x", padx=20, pady=(0, 12))
        head = tk.Frame(agent_card, bg=PAPER)
        head.pack(fill="x", padx=14, pady=(12, 2))
        tk.Label(head, text="专注教练", bg=PAPER, fg=INK,
                 font=theme.font(11, "bold")).pack(side="left")
        tk.Label(head, text="规则型智能体在线", bg=PAPER, fg=MUTED,
                 font=theme.font(9)).pack(side="right")
        message = self._agent_message(summary, next_level, bank_info["name"])
        tk.Label(agent_card, text=message, bg=PAPER, fg=INK, font=theme.font(10),
                 wraplength=360, justify="left", anchor="w").pack(
            fill="x", padx=14, pady=(0, 12))

        # ------------------------------------------------------------ 继续闯关
        cta = tk.Frame(body, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        cta.pack(fill="x", padx=20, pady=(0, 12))
        row = tk.Frame(cta, bg=PAPER)
        row.pack(fill="x", padx=16, pady=(14, 4))
        tk.Label(row, text=f"{bank_info['name']} · 第 {next_level} 关", bg=PAPER, fg=INK,
                 font=theme.font(14, "bold")).pack(side="left")
        tk.Label(row, text=f"已通关 {summary['cleared']}/{total_levels}", bg=PAPER,
                 fg=MUTED, font=theme.font(9)).pack(side="right")
        tk.Label(cta, text=f"{bank_info['desc']} · 每关 {size} 词 · 专注度 ≥ "
                           f"{user.focus_threshold} 才能翻卡",
                 bg=PAPER, fg=MUTED, font=theme.font(9), wraplength=360,
                 justify="left", anchor="w").pack(fill="x", padx=16)
        bar = ProgressBar(cta, width=360, bg=PAPER, height=6)
        bar.pack(anchor="w", padx=16, pady=(8, 10))
        bar.set(min(1.0, summary["cleared"] / max(1, total_levels)))
        CanvasButton(cta, f"开始第 {next_level} 关", self._start_level,
                     width=368, height=44, bg=PAPER).pack(padx=16, pady=(0, 14))

        # ------------------------------------------------------------ 今日数据
        tk.Label(body, text="今日数据", bg=BG, fg=INK,
                 font=theme.font(13, "bold")).pack(anchor="w", padx=20, pady=(4, 6))
        stats_row = tk.Frame(body, bg=BG)
        stats_row.pack(fill="x", padx=20)
        for col in range(3):
            stats_row.columnconfigure(col, weight=1)
        cards = [
            ("今日词数", str(summary["today_words"]), "目标 20"),
            ("正确率", f"{summary['today_accuracy'] * 100:.0f}%", "本轮答题"),
            ("平均专注", f"{summary['avg_focus']:.0f}", "累计"),
        ]
        for idx, (label, value, hint) in enumerate(cards):
            card = StatCard(stats_row, label, value, hint, width=118)
            card.grid(row=0, column=idx, sticky="nsew",
                      padx=(0 if idx == 0 else 6, 0))

        # ------------------------------------------------------------ 词库
        section = tk.Frame(body, bg=BG)
        section.pack(fill="x", padx=20, pady=(16, 6))
        tk.Label(section, text="选择词库", bg=BG, fg=INK,
                 font=theme.font(13, "bold")).pack(side="left")
        tk.Label(section, text=f"共 {self.app.bank.total_words()} 词条", bg=BG,
                 fg=MUTED, font=theme.font(9)).pack(side="right")

        grid = tk.Frame(body, bg=BG)
        grid.pack(fill="x", padx=20)
        for idx, (key, info) in enumerate(BANKS.items()):
            selected = key == bank
            chip = tk.Label(grid, text=f"{info['name']}\n{self.app.bank.bank_size(key)} 词",
                            bg=SOFT if selected else PAPER,
                            fg=ACCENT if selected else INK,
                            font=theme.font(10, "bold" if selected else "normal"),
                            highlightbackground=LINE, highlightthickness=1,
                            width=8, height=2, cursor="hand2")
            chip.grid(row=idx // 4, column=idx % 4, padx=4, pady=4, sticky="nsew")
            chip.bind("<Button-1>", lambda _e, k=key: self._select_bank(k))
        for col in range(4):
            grid.columnconfigure(col, weight=1)

        # ------------------------------------------------------------ 快捷入口
        quick = tk.Frame(body, bg=BG)
        quick.pack(fill="x", padx=20, pady=(10, 6))
        entries = [
            ("复习中心", f"{summary['due']}", lambda: self.app.show("review")),
            ("成就", f"{self.app.db.unlocked_achievements(user.id)}/10",
             lambda: self.app.show("achievements")),
            ("排行榜", "好友 · 全局", lambda: self.app.show("ranking")),
        ]
        for idx, (title, hint, action) in enumerate(entries):
            box = tk.Frame(quick, bg=PAPER, highlightbackground=LINE, highlightthickness=1,
                           cursor="hand2")
            box.pack(side="left", expand=True, fill="x", padx=(0 if idx == 0 else 8, 0))
            row = tk.Frame(box, bg=PAPER)
            row.pack(fill="x", padx=10, pady=9)
            tk.Label(row, text=title, bg=PAPER, fg=INK,
                     font=theme.font(10, "bold")).pack(side="left")
            tk.Label(row, text=str(hint), bg=PAPER, fg=MUTED,
                     font=theme.font(9)).pack(side="right")
            for widget in (box, row) + tuple(row.winfo_children()):
                widget.bind("<Button-1>", lambda _e, a=action: a())

        tk.Label(body, text=f"词库覆盖 {self.app.bank.coverage()} 个四六级/考研/雅思/托福词条 · "
                            "学习进度保存在本机 SQLite",
                 bg=BG, fg=MUTED, font=theme.font(8)).pack(
            anchor="w", padx=20, pady=(2, 14))

    # ------------------------------------------------------------------ 动作
    def _agent_message(self, summary: dict, next_level: int, bank_name: str) -> str:
        if summary["due"] >= 1:
            return (f"今天有 {summary['due']} 个单词进入复习窗口，建议先复习再闯关。"
                    f"完成后可继续 {bank_name} 第 {next_level} 关。")
        if summary["streak"] == 0:
            return "还没有开始今天的学习。保持专注 3 分钟，先拿下第 1 关。"
        return (f"连续学习 {summary['streak']} 天，状态不错。建议直接开始 {bank_name} "
                f"第 {next_level} 关，专注度低于 {self.app.user.focus_threshold} 时卡片会自动变暗。")

    def _start_level(self) -> None:
        bank = self.app.user.current_bank
        level = self.app.next_level(bank)
        if not self.app.level_playable(bank, level):
            self.app.toast("该词库的关卡词量不足，请在设置中调整每关词量")
            return
        self.app.show("game", bank=bank, level_no=level, kind="level")

    def _select_bank(self, bank: str) -> None:
        self.app.switch_bank(bank)
        self.app.show("home")
