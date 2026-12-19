"""应用主窗口：页面路由、全局服务与底部导航。"""

from __future__ import annotations

import time
import tkinter as tk
from datetime import date
from typing import Optional

from ..achievements import AchievementEngine
from ..config import APP_NAME, APP_VERSION, BANKS, DEFAULT_LEVEL_WORDS
from ..db import Database
from ..focus.agent import FocusCoachAgent
from ..focus.base import FocusProvider, FocusUnavailable
from ..focus.camera import CameraFocusDetector
from ..focus.eeg import EEGFocusDetector
from ..focus.simulated import SimulatedFocusDetector
from ..scheduler import ReviewScheduler
from ..stats import StatsService
from ..wordbank import WordBank
from . import theme
from .audio import start_bgm as start_background_music, stop_bgm as stop_background_music
from .theme import BG, INK, MUTED, PAPER, ACCENT, LINE

NAV_ITEMS = (
    ("home", "首页"),
    ("levels", "关卡"),
    ("chat", "陪练"),
    ("review", "复习"),
    ("stats", "统计"),
    ("profile", "我的"),
)


class BottomNav(tk.Frame):
    def __init__(self, parent: tk.Widget, on_select) -> None:
        super().__init__(parent, bg=PAPER, height=58,
                         highlightbackground=LINE, highlightthickness=1)
        self.pack_propagate(False)
        self._on_select = on_select
        self._labels: dict[str, tk.Label] = {}
        self._active: Optional[str] = None
        for key, text in NAV_ITEMS:
            holder = tk.Frame(self, bg=PAPER)
            holder.pack(side="left", expand=True, fill="both")
            label = tk.Label(holder, text=text, bg=PAPER, fg=MUTED,
                             font=theme.font(10), pady=18)
            label.pack(fill="both", expand=True)
            label.bind("<Button-1>", lambda _e, k=key: self._select(k))
            holder.bind("<Button-1>", lambda _e, k=key: self._select(k))
            self._labels[key] = label
        self.configure(cursor="")

    def _select(self, key: str) -> None:
        self._on_select(key)

    def set_active(self, key: Optional[str]) -> None:
        self._active = key
        for name, label in self._labels.items():
            if name == key:
                label.configure(fg=ACCENT, font=theme.font(10, "bold"))
            else:
                label.configure(fg=MUTED, font=theme.font(10))


