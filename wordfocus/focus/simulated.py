"""模拟专注度数据源：没有摄像头与脑电设备时用于演示。"""

from __future__ import annotations

import math
import random
import time

from ..models import FocusReading
from .base import FocusProvider


class SimulatedFocusDetector(FocusProvider):
    mode = "simulated"
    title = "模拟"

    def __init__(self) -> None:
        super().__init__()
        self._score = 78.0
        self._auto = True
        self._manual_until = 0.0
        self._manual_value = 75
        self._t0 = time.time()

    def set_manual(self, value: int) -> None:
        self._auto = False
        self._manual_value = max(0, min(100, value))
        self._manual_until = time.time() + 8

    def set_auto(self) -> None:
        self._auto = True

    def read(self) -> FocusReading:
        now = time.time()
        if self._auto:
            t = now - self._t0
            wave = 16 * math.sin(t * 0.16) + 6 * math.sin(t * 0.9) + random.uniform(-3, 3)
            target = 76 + wave
            # 每 40 秒左右出现一次"走神"低谷，便于演示扣心与休息建议
            if int(t) % 40 in range(34, 39):
                target -= 28
        else:
            target = self._manual_value
        target = max(0.0, min(100.0, target))
        self._score += (target - self._score) * 0.35
        score = int(round(self._score))
        if score >= 75:
            status = "专注良好"
        elif score >= 60:
            status = "略有分心"
        else:
            status = "注意力涣散"
        return FocusReading(
            score=score,
            face_found=True,
            blink_rate=round(12 + 6 * math.sin(now * 0.7), 1),
            status=status,
            source="simulated",
            timestamp=now,
        )
