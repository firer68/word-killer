"""我的：档案、道具商店、成就与排行入口。"""

from __future__ import annotations

import tkinter as tk

from ...config import APP_NAME, APP_VERSION, ITEMS
from .. import theme
from ..base import BasePage
from ..theme import ACCENT, BG, INK, LINE, MUTED, PAPER, SOFT
from ..widgets import CanvasButton, Chip, ScrollFrame


class ProfilePage(BasePage):
    def build(self) -> None:
        user = self.app.user
        summary = self.app.stats.summary(user.id)
        level = 1 + summary["cleared"] // 5
        inventory = self.app.db.inventory(user.id)

        self.header("我的", "所有学习记录保存在本机")

        card = tk.Frame(self, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        card.pack(fill="x", padx=20, pady=(2, 10))
        top = tk.Frame(card, bg=PAPER)
        top.pack(fill="x", padx=16, pady=(14, 4))
        avatar = tk.Canvas(top, width=54, height=54, bg=PAPER,
                           highlightthickness=0, bd=0)
        avatar.pack(side="left")
        avatar.create_oval(2, 2, 52, 52, fill=ACCENT, outline=ACCENT)
        avatar.create_text(27, 27, text=user.name[0] if user.name else "学",
                           fill="#FFFFFF", font=theme.font(20, "bold"))
        info = tk.Frame(top, bg=PAPER)
        info.pack(side="left", padx=12)
        tk.Label(info, text=user.name, bg=PAPER, fg=INK,
                 font=theme.font(16, "bold")).pack(anchor="w")
        tk.Label(info, text=f"Lv.{level} · 专注学习者", bg=PAPER, fg=MUTED,
                 font=theme.font(9)).pack(anchor="w")

        chips = tk.Frame(card, bg=PAPER)
        chips.pack(fill="x", padx=16, pady=(4, 12))
        Chip(chips, f"连续 {user.streak_days} 天", bg=SOFT, fg=ACCENT).pack(side="left", padx=(0, 6))
        Chip(chips, f"金币 {user.coins}", bg="#F3EEE2", fg=theme.GOLD).pack(side="left", padx=6)
        Chip(chips, f"累计 {summary['total_seconds'] // 60} 分钟", bg="#EFECE5",
             fg=MUTED).pack(side="left", padx=6)

        # ------------------------------------------------------------ 道具商店
        shop_head = tk.Frame(self, bg=BG)
        shop_head.pack(fill="x", padx=20, pady=(4, 4))
        tk.Label(shop_head, text="道具商店", bg=BG, fg=INK,
                 font=theme.font(13, "bold")).pack(side="left")
        tk.Label(shop_head, text=f"可用金币 {user.coins}", bg=BG, fg=MUTED,
                 font=theme.font(9)).pack(side="right")

        shop = tk.Frame(self, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        shop.pack(fill="x", padx=20)
        for item, (name, desc, price, _initial) in ITEMS.items():
            row = tk.Frame(shop, bg=PAPER)
            row.pack(fill="x", padx=14, pady=8)
            text_box = tk.Frame(row, bg=PAPER)
            text_box.pack(side="left", fill="x", expand=True)
            tk.Label(text_box, text=f"{name} × {inventory.get(item, 0)}", bg=PAPER,
                     fg=INK, font=theme.font(11, "bold")).pack(anchor="w")
            tk.Label(text_box, text=desc, bg=PAPER, fg=MUTED,
                     font=theme.font(9)).pack(anchor="w")
            CanvasButton(row, f"{price} 金币", lambda i=item: self._buy(i),
                         width=96, height=34, radius=10, font_size=10,
                         bg=PAPER, fill=SOFT if user.coins >= price else "#EFECE4",
                         fg=ACCENT if user.coins >= price else "#A39E92").pack(side="right")

        # ------------------------------------------------------------ 入口
        links = tk.Frame(self, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        links.pack(fill="x", padx=20, pady=(14, 10))
        entries = [
            ("成就徽章", f"{self.app.db.unlocked_achievements(user.id)}/10 已解锁",
             lambda: self.app.show("achievements")),
            ("排行榜", "看看好友和全局排名", lambda: self.app.show("ranking")),
            ("设置", "专注模式、阈值、导出与重置", lambda: self.app.show("settings")),
        ]
        for idx, (title, hint, action) in enumerate(entries):
            row = tk.Frame(links, bg=PAPER, cursor="hand2")
            row.pack(fill="x", padx=14, pady=8)
            tk.Label(row, text=title, bg=PAPER, fg=INK,
                     font=theme.font(11, "bold")).pack(side="left")
            tk.Label(row, text=hint, bg=PAPER, fg=MUTED,
                     font=theme.font(9)).pack(side="left", padx=10)
            tk.Label(row, text="›", bg=PAPER, fg=MUTED,
                     font=theme.font(16)).pack(side="right")
            for widget in (row,) + tuple(row.winfo_children()):
                widget.bind("<Button-1>", lambda _e, a=action: a())
            if idx < len(entries) - 1:
                tk.Frame(links, bg=LINE, height=1).pack(fill="x", padx=14)

        # ------------------------------------------------------------ 账号
        account = tk.Frame(self, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        account.pack(fill="x", padx=20, pady=(0, 10))
        tk.Label(account, text="账号与同步", bg=PAPER, fg=INK,
                 font=theme.font(11, "bold")).pack(anchor="w", padx=14, pady=(10, 0))
        tk.Label(account, text="当前为本地账号，进度写入 SQLite；登录后可扩展到云端同步。",
                 bg=PAPER, fg=MUTED, font=theme.font(9), wraplength=360,
                 justify="left").pack(anchor="w", padx=14, pady=(2, 6))
        CanvasButton(account, "模拟云端同步", self._sync, width=170, height=34,
                     radius=10, font_size=10, bg=PAPER, fill=SOFT,
                     fg=ACCENT).pack(anchor="w", padx=14, pady=(0, 12))

        tk.Label(self, text=f"{APP_NAME} v{APP_VERSION} · 词库来源 ECDICT · 无第三方运行时依赖",
                 bg=BG, fg=MUTED, font=theme.font(8)).pack(pady=(2, 10))

    # ------------------------------------------------------------------ 动作
    def _buy(self, item: str) -> None:
        _, _, price, _ = ITEMS[item]
        if self.app.user.coins < price:
            self.app.toast("金币不足，完成闯关可以获得金币")
            return
        self.app.db.update_user(self.app.user.id, coins=self.app.user.coins - price)
        count = self.app.db.inventory(self.app.user.id).get(item, 0) + 1
        self.app.db.set_item_count(self.app.user.id, item, count)
        self.app.refresh_user()
        self.app.toast(f"已购买{ITEMS[item][0]}，当前拥有 {count} 个")
        self.app.show("profile")

    def _sync(self) -> None:
        self.app.toast("进度已同步（本地模拟，接入服务器后可升级为真实云端同步）", 2600)
