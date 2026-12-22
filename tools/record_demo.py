"""自动录制 3 分钟演示视频（无解说，带字幕与背景音乐）。

流程：创建应用 → 按时间轴自动操作 → 逐帧截取窗口 → 合成 1920×1080 画面
→ 写入 build_cache/demo_raw.mp4。音频由 ffmpeg 在 tools/mux_demo.py 中合成。
"""

from __future__ import annotations

import ctypes
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageGrab

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

from wordfocus.ui.app import FocusWordApp  # noqa: E402
from wordfocus.ui.widgets import ScrollFrame  # noqa: E402

W, H = 1920, 1080
FPS = 12
DURATION = 180
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build_cache" / "demo_raw.mp4"

BG = (247, 245, 239)
INK = (32, 32, 30)
MUTED = (112, 108, 98)
ACCENT = (46, 107, 94)
LINE = (214, 208, 195)

FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_B if bold else FONT, size)


F_TAG = font(26, True)
F_TITLE = font(52, True)
F_BODY = font(29)
F_SMALL = font(21)
F_COVER = font(64, True)
F_COVER_SUB = font(30)
F_COVER_INFO = font(26)


def wrap(text: str, fnt, width: int) -> list[str]:
    lines, current = [], ""
    for ch in text:
        trial = current + ch
        if fnt.getlength(trial) <= width:
            current = trial
        else:
            lines.append(current)
            current = ch
    if current:
        lines.append(current)
    return lines


SEGMENTS = [
    dict(start=0, end=10, kind="cover", title="基于专注度的单词记忆闯关游戏",
         subtitle="FocusWord · 《软件工程》课程设计",
         info=["史泽生  202500601007 ｜ 陈子豪", "指导教师：张金勇 ｜ 物联网一班"]),
    dict(start=10, end=22, title="首页概览",
         lines=["今日学习数据与连续打卡", "专注教练根据状态给出建议",
                "7 个词库 · 11 380 词条 · 每个词库 50 关"]),
    dict(start=22, end=32, title="演示设置",
         lines=["专注度检测切换为模拟模式，课堂演示更稳定",
                "门槛 70：达标才能翻卡与作答", "提示音开关同时控制音效与背景音乐"]),
    dict(start=32, end=38, title="关卡地图",
         lines=["7 个词库 × 50 关，按词频与难度递进", "通关星级与解锁状态实时显示"]),
    dict(start=38, end=54, title="专注才能翻卡",
         lines=["右侧实时显示专注度与智能体 R1 决策",
                "专注度 ≥70 卡片解锁，低于阈值变暗锁定",
                "每 5 词一组：先记忆，再立即四测"]),
    dict(start=54, end=64, title="R1：分心拦截",
         lines=["专注度掉到 50，卡片变暗并锁定",
                "强行点击扣除一颗心，3 秒冷却避免连扣"]),
    dict(start=64, end=78, title="R2：休息干预",
         lines=["连续低专注 12 秒，智能体自动触发休息",
                "20 秒深呼吸倒计时，也可以跳过继续"]),
    dict(start=78, end=94, title="答题与攻击特效",
         lines=["四选一答题，答对触发人物攻击动画与音效",
                "连击与专注加成共同计分", "答错扣心，错词重新入队"]),
    dict(start=94, end=108, title="错题与道具",
         lines=["提示、跳过、复活三种道具，金币可购买",
                "生命耗尽进入失败结算，每关可复活一次",
                "失败与中途退出也会写入学习统计"]),
    dict(start=108, end=140, title="离线单词陪练",
         lines=["查词、考我、造句、学习建议四类意图",
                "完全本地运行，断网也能使用", "建议回复可直接跳转复习或闯关"]),
    dict(start=140, end=158, title="数据闭环",
         lines=["正确率、专注度趋势与每日时长可视化",
                "艾宾浩斯 1/2/4/7/15/30 天复习调度",
                "成就、金币与连续打卡形成长期激励"]),
    dict(start=158, end=170, title="智能体可解释",
         lines=["设置页可查看最近 8 条智能体决策日志",
                "每条包含规则、原因与当时的专注度", "提示音开关即时启停音效与背景音乐"]),
    dict(start=170, end=180, kind="cover", title="谢谢观看",
         subtitle="完整源码与安装包：github.com/firer68/word-killer",
         info=["史泽生 202500601007 ｜ 陈子豪", "指导教师：张金勇"]),
]


def build_panel(seg: dict) -> Image.Image:
    panel = Image.new("RGB", (1180, 900), BG)
    d = ImageDraw.Draw(panel)
    if seg.get("kind") == "cover":
        return panel
    idx = SEGMENTS.index(seg)
    d.text((0, 0), f"{idx:02d} / {len(SEGMENTS) - 1:02d}", font=F_TAG, fill=ACCENT)
    d.text((0, 54), seg["title"], font=F_TITLE, fill=INK)
    d.line((0, 138, 220, 138), fill=ACCENT, width=5)
    y = 200
    for line in seg["lines"]:
        d.ellipse((4, y + 15, 14, y + 25), fill=ACCENT)
        for part in wrap(line, F_BODY, 1040):
            d.text((32, y), part, font=F_BODY, fill=INK)
            y += 44
        y += 22
    return panel


