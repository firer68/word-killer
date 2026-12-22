"""基于前置摄像头的人脸朝向 + 眨眼频率专注度检测。

实现要点：
1. Haar 级联检测人脸与眼睛，人脸框相对画面中心的偏移量近似头部朝向；
2. 眼睛由「可见」变为「不可见」且持续 0.1~0.6 秒记为一次眨眼；
3. 综合人脸存在性、偏移、距离、眨眼频率与画面抖动给出 0~100 的专注度；
4. 指数平滑：专注度下降快、恢复慢，避免分数剧烈跳动。
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import threading
import time
from collections import deque
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

from ..models import FocusReading
from .base import FocusProvider, FocusUnavailable


_MODEL_CACHE: dict[str, str] = {}


def _model_source(name: str) -> Optional[Path]:
    """按优先级查找级联模型：cv2 自带 → 打包目录 → assets。"""
    roots: list[Path] = []
    try:
        roots.append(Path(cv2.data.haarcascades))
    except Exception:
        pass
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        roots.append(Path(meipass) / "cv2" / "data")
    roots.append(Path(__file__).resolve().parents[2] / "assets")
    for root in roots:
        path = root / name
        if path.exists():
            return path
    return None


def _ensure_ascii(path: Path) -> str:
    """OpenCV 的 CascadeClassifier 打不开中文路径，先复制到纯英文目录。"""
    if str(path).isascii():
        return str(path)
    key = path.name
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]
    for base in (os.environ.get("LOCALAPPDATA"), os.environ.get("PROGRAMDATA"),
                 tempfile.gettempdir()):
        if not base or not str(base).isascii():
            continue
        target = Path(base) / "FocusWord" / "models" / path.name
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists() or target.stat().st_size != path.stat().st_size:
                shutil.copyfile(path, target)
            _MODEL_CACHE[key] = str(target)
            return str(target)
        except OSError:
            continue
    return str(path)


def _model_path(name: str) -> str:
    source = _model_source(name)
    return _ensure_ascii(source) if source is not None else ""


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


class CameraFocusDetector(FocusProvider):
    mode = "camera"
    title = "摄像头"

    def __init__(self, index: int = 0) -> None:
        super().__init__()
        self.index = index
        self._cap: Optional[cv2.VideoCapture] = None
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._reading = FocusReading(score=0, face_found=False, status="未启动", source="camera")
        self._score = 0.0
        self._blink_times: deque[float] = deque(maxlen=64)
        self._started_at = 0.0
        self._face = None
        self._eye = None
        self._prev_center: Optional[tuple[float, float]] = None
        self._eyes_prev = True
        self._eyes_hidden_at = 0.0

    # ------------------------------------------------------------------ 生命周期
    def start(self) -> None:
        if self._running:
            return
        self._face = cv2.CascadeClassifier(
            _model_path("haarcascade_frontalface_default.xml"))
        self._eye = cv2.CascadeClassifier(_model_path("haarcascade_eye.xml"))
        if self._face.empty():
            raise FocusUnavailable(
                "人脸检测模型加载失败：请检查程序是否放在中文路径下，"
                "建议使用安装版或把程序移动到英文目录")
        cap = cv2.VideoCapture(self.index, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap.release()
            cap = cv2.VideoCapture(self.index)
        if not cap.isOpened():
            raise FocusUnavailable("未检测到可用摄像头，可在设置中切换到脑电/模拟模式")
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 20)
        self._cap = cap
        self._stop.clear()
        self._started_at = time.time()
        self._score = 0.0
        self._thread = threading.Thread(target=self._loop, name="camera-focus", daemon=True)
        self._thread.start()
        super().start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        super().stop()

    def read(self) -> FocusReading:
        with self._lock:
            return self._reading

    # ------------------------------------------------------------------ 采样循环
    def _loop(self) -> None:
        failures = 0
        last_time = time.time()
        while not self._stop.is_set():
            assert self._cap is not None
            ok, frame = self._cap.read()
            if not ok or frame is None:
                failures += 1
                if failures > 40:
                    with self._lock:
                        self._reading = FocusReading(
                            score=0, face_found=False, status="摄像头读取失败", source="camera"
                        )
                time.sleep(0.05)
                continue
            failures = 0
            now = time.time()
            dt = max(1e-3, now - last_time)
            last_time = now
            frame = cv2.flip(frame, 1)
            reading = self._analyse(frame, now, dt)
            with self._lock:
                self._reading = reading
            time.sleep(0.01)

    def _analyse(self, frame: np.ndarray, now: float, dt: float) -> FocusReading:
        height, width = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        small = cv2.resize(gray, (320, 240))
        faces = self._face.detectMultiScale(
            small, scaleFactor=1.15, minNeighbors=5, minSize=(70, 70)
        )
        target = 0.0
        face_found = False
        blink_rate = 0.0
        status = "未检测到人脸"

        if len(faces) > 0:
            face_found = True
            x, y, w, h = max(faces, key=lambda r: r[2] * r[3])
            x, y, w, h = x * 2, y * 2, w * 2, h * 2          # 还原到 640x480
            cx, cy = x + w / 2, y + h / 2
            offset_x = (cx - width / 2) / (width / 2)
            offset_y = (cy - height / 2) / (height / 2)
            face_ratio = h / height

            penalty = 0.0
            penalty += min(50.0, abs(offset_x) * 120)
            penalty += min(22.0, abs(offset_y) * 70)
            if face_ratio < 0.22:
                penalty += (0.22 - face_ratio) * 120        # 距离过远
            elif face_ratio > 0.72:
                penalty += (face_ratio - 0.72) * 80         # 距离过近
            if self._prev_center is not None:
                move = abs(cx - self._prev_center[0]) / width
                if move > 0.02:
                    penalty += min(10.0, move * 120)        # 头部晃动
            self._prev_center = (cx, cy)

            roi = gray[y:y + int(h * 0.62), x:x + w]
            eyes = self._eye.detectMultiScale(roi, 1.12, 5, minSize=(18, 18)) if roi.size else []
            eyes_visible = len(eyes) >= 1
            if not eyes_visible:
                penalty += 10.0

            target = 100.0 - penalty
            blink_rate, blinked = self._track_blink(eyes_visible, now)
            if blinked:
                target -= 3.0
            if blink_rate > 38:
                target -= 14.0                              # 眨眼过频，疑似疲劳
            elif 0 < blink_rate < 6 and now - self._started_at > 20:
                target -= 6.0                               # 长时间不眨眼，疑似走神

            if abs(offset_x) > 0.45:
                status = "头部偏离画面"
            elif blink_rate > 38:
                status = "眨眼频繁，注意休息"
            elif target >= 70:
                status = "专注良好"
            elif target >= 55:
                status = "略有分心"
            else:
                status = "注意力涣散"
        else:
            self._prev_center = None
            target = 0.0
            elapsed = now - self._started_at
            status = "正在校准..." if elapsed < 1.5 else "未检测到人脸，请正对屏幕"

        # 指数平滑：下降快、上升慢
        alpha = 0.45 if target < self._score else 0.22
        self._score += (target - self._score) * alpha
        score = int(round(_clamp(self._score)))

        annotated = self._annotate(frame, faces, score, status)
        return FocusReading(
            score=score,
            face_found=face_found,
            blink_rate=round(blink_rate, 1),
            status=status,
            frame=annotated,
            source="camera",
            timestamp=now,
        )

    def _track_blink(self, eyes_visible: bool, now: float) -> tuple[float, bool]:
        if not hasattr(self, "_eyes_prev"):
            self._eyes_prev = True
            self._eyes_hidden_at = 0.0
        blinked = False
        if self._eyes_prev and not eyes_visible:
            self._eyes_hidden_at = now
        elif not self._eyes_prev and eyes_visible:
            hidden = now - self._eyes_hidden_at
            if 0.08 <= hidden <= 0.7:
                if not self._blink_times or now - self._blink_times[-1] > 0.18:
                    self._blink_times.append(now)
                    blinked = True
        self._eyes_prev = eyes_visible
        window_start = max(self._started_at, now - 60)
        recent = [t for t in self._blink_times if t >= window_start]
        span = max(5.0, min(60.0, now - max(self._started_at, now - 60)))
        rate = len(recent) / span * 60
        return min(60.0, rate), blinked

    def _annotate(self, frame: np.ndarray, faces, score: int, status: str) -> np.ndarray:
        preview = frame.copy()
        for (x, y, w, h) in faces:
            x, y, w, h = x * 2, y * 2, w * 2, h * 2
            color = (90, 150, 90) if score >= 70 else (60, 90, 190)
            cv2.rectangle(preview, (x, y), (x + w, y + h), color, 2)
        cv2.putText(preview, f"FOCUS {score}", (12, 28), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (40, 40, 40), 2, cv2.LINE_AA)
        preview = cv2.resize(preview, (240, 180))
        return cv2.cvtColor(preview, cv2.COLOR_BGR2RGB)
