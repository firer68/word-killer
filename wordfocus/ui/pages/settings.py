"""设置：专注模式、阈值、词量、导出、智能体日志与数据重置。"""

from __future__ import annotations

import os
import tkinter as tk
from datetime import datetime
from tkinter import messagebox

from ...config import APP_NAME, APP_VERSION, DATA_DIR
from .. import theme
from ..audio import set_bgm_enabled
from ..base import BasePage
from ..theme import ACCENT, BG, DANGER, INK, LINE, MUTED, PAPER, SOFT
from ..widgets import CanvasButton, ScrollFrame


MODES = (
    ("camera", "摄像头模式", "前置摄像头检测人脸朝向与眨眼频率"),
    ("eeg", "脑电模式", "读取 α/β/θ 频段功率计算专注指数（支持外部数据桥接）"),
    ("simulated", "模拟模式", "无设备时使用，可手动拖动专注度，便于课堂演示"),
)


class SettingsPage(BasePage):
    def build(self) -> None:
        self.header("设置", "所有修改立即保存", back="profile")
        user = self.app.user
        scroll = ScrollFrame(self, height=740)
        scroll.pack(fill="both", expand=True, padx=20, pady=(2, 10))
        body = scroll.inner

        # ------------------------------------------------------------ 专注模式
        self._title(body, "专注度检测方式")
        box = tk.Frame(body, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        box.pack(fill="x", pady=(0, 4))
        for idx, (mode, name, desc) in enumerate(MODES):
            selected = user.focus_mode == mode
            row = tk.Frame(box, bg=PAPER, cursor="hand2")
            row.pack(fill="x", padx=14, pady=8)
            dot = tk.Canvas(row, width=16, height=16, bg=PAPER,
                            highlightthickness=0, bd=0)
            dot.pack(side="left")
            dot.create_oval(2, 2, 14, 14, outline=ACCENT if selected else "#C4BFB4",
                            width=2)
            if selected:
                dot.create_oval(5, 5, 11, 11, fill=ACCENT, outline=ACCENT)
            text_box = tk.Frame(row, bg=PAPER)
            text_box.pack(side="left", padx=10)
            tk.Label(text_box, text=name, bg=PAPER, fg=INK,
                     font=theme.font(11, "bold")).pack(anchor="w")
            tk.Label(text_box, text=desc, bg=PAPER, fg=MUTED, font=theme.font(9),
                     wraplength=300, justify="left").pack(anchor="w")
            for widget in (row, dot, text_box) + tuple(text_box.winfo_children()):
                widget.bind("<Button-1>", lambda _e, m=mode: self._set_mode(m))
            if idx < len(MODES) - 1:
                tk.Frame(box, bg=LINE, height=1).pack(fill="x", padx=14)

        # ------------------------------------------------------------ 阈值
        self._title(body, f"专注度门槛：{user.focus_threshold}")
        tbox = tk.Frame(body, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        tbox.pack(fill="x", pady=(0, 4))
        self.threshold_label = tk.Label(
            tbox, text=f"当前 {user.focus_threshold} 分 · 高于该值才能翻卡/作答",
            bg=PAPER, fg=MUTED, font=theme.font(9))
        self.threshold_label.pack(anchor="w", padx=14, pady=(8, 0))
        scale = tk.Scale(tbox, from_=50, to=90, orient="horizontal",
                         bg=PAPER, fg=INK, troughcolor="#E4E0D6",
                         highlightthickness=0, bd=0, sliderlength=18,
                         font=theme.font(8), command=self._on_threshold_move)
        scale.set(user.focus_threshold)
        scale.pack(fill="x", padx=10, pady=(0, 8))
        scale.bind("<ButtonRelease-1>", lambda _e: self._save_threshold(scale.get()))
        self.threshold_scale = scale

        # ------------------------------------------------------------ 每关词量
        self._title(body, "每关词量")
        size_box = tk.Frame(body, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        size_box.pack(fill="x", pady=(0, 4))
        tk.Label(size_box, text="设计内容为每关 20 词，课程设计要求为每关 50 词",
                 bg=PAPER, fg=MUTED, font=theme.font(9)).pack(
            anchor="w", padx=14, pady=(10, 2))
        row = tk.Frame(size_box, bg=PAPER)
        row.pack(fill="x", padx=14, pady=(0, 10))
        for value in (50, 20):
            selected = user.level_word_count == value
            btn = tk.Label(row, text=f"{value} 词", bg=SOFT if selected else "#EFECE4",
                           fg=ACCENT if selected else INK,
                           font=theme.font(9, "bold" if selected else "normal"),
                           padx=10, pady=4, cursor="hand2")
            btn.pack(side="left", padx=(0, 6))
            btn.bind("<Button-1>", lambda _e, v=value: self._set_size(v))

        # ------------------------------------------------------------ 其它
        self._title(body, "提醒与数据")
        misc = tk.Frame(body, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        misc.pack(fill="x", pady=(0, 4))
        sound = tk.BooleanVar(value=user.sound)
        tk.Checkbutton(misc, text="开启提示音（复习提醒）", variable=sound, bg=PAPER,
                       fg=INK, font=theme.font(10), activebackground=PAPER,
                       highlightthickness=0, command=lambda: self._set_sound(sound.get())
                       ).pack(anchor="w", padx=12, pady=(8, 2))
        CanvasButton(misc, "发送一条复习提醒", self._test_notify, width=180, height=32,
                     radius=10, font_size=10, bg=PAPER, fill=SOFT,
                     fg=ACCENT).pack(anchor="w", padx=12, pady=4)
        CanvasButton(misc, "导出学习数据 CSV", self._export, width=180, height=32,
                     radius=10, font_size=10, bg=PAPER, fill=SOFT,
                     fg=ACCENT).pack(anchor="w", padx=12, pady=4)
        CanvasButton(misc, "打开数据目录", self._open_dir, width=180, height=32,
                     radius=10, font_size=10, bg=PAPER, fill=SOFT,
                     fg=ACCENT).pack(anchor="w", padx=12, pady=(4, 12))

        # ------------------------------------------------------------ 智能体日志
        self._title(body, "智能体决策日志（最近 8 条）")
        logs = tk.Frame(body, bg=PAPER, highlightbackground=LINE, highlightthickness=1)
        logs.pack(fill="x", pady=(0, 4))
        rows = self.app.db.agent_logs(user.id, 8)
        if not rows:
            tk.Label(logs, text="暂无记录，进入闯关后智能体会记录每次决策。",
                     bg=PAPER, fg=MUTED, font=theme.font(9)).pack(
                anchor="w", padx=12, pady=10)
        for row_data in rows:
            line = tk.Frame(logs, bg=PAPER)
            line.pack(fill="x", padx=12, pady=3)
            tk.Label(line, text=row_data["ts"][11:19], bg=PAPER, fg=MUTED,
                     font=theme.font(8)).pack(side="left")
            tk.Label(line, text=row_data["rule"], bg=PAPER, fg=ACCENT,
                     font=theme.font(8, "bold")).pack(side="left", padx=6)
            tk.Label(line, text=row_data["message"], bg=PAPER, fg=INK,
                     font=theme.font(8), wraplength=270, justify="left").pack(
                side="left")
        tk.Frame(logs, bg=PAPER, height=6).pack()

        # ------------------------------------------------------------ 危险操作
        CanvasButton(body, "重置本机学习数据", self._reset, width=190, height=36,
                     radius=10, font_size=10, bg=BG, fill="#F3E3E0",
                     fg=DANGER).pack(anchor="w", pady=(8, 10))
        tk.Label(body, text=f"{APP_NAME} v{APP_VERSION} · 数据目录 {DATA_DIR}",
                 bg=BG, fg=MUTED, font=theme.font(8), wraplength=380,
                 justify="left").pack(anchor="w", pady=(0, 16))

    # ------------------------------------------------------------------ 辅助
    def _title(self, parent: tk.Widget, text: str) -> None:
        tk.Label(parent, text=text, bg=BG, fg=INK,
                 font=theme.font(12, "bold")).pack(anchor="w", pady=(12, 6))

    def _set_mode(self, mode: str) -> None:
        self.app.db.update_user(self.app.user.id, focus_mode=mode)
        self.app.refresh_user()
        name = dict((m, n) for m, n, _ in MODES)[mode]
        self.app.toast(f"已切换为{name}，下次进入闯关生效")
        self.app.show("settings")

    def _on_threshold_move(self, value) -> None:
        self.threshold_label.configure(text=f"当前 {int(float(value))} 分 · "
                                            "高于该值才能翻卡/作答")

    def _save_threshold(self, value) -> None:
        threshold = int(float(value))
        self.app.db.update_user(self.app.user.id, focus_threshold=threshold)
        self.app.refresh_user()
        self.app.toast(f"专注度门槛已设为 {threshold}")

    def _set_size(self, value: int) -> None:
        self.app.db.update_user(self.app.user.id, level_word_count=value)
        self.app.refresh_user()
        self.app.toast(f"每关词量已设为 {value}")
        self.app.show("settings")

    def _set_sound(self, value: bool) -> None:
        self.app.db.update_user(self.app.user.id, sound=bool(value))
        self.app.refresh_user()
        set_bgm_enabled(self.app, bool(value))

    def _test_notify(self) -> None:
        due = self.app.db.due_count(self.app.user.id)
        self.app.toast(f"复习提醒：{due} 个单词已到期（通知浮窗）", 3000)
        self.app.desktop_notify(f"复习提醒：{due} 个单词已到期，记得今天复习")
        if self.app.user.sound:
            self.app.bell()

    def _export(self) -> None:
        name = f"focusword_{datetime.now():%Y%m%d_%H%M}.csv"
        path = self.app.db.export_csv(self.app.user.id, DATA_DIR / "export" / name)
        self.app.toast(f"已导出：{path}", 3200)

    def _open_dir(self) -> None:
        try:
            os.startfile(str(DATA_DIR))  # noqa: S606
        except Exception as exc:  # pragma: no cover
            self.app.toast(f"无法打开目录：{exc}")

    def _reset(self) -> None:
        if not messagebox.askyesno("重置数据", "将清空所有关卡进度、记忆卡与统计，确定吗？"):
            return
        self.app.db.reset_user(self.app.user.id)
        self.app.refresh_user()
        self.app.toast("已重置学习数据")
        self.app.show("home")