def cover_frame(seg: dict, progress: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 18, H), fill=ACCENT)
    d.text((140, 190), seg["subtitle"], font=F_COVER_SUB, fill=ACCENT)
    y = 270
    for line in wrap(seg["title"], F_COVER, 1500):
        d.text((140, y), line, font=F_COVER, fill=INK)
        y += 92
    d.line((140, y + 30, 520, y + 30), fill=ACCENT, width=6)
    y += 90
    for line in seg["info"]:
        d.text((140, y), line, font=F_COVER_INFO, fill=MUTED)
        y += 52
    d.text((140, H - 90), "Python · Tkinter · OpenCV · SQLite", font=F_SMALL, fill=MUTED)
    return img


def _battle_assets():
    cache = getattr(_battle_assets, "cache", None)
    if cache is not None:
        return cache

    def load(name, width, flip=False):
        im = Image.open(ROOT / "assets" / name).convert("RGBA")
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        h = max(1, int(im.height * width / im.width))
        im = im.resize((width, h), Image.LANCZOS)
        return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im

    cache = (load("人物1.png", 132), load("人物2.png", 136, True),
             load("攻击特效.png", 210))
    _battle_assets.cache = cache
    return cache


def draw_battle(img: Image.Image, t: float) -> Image.Image:
    """录屏时 Tk 透明窗口会被 GDI 拍成白底，这里用 PIL 重新合成干净的攻击动画。"""
    t0, travel = 90.95, 0.572
    if not (t0 <= t <= t0 + 1.25):
        return img
    char1, char2, fire = _battle_assets()
    base = img.convert("RGBA")
    w, h = base.size
    start = (int(w * 0.17), int(h * 0.14))
    target = (int(w * 0.83), int(h * 0.80))
    elapsed = t - t0
    base.alpha_composite(char1, (start[0] - char1.width // 2,
                                 start[1] - char1.height // 2))
    shake = [(10, -8), (-6, 10), (8, 4), (-4, -6), (0, 0)]
    if elapsed > travel:
        step = min(len(shake) - 1, int((elapsed - travel) / 0.045))
        dx, dy = shake[step]
    else:
        dx = dy = 0
    base.alpha_composite(char2, (target[0] - char2.width // 2 + dx,
                                 target[1] - char2.height // 2 + dy))
    if 2 / 25 <= elapsed / travel <= 1.0:
        p = min(1.0, elapsed / travel)
        eased = p ** 2.2
        x = start[0] + (target[0] - start[0]) * eased
        y = start[1] + (target[1] - start[1]) * eased
        base.alpha_composite(fire, (int(x) - fire.width // 2,
                                    int(y) - fire.height // 2))
    if travel <= elapsed <= travel + 0.14:
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for radius, color in ((26, (255, 243, 196, 220)), (40, (246, 178, 63, 200)),
                              (54, (217, 84, 47, 170))):
            d.ellipse((target[0] - radius, target[1] - radius,
                       target[0] + radius, target[1] + radius),
                      outline=color, width=4)
        base = Image.alpha_composite(base, layer)
    return base.convert("RGB")


def grab_app(app) -> Image.Image:
    from ctypes import wintypes
    hwnd = app.winfo_id()
    rect = wintypes.RECT()
    ctypes.windll.user32.GetClientRect(hwnd, ctypes.byref(rect))
    point = wintypes.POINT(0, 0)
    ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(point))
    img = ImageGrab.grab(bbox=(point.x, point.y,
                               point.x + rect.right, point.y + rect.bottom))
    return img.convert("RGB")


def compose(app_img: Image.Image, panel: Image.Image, elapsed: float) -> Image.Image:
    app_img = draw_battle(app_img, elapsed)
    frame = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(frame)
    d.text((80, 38), "FocusWord", font=font(24, True), fill=ACCENT)
    d.text((215, 40), "· 专注度单词记忆闯关", font=F_SMALL, fill=MUTED)
    # 窗口阴影与边框
    app_h = 930
    app_w = int(app_img.width * app_h / app_img.height)
    app_img = app_img.resize((app_w, app_h), Image.LANCZOS)
    left = 90 + (480 - app_w) // 2
    top = 90
    d.rounded_rectangle((left - 8, top - 8, left + app_w + 8, top + app_h + 8),
                        radius=14, fill=(232, 227, 215))
    frame.paste(app_img, (left, top))
    frame.paste(panel, (660, 120))
    # 进度条
    d.rectangle((0, H - 6, W, H), fill=(232, 227, 215))
    d.rectangle((0, H - 6, int(W * min(1.0, elapsed / DURATION)), H), fill=ACCENT)
    d.text((W - 300, H - 46), "软件工程课程设计 · 2026", font=F_SMALL, fill=MUTED)
    return frame


def find_widget(root, cls_name: str, text_part: str = ""):
    for child in root.winfo_children():
        if child.winfo_class() == cls_name:
            try:
                if text_part in str(child.cget("text")):
                    return child
            except Exception:
                pass
        found = find_widget(child, cls_name, text_part)
        if found is not None:
            return found
    return None


def main() -> None:
    app = FocusWordApp(user_name="演示员")
    from wordfocus.ui.effects import EffectPlayer
    EffectPlayer.battle = lambda self: None      # 攻击动画由 draw_battle 合成
    app.db.update_user(app.user.id, focus_mode="simulated", focus_threshold=70, sound=1)
    app.refresh_user()
    app.geometry("440x880+100+80")
    app.attributes("-topmost", True)
    app.update()

    actions: list[tuple[float, callable]] = []

    def add(t: float, fn) -> None:
        actions.append((t, fn))

    def page():
        return app.current_page

    def show(name: str, **kw):
        return lambda: app.show(name, **kw)

    add(10.2, show("home"))
    add(22.2, show("settings"))
    add(32.2, show("levels", bank="cet4"))
    add(38.2, show("game", bank="cet4", level_no=1, kind="level"))
    add(38.8, lambda: page().provider.set_manual(88))
    add(41.0, lambda: page()._flip_card())
    add(44.0, lambda: page()._next_memorize())
    add(46.0, lambda: page()._flip_card())
    add(54.2, lambda: page().provider.set_manual(50))
    add(57.0, lambda: page()._penalize())
    add(64.2, lambda: page().provider.set_manual(45))
    add(74.0, lambda: page()._close_rest() if page()._rest_offered else None)
    # 完成本组记忆
    add(78.2, lambda: page().provider.set_manual(88))
    add(78.6, lambda: page()._next_memorize())
    add(80.0, lambda: page()._flip_card())
    add(82.0, lambda: page()._next_memorize())
    add(84.0, lambda: page()._flip_card())
    add(86.0, lambda: page()._next_memorize())
    add(88.0, lambda: page()._flip_card())
    add(90.0, lambda: page()._next_memorize())

    def answer(correct: bool):
        def run():
            q = page().session.question
            if q is None:
                return
            index = q.correct_index if correct else (q.correct_index + 1) % len(q.options)
            page()._choose(index)
        return run

    add(91.0, answer(True))
    add(93.5, lambda: page()._continue())
    add(94.5, answer(False))
    add(97.0, lambda: page()._use_hint())
    add(100.0, lambda: page()._use_skip())
    add(108.2, show("chat"))
    add(111.0, lambda: page()._send("abandon"))
    add(116.0, lambda: page()._send("考我"))
    add(121.0, lambda: page()._send("跳过"))
    add(125.0, lambda: page()._send("学习建议"))
    add(131.0, lambda: page()._send("造句 abandon"))
    add(140.2, show("stats"))
    add(147.0, show("review"))
    add(152.0, show("achievements"))
    add(158.2, show("settings"))

    def scroll_logs():
        target = None
        for child in app.winfo_children():
            if isinstance(child, ScrollFrame):
                target = child
        pg = page()
        def walk(widget):
            nonlocal target
            if isinstance(widget, ScrollFrame):
                target = widget
            for ch in widget.winfo_children():
                walk(ch)
        walk(pg)
        if target is not None:
            target.canvas.yview_moveto(1.0)

    add(160.0, scroll_logs)

    def toggle_sound():
        box = find_widget(page(), "Checkbutton", "提示音")
        if box is not None:
            box.invoke()

    add(164.0, toggle_sound)
    add(167.0, toggle_sound)

    actions.sort(key=lambda item: item[0])
    writer = cv2.VideoWriter(str(OUT), cv2.VideoWriter_fourcc(*"mp4v"),
                             FPS, (W, H))
    if not writer.isOpened():
        raise SystemExit("VideoWriter 打开失败")

    panels = {id(seg): build_panel(seg) for seg in SEGMENTS}
    start = time.time()
    action_index = 0
    total_frames = DURATION * FPS
    for frame_idx in range(total_frames):
        elapsed = frame_idx / FPS
        while action_index < len(actions) and actions[action_index][0] <= elapsed:
            try:
                actions[action_index][1]()
            except Exception as exc:
                print("action error", actions[action_index][0], exc)
            action_index += 1
        app.update()
        seg = next(s for s in SEGMENTS if s["start"] <= elapsed < s["end"])
        if seg.get("kind") == "cover":
            frame = cover_frame(seg, elapsed / DURATION)
        else:
            frame = compose(grab_app(app), panels[id(seg)], elapsed)
        writer.write(cv2.cvtColor(np.array(frame), cv2.COLOR_RGB2BGR))
        target = start + (frame_idx + 1) / FPS
        delay = target - time.time()
        if delay > 0:
            time.sleep(delay)
        if frame_idx % 120 == 0:
            print("frame", frame_idx, "t", round(elapsed, 1))
    writer.release()
    app._on_close()
    print("saved", OUT)


if __name__ == "__main__":
    main()
