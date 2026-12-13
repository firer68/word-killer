"""领域模型：以纯数据类描述系统中的核心实体。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Optional


@dataclass(frozen=True)
class Word:
    """词条。"""

    word: str
    phonetic: str
    meaning: str
    banks: tuple[str, ...]
    rank: int
    wid: int = 0

    @property
    def display_phonetic(self) -> str:
        return f"/{self.phonetic}/" if self.phonetic else ""


@dataclass
class LevelSpec:
    """关卡描述。"""

    bank: str
    number: int
    words: list[Word]

    @property
    def title(self) -> str:
        return f"第 {self.number} 关"


@dataclass
class UserProfile:
    """用户档案。"""

    id: int
    name: str
    current_bank: str
    focus_mode: str
    focus_threshold: int
    level_word_count: int
    sound: bool
    coins: int
    total_seconds: int
    streak_days: int
    last_study_date: Optional[str]


@dataclass
class LevelProgress:
    """关卡进度。"""

    bank: str
    level_no: int
    stars: int = 0
    best_score: int = 0
    best_accuracy: float = 0.0


@dataclass
class CardState:
    """单词记忆卡片的复习状态。"""

    word: str
    bank: str
    stage: int = 0
    due_date: Optional[str] = None
    last_result: Optional[bool] = None
    right_count: int = 0
    wrong_count: int = 0

    @property
    def due(self) -> Optional[date]:
        if not self.due_date:
            return None
        try:
            return date.fromisoformat(self.due_date)
        except ValueError:
            return None

    @property
    def overdue_days(self) -> int:
        if not self.due_date:
            return 0
        return max(0, (date.today() - self.due).days) if self.due else 0


@dataclass
class Achievement:
    """成就定义与进度。"""

    code: str
    title: str
    description: str
    target: float
    unit: str = ""
    icon: str = "★"


@dataclass
class FocusReading:
    """一次专注度采样。"""

    score: int
    face_found: bool = True
    blink_rate: float = 0.0
    status: str = ""
    frame: Any = None
    bands: dict[str, float] = field(default_factory=dict)
    source: str = "simulated"
    timestamp: float = 0.0


@dataclass
class AgentContext:
    """智能体感知到的环境上下文。"""

    focus: int
    prev_focus: int
    low_focus_seconds: float
    blink_rate: float
    face_found: bool
    elapsed_seconds: float
    lives: int
    combo: int
    wrong_in_row: int
    answered: int
    correct: int
    avg_focus: float
    due_reviews: int
    phase: str = "quiz"


@dataclass
class AgentDecision:
    """智能体决策结果。"""

    rule: str
    action: str
    message: str
    allow: bool
    priority: int
    rest_seconds: int = 0
    score_multiplier: float = 1.0
    recommended_item: Optional[str] = None
    reason: str = ""

    @property
    def is_blocking(self) -> bool:
        return not self.allow


@dataclass
class AnswerOutcome:
    """一次作答的结果，供界面渲染。"""

    correct: bool
    chosen: str
    expected: str
    lives: int
    combo: int
    score: int
    requeued: bool


@dataclass
class SessionResult:
    """一次闯关/复习的结算数据。"""

    kind: str
    bank: str
    level_no: int
    answered: int
    correct: int
    seconds: int
    score: int
    avg_focus: float
    max_combo: int
    stars: int
    coins: int
    new_achievements: list[Achievement] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        return self.correct / self.answered if self.answered else 0.0

    @property
    def minutes(self) -> float:
        return round(self.seconds / 60, 1)


@dataclass
class DailyStat:
    day: str
    words: int = 0
    seconds: int = 0
    answered: int = 0
    correct: int = 0
    focus_sum: float = 0.0
    focus_n: int = 0

    @property
    def accuracy(self) -> float:
        return self.correct / self.answered if self.answered else 0.0

    @property
    def avg_focus(self) -> float:
        return self.focus_sum / self.focus_n if self.focus_n else 0.0


@dataclass
class LeaderboardEntry:
    name: str
    score: int
    scope: str
    is_me: bool = False
    avatar: str = "学"


@dataclass
class ReviewPlan:
    """单个词条的复习安排。"""

    word: Word
    card: CardState


def today_str() -> str:
    return date.today().isoformat()


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
