"""脑电（EEG）专注度数据源。

课程设计中实验室脑电设备通过 BLE 输出 α/β/θ 频段功率，本模块提供统一的
读取接口：
- 若存在外部桥接文件 data/eeg_stream.jsonl（每行一条 JSON：
  {"alpha":9.1,"beta":15.2,"theta":6.3}），则读取最新数据；
- 否则使用内置的信号模拟器生成可信的频段功率，便于没有硬件时演示。
专注度计算：focus = 100 * β / (α + β + θ) * 1.65，再做指数平滑。
"""

from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path
from typing import Optional

from ..config import DATA_DIR
from ..models import FocusReading
from .base import FocusProvider

BRIDGE_FILE = DATA_DIR / "eeg_stream.jsonl"


class EEGFocusDetector(FocusProvider):
    mode = "eeg"
    title = "脑电设备"

    def __init__(self, bridge: Path = BRIDGE_FILE) -> None:
        super().__init__()
        self.bridge = bridge
        self._score = 60.0
        self._bands = {"alpha": 9.0, "beta": 15.0, "theta": 6.0}
        self._last_bridge_read = 0.0
        self._bridge_ok = False
        self._manual: Optional[int] = None
        self._manual_until = 0.0
        self._manual_value = 0.0
        self._last = FocusReading(score=0, source="eeg", status="等待设备")
        self._t0 = time.time()

    # ------------------------------------------------------------------ 数据源
    def _read_bridge(self) -> Optional[dict]:
        if not self.bridge.exists():
            return None
        try:
            with self.bridge.open("r", encoding="utf-8") as fh:
                lines = fh.readlines()[-1:]
            if not lines:
                return None
            payload = json.loads(lines[0])
            if time.time() - self.bridge.stat().st_mtime > 5:
                return None
            return payload
        except (OSError, json.JSONDecodeError):
            return None

    def _simulate(self, t: float) -> dict:
        alpha = 9.2 + 3.2 * math.sin(t * 0.13) + random.uniform(-0.8, 0.8)
        beta = 15.5 + 4.6 * math.sin(t * 0.21 + 1.2) + random.uniform(-1.0, 1.0)
        theta = 6.4 + 2.1 * math.sin(t * 0.07 + 2.4) + random.uniform(-0.6, 0.6)
        return {"alpha": max(0.5, alpha), "beta": max(0.5, beta), "theta": max(0.5, theta)}

    def set_manual(self, value: int) -> None:
        self._manual = 1
        self._manual_value = max(0, min(100, value))
        self._manual_until = time.time() + 5

    # ------------------------------------------------------------------ 采样
    def read(self) -> FocusReading:
        now = time.time()
        payload = self._read_bridge()
        self._bridge_ok = payload is not None
        bands = payload if payload else self._simulate(now - self._t0)
        alpha = float(bands.get("alpha", 9))
        beta = float(bands.get("beta", 15))
        theta = float(bands.get("theta", 6))
        self._bands = {"alpha": round(alpha, 2), "beta": round(beta, 2), "theta": round(theta, 2)}

        if "focus" in bands:
            target = float(bands["focus"])
        else:
            target = 100.0 * beta / (alpha + beta + theta) * 1.65
        if now < self._manual_until and self._manual is not None:
            target = self._manual_value

        target = max(0.0, min(100.0, target))
        self._score += (target - self._score) * 0.25
        score = int(round(self._score))
        if score >= 70:
            status = "专注良好（β 波占优）"
        elif score >= 55:
            status = "略有分心（θ 波升高）"
        else:
            status = "注意力涣散，建议休息"
        source = "eeg-bridge" if self._bridge_ok else "eeg-sim"
        self._last = FocusReading(
            score=score,
            face_found=True,
            blink_rate=0.0,
            status=status,
            bands=self._bands,
            source=source,
            timestamp=now,
        )
        return self._last

    def describe(self) -> str:
        return "脑电模式（外部数据桥接 / 内置信号模拟）"
