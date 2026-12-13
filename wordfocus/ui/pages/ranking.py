"""排行榜：好友榜与全局榜（离线演示数据）。"""

from __future__ import annotations

import tkinter as tk

from .. import theme
from ..base import BasePage
from ..theme import ACCENT, BG, INK, LINE, MUTED, PAPER, SOFT
from ..widgets import Chip, ScrollFrame


class RankingPage(BasePage):
    def build(self) -> None:
        self.scope = self.options.get("scope", "friend")
        self.header("排行榜", "按本周获得的分数排序", back="profile")

        tabs = tk.Frame(self, bg=BG)
        tabs.pack(fill="x", padx=20, pady=(2, 8))
        self._tab_buttons = {}
        for key, text in (("friend", "好友榜"), ("global", "全局榜")):
            selected = key == self.scope
            label = tk.Label(tabs, text=text, bg=SOFT if selected else PAPER,
                             fg=ACCENT if selected else INK,
                             font=theme.font(11, "bold" if selected else "normal"),
                             highlightbackground=LINE, highlightthickness=1,
                             padx=18, pady=8, cursor="hand2")
            label.pack(side="left", padx=(0, 8))
            label.bind("<Button-1>", lambda _e, k=key: self._switch(k))
            self._tab_buttons[key] = label

        me_score = self.app.db.weekly_score(self.app.user.id)
        entries = self.app.db.leaderboard(self.scope, self.app.user.name, me_score)
        my_rank = next((i + 1 for i, e in enumerate(entries) if e.is_me), len(entries))

        mine = tk.Frame(self, bg=SOFT)
        mine.pack(fill="x", padx=20, pady=(0, 8))
        tk.Label(mine, text=f"我的本周排名  第 {my_rank} 名 · {me_score} 分", bg=SOFT,
                 fg=theme.ACCENT_DARK, font=theme.font(10, "bold")).pack(
            anchor="w", padx=14, pady=10)

        scroll = ScrollFrame(self, height=560)
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 6))
        body = scroll.inner
        for idx, entry in enumerate(entries, start=1):
            row = tk.Frame(body, bg=SOFT if entry.is_me else PAPER,
                           highlightbackground=LINE, highlightthickness=1)
            row.pack(fill="x", pady=3)
            rank_box = tk.Frame(row, bg=SOFT if entry.is_me else PAPER, width=44)
            rank_box.pack(side="left")
            rank_box.pack_propagate(False)
            color = theme.GOLD if idx <= 3 else MUTED
            tk.Label(rank_box, text=str(idx), bg=SOFT if entry.is_me else PAPER,
                     fg=color, font=theme.font(13, "bold")).pack(pady=12)

            avatar_bg = ACCENT if entry.is_me else "#EDE9DF"
            avatar = tk.Canvas(row, width=34, height=34,
                               bg=SOFT if entry.is_me else PAPER,
                               highlightthickness=0, bd=0)
            avatar.pack(side="left", pady=8)
            avatar.create_oval(1, 1, 33, 33, fill=avatar_bg, outline=avatar_bg)
            avatar.create_text(17, 17, text=entry.avatar,
                               fill="#FFFFFF" if entry.is_me else "#6F6A5F",
                               font=theme.font(12, "bold"))
            tk.Label(row, text=entry.name + ("（我）" if entry.is_me else ""),
                     bg=SOFT if entry.is_me else PAPER, fg=INK,
                     font=theme.font(11, "bold" if entry.is_me else "normal")).pack(
                side="left", padx=10)
            tk.Label(row, text=f"{entry.score} 分", bg=SOFT if entry.is_me else PAPER,
                     fg=ACCENT if entry.is_me else MUTED,
                     font=theme.font(11, "bold")).pack(side="right", padx=12)

        tk.Label(self, text="说明：当前为离线演示榜单，接入服务器后可切换为真实好友/全局数据。",
                 bg=BG, fg=MUTED, font=theme.font(8), wraplength=380,
                 justify="left").pack(anchor="w", padx=20, pady=(0, 12))

    def _switch(self, scope: str) -> None:
        self.app.show("ranking", scope=scope)