class FocusWordApp(tk.Tk):
    """应用容器。所有页面共享同一套服务对象。"""

    def __init__(self, user_name: str = "学习者") -> None:
        super().__init__()
        self.title(f"{APP_NAME} · {APP_VERSION}")
        self.geometry("440x880")
        self.minsize(440, 700)
        self.configure(bg=BG)

        self.db = Database()
        self.user = self.db.ensure_user(user_name)
        self.db.init_inventory(self.user.id)
        start_background_music(self)
        self.bank = WordBank()
        self.stats = StatsService(self.db)
        self.scheduler = ReviewScheduler()
        self.agent = FocusCoachAgent(self.user.focus_threshold)
        self.achievements = AchievementEngine()
        self.detector: Optional[FocusProvider] = None
        self.current_page = None
        self.page_name = ""
        self._last_notify = 0.0

        self.container = tk.Frame(self, bg=BG)
        self.container.pack(side="top", fill="both", expand=True)
        self.nav = BottomNav(self, self.on_nav)

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.show("home")
        self.after(2500, self._remind_due)

    # ------------------------------------------------------------------ 路由
    def on_nav(self, key: str) -> None:
        if key in ("home", "levels"):
            self.show(key)
        else:
            self.show(key)

    def show(self, name: str, **kwargs) -> None:
        from .pages.achievements import AchievementsPage
        from .pages.chat import ChatPage
        from .pages.game import GamePage
        from .pages.home import HomePage
        from .pages.levels import LevelMapPage
        from .pages.profile import ProfilePage
        from .pages.ranking import RankingPage
        from .pages.review import ReviewPage
        from .pages.settings import SettingsPage
        from .pages.stats import StatsPage

        pages = {
            "home": HomePage, "levels": LevelMapPage, "review": ReviewPage,
            "stats": StatsPage, "profile": ProfilePage, "game": GamePage,
            "achievements": AchievementsPage, "ranking": RankingPage,
            "settings": SettingsPage, "chat": ChatPage,
        }
        if name not in pages:
            raise KeyError(f"未知页面: {name}")
        if self.current_page is not None:
            self.current_page.destroy()
            self.current_page = None
        self.stop_focus()
        page = pages[name](self, self.container, **kwargs)
        page.pack(fill="both", expand=True)
        self.current_page = page
        self.page_name = name
        nav_visible = name in dict(NAV_ITEMS)
        if nav_visible:
            self.nav.pack(side="bottom", fill="x")
            self.nav.set_active(name)
        else:
            self.nav.pack_forget()

    def refresh_user(self) -> None:
        self.user = self.db.get_user(self.user.id)
        self.agent.threshold = self.user.focus_threshold

    # ------------------------------------------------------------------ 专注度
    def create_focus_provider(self, mode: str) -> tuple[FocusProvider, str]:
        """创建并启动专注度数据源；失败时回退到模拟模式。"""
        fallback = ""
        provider: FocusProvider
        if mode == "camera":
            provider = CameraFocusDetector(0)
        elif mode == "eeg":
            provider = EEGFocusDetector()
        else:
            provider = SimulatedFocusDetector()
        try:
            provider.start()
        except FocusUnavailable as exc:
            fallback = str(exc)
            provider = SimulatedFocusDetector()
            provider.start()
        except Exception as exc:      # 设备/驱动异常也不能阻塞进入关卡
            fallback = f"摄像头不可用，已切换模拟模式：{exc}"
            provider = SimulatedFocusDetector()
            provider.start()
        self.detector = provider
        return provider, fallback

    def stop_focus(self) -> None:
        if self.detector is not None:
            try:
                self.detector.stop()
            except Exception:  # 释放设备失败不影响界面
                pass
            self.detector = None

    # ------------------------------------------------------------------ 业务辅助
    def next_level(self, bank: Optional[str] = None) -> int:
        bank = bank or self.user.current_bank
        best = self.db.best_progress(self.user.id).get(bank, 0)
        return max(1, min(50, best + 1))

    def is_level_unlocked(self, bank: str, level_no: int) -> bool:
        if level_no <= 1:
            return True
        best = self.db.best_progress(self.user.id).get(bank, 0)
        return level_no <= best + 1

    def level_playable(self, bank: str, level_no: int) -> bool:
        size = self.user.level_word_count or DEFAULT_LEVEL_WORDS
        available = self.bank.levels_available(bank, size)
        return self.is_level_unlocked(bank, level_no) and level_no <= available

    def switch_bank(self, bank: str) -> None:
        self.db.update_user(self.user.id, current_bank=bank)
        self.refresh_user()

    # ------------------------------------------------------------------ 通知
    def _remind_due(self) -> None:
        if not self.winfo_exists():
            return
        try:
            due = self.db.due_count(self.user.id)
        except Exception:
            return
        if due > 0 and time.time() - self._last_notify > 1800:
            self._last_notify = time.time()
            text = f"复习提醒：{due} 个单词已到期，记得今天复习"
            self.toast(text, 3600)
            self.desktop_notify(text)
            if self.user.sound:
                self.bell()
        self.after(60000, self._remind_due)

    def desktop_notify(self, text: str, duration: int = 5000) -> None:
        """桌面右下角通知浮窗（不依赖第三方库，可视为系统通知栏的轻量实现）。"""
        try:
            win = tk.Toplevel(self)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            width, height = 330, 76
            x = win.winfo_screenwidth() - width - 24
            y = win.winfo_screenheight() - height - 88
            win.geometry(f"{width}x{height}+{x}+{y}")
            win.configure(bg=INK)
            tk.Label(win, text=f"{APP_NAME} · 复习提醒", bg=INK, fg="#CFE3DA",
                     font=theme.font(9, "bold"), anchor="w").pack(
                fill="x", padx=14, pady=(10, 0))
            tk.Label(win, text=text, bg=INK, fg="#FFFFFF", font=theme.font(9),
                     anchor="w", wraplength=300, justify="left").pack(
                fill="x", padx=14, pady=(2, 10))
            win.bind("<Button-1>", lambda _e: (win.destroy(), self.lift()))
            win.after(duration, lambda: win.winfo_exists() and win.destroy())
        except tk.TclError:
            pass

    def toast(self, text: str, duration: int = 2200) -> None:
        """在窗口底部弹出一条轻量提示（系统通知栏的替代实现）。"""
        if not self.winfo_exists():
            return
        existing = getattr(self, "_toast", None)
        if existing is not None:
            try:
                existing.destroy()
            except tk.TclError:
                pass
        label = tk.Label(self.container, text=text, bg=INK, fg="#FFFFFF",
                         font=theme.font(10), padx=16, pady=10, wraplength=340,
                         justify="left")
        label.place(relx=0.5, rely=0.965, anchor="s")
        self._toast = label
        self.after(duration, lambda: label.winfo_exists() and label.destroy())

    def _on_close(self) -> None:
        self.stop_focus()
        stop_background_music()
        try:
            self.db.close()
        finally:
            self.destroy()


def main() -> None:
    app = FocusWordApp()
    app.mainloop()


if __name__ == "__main__":
    main()
