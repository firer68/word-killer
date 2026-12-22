"""聊天陪练页冒烟测试：打开页面、模拟发消息、截图。"""

from __future__ import annotations

import ctypes
import sys
import time
import traceback
from pathlib import Path

from PIL import ImageGrab

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

from wordfocus.ui.app import FocusWordApp  # noqa: E402

SHOTS = Path("build_cache/screens")
SHOTS.mkdir(parents=True, exist_ok=True)


def pump(app, seconds: float) -> None:
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def shot(app, name: str) -> None:
    from ctypes import wintypes
    for _ in range(3):
        app.update()
        time.sleep(0.15)
    hwnd = int(app.wm_frame(), 16)
    rect = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    img = ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom))
    img.save(SHOTS / f"{name}.png")
    print("saved", name, img.size)


def main() -> None:
    app = FocusWordApp(user_name="演示员")
    app.attributes("-topmost", True)
    pump(app, 4.0)      # 等启动时的复习提醒浮层消失，截图更干净
    app.show("chat")
    pump(app, 0.5)
    shot(app, "20_chat_init")

    page = app.current_page
    # 查词
    page._send("abandon")
    pump(app, 0.8)
    # 出题
    page._send("考我")
    pump(app, 0.8)
    shot(app, "21_chat_quiz")
    # 学习建议（带快捷跳转）
    page._send("跳过")
    pump(app, 0.5)
    page._send("学习建议")
    pump(app, 0.8)
    shot(app, "22_chat_advice")
    print("bubbles:", len(page.thread.winfo_children()))
    print("done")
    app.after(200, app._on_close)
    app.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
