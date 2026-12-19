"""单词陪练：本地规则型聊天智能体，离线可查词、出题、造句、看学习建议。"""

from __future__ import annotations

import tkinter as tk

from ...chatbot import ChatBot
from ...config import BANKS
from .. import theme
from ..base import BasePage
from ..theme import ACCENT, BG, DIM, INK, LINE, MUTED, PAPER, SOFT
from ..widgets import CanvasButton, Chip, ScrollFrame

# (显示文字, 实际发送指令)
QUICK = (
    ("考我", "考我"),
    ("造句", "造句 abandon"),
    ("建议", "学习建议"),
    ("帮助", "帮助"),
)


class ChatPage(BasePage):
    def build(self) -> None:
        self.bot = ChatBot(self.app.bank, self._context)

        head = self.header("单词陪练", "规则型智能体 · 离线可用", back="home")
        # 关闭底部所有按钮 hover 手型残留
        head.configure(cursor="")

        # 快捷指令
        quick = tk.Frame(self, bg=BG)
        quick.pack(fill="x", padx=20, pady=(2, 8))
        tk.Label(quick, text="试试：", bg=BG, fg=MUTED,
                 font=theme.font(9)).pack(side="left", padx=(0, 6))
        for label, command in QUICK:
            chip = Chip(quick, label, bg=SOFT, fg=ACCENT, size=9, padx=8, pady=3)
            chip.pack(side="left", padx=(0, 6))
            chip.configure(cursor="hand2")
            chip.bind("<Button-1>", lambda _e, t=command: self._send(t))

        # 输入区：必须先 pack 到底部占住位置，否则会被 expand 的滚动区挤出可视区
        bar = tk.Frame(self, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        bar.pack(fill="x", side="bottom", padx=16, pady=(6, 16))
        row = tk.Frame(bar, bg=PAPER)
        row.pack(fill="x", padx=8, pady=8)
        send = tk.Label(row, text="发送", bg=ACCENT, fg="#FFFFFF",
                        font=theme.font(10, "bold"), padx=14, pady=6, cursor="hand2")
        send.pack(side="right")
        send.bind("<Button-1>", lambda _e: self._on_send())
        send.bind("<Enter>", lambda _e: send.configure(bg=theme.ACCENT_DARK))
        send.bind("<Leave>", lambda _e: send.configure(bg=ACCENT))
        self.entry = tk.Entry(row, bg=PAPER, fg=INK, font=theme.font(11),
                              bd=0, highlightthickness=0, insertbackground=ACCENT)
        self.entry.pack(side="left", fill="x", expand=True, padx=(4, 8))
        self.entry.bind("<Return>", lambda _e: self._on_send())

        # 聊天记录区：填充输入区上方的剩余空间
        self.scroll = ScrollFrame(self, height=560)
        self.scroll.pack(fill="both", expand=True)
        self.thread = self.scroll.inner
        self.thread.configure(padx=4, pady=6)

        self._greet()

    # ------------------------------------------------------------------ 上下文
    def _context(self) -> dict:
        user = self.app.user
        return {
            "summary": self.app.stats.summary(user.id),
            "bank": user.current_bank,
            "next_level": self.app.next_level(user.current_bank),
        }

    # ------------------------------------------------------------------ 渲染
    def _bubble(self, text: str, mine: bool = False, action: str = "",
                action_label: str = "") -> None:
        row = tk.Frame(self.thread, bg=BG)
        row.pack(fill="x", pady=5, padx=(0 if mine else 6, 6 if mine else 0))

        bubble = tk.Frame(row, bg=ACCENT if mine else PAPER,
                          highlightbackground=(ACCENT if mine else LINE),
                          highlightthickness=1)
        bubble.pack(side="right" if mine else "left", anchor="e" if mine else "w")
        tk.Label(bubble, text=text, bg=ACCENT if mine else PAPER,
                 fg="#FFFFFF" if mine else INK, font=theme.font(10),
                 wraplength=286, justify="left", anchor="w").pack(
            padx=12, pady=9)

        if action and action_label:
            link = tk.Label(bubble, text=action_label + " →", bg=PAPER, fg=ACCENT,
                            font=theme.font(10, "bold"), cursor="hand2")
            link.pack(padx=12, pady=(0, 10), anchor="w")
            link.bind("<Button-1>", lambda _e, a=action: self._jump(a))

        self.after(60, self._scroll_bottom)

    def _scroll_bottom(self) -> None:
        if self.scroll.winfo_exists():
            self.scroll.canvas.yview_moveto(1.0)

    def _greet(self) -> None:
        bank = BANKS.get(self.app.user.current_bank, {}).get("name", "当前词库")
        self._bubble(f"你好！我是你的单词陪练。\n"
                     f"当前词库：{bank}，我完全离线运行。\n"
                     "输入「考我」开始，或直接发一个英文单词查意思。")

    # ------------------------------------------------------------------ 交互
    def _on_send(self) -> None:
        self._send(self.entry.get())

    def _send(self, text: str) -> None:
        text = (text or "").strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self._bubble(text, mine=True)
        reply = self.bot.reply(text)
        self.after(220, lambda: self._bubble(
            reply.text, action=reply.action, action_label=reply.action_label))

    def _jump(self, action: str) -> None:
        if action == "review":
            self.app.show("review")
        elif action == "level":
            bank = self.app.user.current_bank
            level = self.app.next_level(bank)
            if self.app.level_playable(bank, level):
                self.app.show("game", bank=bank, level_no=level, kind="level")
            else:
                self.app.toast("该词库关卡词量不足，请在设置中调整每关词量")
