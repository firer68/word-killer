"""专注度检测的公共接口。"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import FocusReading


class FocusUnavailable(RuntimeError):
    """设备不可用时抛出。"""


class FocusProvider(ABC):
    """专注度数据源抽象：摄像头、脑电设备、模拟器都实现该接口。"""

    mode: str = "base"
    title: str = "未知来源"

    def __init__(self) -> None:
        self._running = False

    @property
    def running(self) -> bool:
        return self._running

    def start(self) -> None:
        self._running = True

    def stop(self) -> None:
        self._running = False

    @abstractmethod
    def read(self) -> FocusReading:
        """返回最近一次采样结果，必须是非阻塞调用。"""

    def set_manual(self, value: int) -> None:
        """模拟模式下用于手动设置专注度，其它模式忽略。"""

    def describe(self) -> str:
        return self.title
