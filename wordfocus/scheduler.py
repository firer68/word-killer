"""艾宾浩斯遗忘曲线复习调度。"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from .config import EBBINGHAUS_DAYS
from .models import CardState, today_str


class ReviewScheduler:
    """按 1/2/4/7/15/30 天的间隔安排复习。

    stage 表示已经连续答对的次数：
        0 -> 1 天后复习, 1 -> 2 天, 2 -> 4 天, 3 -> 7 天, 4 -> 15 天, 5+ -> 30 天
    答错或跳过后重置为 stage 0，次日重新复习。
    """

    def __init__(self, intervals: tuple[int, ...] = EBBINGHAUS_DAYS) -> None:
        self.intervals = intervals

    def interval_for(self, stage: int) -> int:
        idx = min(max(stage, 0), len(self.intervals) - 1)
        return self.intervals[idx]

    def next_due(self, stage: int, base: Optional[date] = None) -> str:
        base = base or date.today()
        return (base + timedelta(days=self.interval_for(stage))).isoformat()

    def on_correct(self, card: Optional[CardState], word: str, bank: str) -> CardState:
        card = card or CardState(word=word, bank=bank)
        # 先按当前阶段安排下次复习，再晋级：0->1天, 1->2天, 2->4天 ...
        card.due_date = self.next_due(card.stage)
        card.stage = min(card.stage + 1, len(self.intervals) - 1)
        card.last_result = True
        card.right_count += 1
        return card

    def on_wrong(self, card: Optional[CardState], word: str, bank: str) -> CardState:
        card = card or CardState(word=word, bank=bank)
        card.stage = 0
        card.due_date = self.next_due(0)
        card.last_result = False
        card.wrong_count += 1
        return card

    def on_skip(self, card: Optional[CardState], word: str, bank: str) -> CardState:
        """跳过视为未掌握，按答错处理但单独记一次错误。"""
        card = self.on_wrong(card, word, bank)
        return card

    def initial(self, word: str, bank: str) -> CardState:
        """第一次学习后的默认安排：次日复习。"""
        card = CardState(word=word, bank=bank)
        card.due_date = self.next_due(0)
        return card

    def describe(self) -> str:
        return " → ".join(f"{d}天" for d in self.intervals)
