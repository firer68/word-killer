"""开发用界面冒烟测试：自动走一遍主要页面并截图。"""

from __future__ import annotations

import ctypes
import sys
import time
import traceback
from pathlib import Path

from PIL import ImageGrab

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:  # 让截图坐标与物理像素一致
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

from wordfocus.ui.app import FocusWordApp  # noqa: E402


def pump(app: FocusWordApp, seconds: float) -> None:
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.02)

SHOTS = Path("build_cache/screens")
SHOTS.mkdir(parents=True, exist_ok=True)


def shot(app: FocusWordApp, name: str) -> None:
    import ctypes
    from ctypes import wintypes

    for _ in range(3):
        app.update()
        time.sleep(0.15)
    hwnd = int(app.wm_frame(), 16)
    rect = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    image = ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom))
    image.save(SHOTS / f"{name}.png")
    print("saved", name, image.size)


def main() -> None:
    app = FocusWordApp(user_name="演示员")
    app.db.update_user(app.user.id, focus_mode="simulated", focus_threshold=70)
    app.refresh_user()
    app.attributes("-topmost", True)   # 截图时保持窗口可见；后创建的特效窗口仍在其上方
    pump(app, 0.8)
    shot(app, "01_home")

    app.show("levels")
    shot(app, "02_levels")

    app.show("game", bank="cet4", level_no=1, kind="level")
    page = app.current_page
    pump(app, 0.45)
    shot(app, "03_intro")
    page.provider.set_manual(88)
    pump(app, 1.8)
    shot(app, "03_game_memorize")

    page._flip_card()
    pump(app, 0.9)
    shot(app, "04_game_revealed")

    page._next_memorize()
    for _ in range(4):
        pump(app, 0.3)
        page._flip_card()
        pump(app, 0.7)
        page._next_memorize()
    pump(app, 0.5)
    shot(app, "05_game_quiz")
    print("phase after memorize:", page.session.phase,
          "question:", page.session.question.word.word if page.session.question else None)

    # 答错一题，查看反馈样式
    if page.session.question is not None:
        wrong = (page.session.question.correct_index + 1) % len(page.session.question.options)
        page._choose(wrong)
        pump(app, 0.4)
        shot(app, "06_game_feedback")
        page._continue()
        pump(app, 0.2)
        # 答对一题，截取攻击特效（等特效完整播放后再继续）
        if page.session.phase == "quiz" and page.session.question is not None:
            page._choose(page.session.question.correct_index)
            pump(app, 0.32)
            shot(app, "06b_battle")
            pump(app, 1.0)
            page._continue()

    # 其余流程自动完成（记忆阶段翻卡、测试阶段答对）
    guard = 0
    while (page.session.phase not in ("result", "failed")
           and guard < 300):
        guard += 1
        if page.session.phase == "memorize":
            page._flip_card()
            pump(app, 0.55)
            page._next_memorize()
            pump(app, 0.08)
        elif page.session.phase == "quiz" and page.session.question is not None:
            page._choose(page.session.question.correct_index)
            pump(app, 1.15)          # 等待本次攻击特效完整播放
            if page.session.phase == "failed":
                break
            page._continue()
            pump(app, 0.05)
        else:
            break
    pump(app, 1.8)
    shot(app, "07b_outro")
    pump(app, 1.6)
    shot(app, "07_game_result")

    app.show("stats")
    shot(app, "08_stats")

    app.show("achievements")
    shot(app, "09_achievements")

    app.show("profile")
    shot(app, "10_profile")

    app.show("settings")
    shot(app, "11_settings")

    app.show("review")
    shot(app, "12_review")

    app.show("ranking", scope="global")
    shot(app, "13_ranking")

    print("done")
    app.after(200, app._on_close)
    app.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
