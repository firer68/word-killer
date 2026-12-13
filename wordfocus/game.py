"""游戏核心：闯关状态机、生命值、道具、计分与数据落盘。"""

from __future__ import annotations

import random
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Optional

from .achievements import AchievementEngine
from .config import DEFAULT_LIVES, ITEMS
from .db import Database
from .focus.agent import FocusCoachAgent
from .models import (
    AgentContext,
    AgentDecision,
    AnswerOutcome,
    CardState,
    FocusReading,
    SessionResult,
    UserProfile,
    Word,
)
from .scheduler import ReviewScheduler
from .wordbank import WordBank

MEMORIZE_CHUNK = 5      # 先背 5 个，再测 5 个
MAX_REQUEUE = 2         # 同一个词最多重新入队次数


@dataclass
class Question:
    word: Word
    options: list[str]
    correct_index: int
    masked: set[int] = field(default_factory=set)
    hint_used: bool = False


class GameSession:
    """一次闯关或复习的完整状态机。

    阶段流转：
        level:  memorize(5词) -> quiz(这5词) -> memorize ... -> result
        review: quiz(到期词) -> result
    """

    def __init__(
        self,
        db: Database,
        user: UserProfile,
        bank: str,
        level_no: int,
        words: list[Word],
        wordbank: WordBank,
        kind: str = "level",
        scheduler: Optional[ReviewScheduler] = None,
        agent: Optional[FocusCoachAgent] = None,
        achievements: Optional[AchievementEngine] = None,
        chunk_size: int = MEMORIZE_CHUNK,
    ) -> None:
        self.db = db
        self.user = user
        self.bank = bank
        self.level_no = level_no
        self.kind = kind
        self.words = list(words)
        self.wordbank = wordbank
        self.scheduler = scheduler or ReviewScheduler()
        self.agent = agent or FocusCoachAgent(threshold=user.focus_threshold)
        self.achievements = achievements or AchievementEngine()
        self.chunk_size = max(1, chunk_size)
        self.threshold = user.focus_threshold

        self.session_id = db.create_session(user.id, bank, level_no, kind)
        self.items = db.inventory(user.id)
        self._rng = random.Random()

        self.lives = DEFAULT_LIVES
        self.score = 0
        self.combo = 0
        self.max_combo = 0
        self.answered = 0
        self.correct = 0
        self.skipped = 0
        self.started_at = time.time()
        self.phase = "memorize" if kind == "level" else "quiz"
        self.finished = False
        self.result: Optional[SessionResult] = None
        self.revive_used = False
        self._phase_before_fail = "quiz"
        self.last_outcome: Optional[AnswerOutcome] = None
        self.last_reading = FocusReading(score=0, status="等待专注度数据")
        self.decision = AgentDecision(
            rule="R0-初始化", action="unlock", message="准备开始",
            allow=False, priority=0, reason="等待专注度数据",
        )

        self._cards: dict[str, CardState] = db.card_map(user.id)
        self._chunks = [
            self.words[i:i + self.chunk_size]
            for i in range(0, len(self.words), self.chunk_size)
        ] or [[]]
        self._chunk_idx = 0
        self._memo_pos = 0
        self.memorize_revealed = False
        self._queue: deque[Word] = deque()
        self._total_quiz_words = 0
        self.question: Optional[Question] = None
        self.studied_words: set[str] = set()
        self._wrong_counts: dict[str, int] = {}
        self._last_penalty = 0.0
        self._low_seconds = 0.0
        self._wrong_in_row = 0
        self._last_focus: Optional[FocusReading] = None
        self._last_focus_ts = self.started_at
        self._last_sample_ts = 0.0
        self._focus_sum = 0.0
        self._focus_n = 0

        if self.phase == "memorize":
            self._memo_pos = 0
            if not self.words:
                self._finish()
        else:
            self._start_quiz(self.words)

    # ------------------------------------------------------------------ 记忆阶段
    @property
    def memorize_word(self) -> Optional[Word]:
        if self.phase != "memorize":
            return None
        chunk = self._chunks[self._chunk_idx]
        return chunk[self._memo_pos] if self._memo_pos < len(chunk) else None

    @property
    def memorize_progress(self) -> tuple[int, int]:
        chunk = self._chunks[self._chunk_idx] if self._chunk_idx < len(self._chunks) else []
        return min(self._memo_pos + 1, len(chunk)), len(chunk)

    def reveal_memorize(self) -> bool:
        """翻开记忆卡，必须由界面确认专注度达标后调用。"""
        if self.phase != "memorize" or self.memorize_word is None:
            return False
        if not self.decision.allow:
            return False
        self.memorize_revealed = True
        self.studied_words.add(self.memorize_word.word)
        return True

    def advance_memorize(self) -> None:
        if self.phase != "memorize" or not self.memorize_revealed:
            return
        self.memorize_revealed = False
        self._memo_pos += 1
        chunk = self._chunks[self._chunk_idx]
        if self._memo_pos >= len(chunk):
            # 本组背完，立即测试这组词；下一组的切换由 _load_question 负责
            self._start_quiz(chunk)

    # ------------------------------------------------------------------ 测试阶段
    def _start_quiz(self, words: list[Word]) -> None:
        self.phase = "quiz"
        self._queue = deque(words)
        self._total_quiz_words += len(words)
        self._load_question()

    def _load_question(self) -> None:
        while self._queue:
            word = self._queue.popleft()
            if word.word not in self.studied_words:
                self.studied_words.add(word.word)
            self.question = self._build_question(word)
            return
        self.question = None
        if self.kind == "level" and self._chunk_idx < len(self._chunks) - 1:
            self._chunk_idx += 1
            self._memo_pos = 0
            self.phase = "memorize"
            self.memorize_revealed = False
            if not self._chunks[self._chunk_idx]:
                self._load_question()
        else:
            self._finish()

    def _build_question(self, word: Word) -> Question:
        meanings = [w.meaning for w in self.wordbank.distractors(word, self.bank, 3)]
        options = [word.meaning] + meanings
        self._rng.shuffle(options)
        return Question(
            word=word,
            options=options,
            correct_index=options.index(word.meaning),
        )

    @property
    def progress_text(self) -> str:
        if self.phase == "memorize":
            done, total = self.memorize_progress
            return f"记忆 {done}/{total} · 第 {self._chunk_idx + 1}/{len(self._chunks)} 组"
        if self.phase == "quiz":
            return f"测试 · 已答 {self.answered} 题 · 连击 {self.combo}"
        return "结算"

    def answer(self, index: int) -> Optional[AnswerOutcome]:
        if self.phase != "quiz" or self.question is None:
            return None
        if index < 0 or index >= len(self.question.options):
            return None
        q = self.question
        chosen = q.options[index]
        correct = index == q.correct_index
        card = self._cards.get(q.word.word)

        self.answered += 1
        self.studied_words.add(q.word.word)
        self.last_reading.score = max(self.last_reading.score, 0)

        requeued = False
        if correct:
            self.correct += 1
            self._wrong_in_row = 0
            self.combo += 1
            self.max_combo = max(self.max_combo, self.combo)
            focus_bonus = max(0, self.last_reading.score - self.threshold) * 2
            points = int((100 + min(self.combo, 10) * 10 + focus_bonus)
                         * self.decision.score_multiplier)
            self.score += points
            card = self.scheduler.on_correct(card, q.word.word, self.bank)
        else:
            self.combo = 0
            self._wrong_in_row += 1
            if self.lives > 0:
                self.lives -= 1
            card = self.scheduler.on_wrong(card, q.word.word, self.bank)
            count = self._wrong_counts.get(q.word.word, 0)
            if count < MAX_REQUEUE:
                self._wrong_counts[q.word.word] = count + 1
                self._queue.append(q.word)
                requeued = True

        self._cards[q.word.word] = card
        self.db.save_card(self.user.id, card)
        self.db.add_answer(self.session_id, self.user.id, q.word.word, self.bank,
                           correct, float(self.last_reading.score))

        outcome = AnswerOutcome(
            correct=correct,
            chosen=chosen,
            expected=q.word.meaning,
            lives=self.lives,
            combo=self.combo,
            score=self.score,
            requeued=requeued,
        )
        self.last_outcome = outcome
        if self.lives <= 0:
            self._phase_before_fail = self.phase
            self.phase = "failed"
        return outcome

    def advance_question(self) -> None:
        if self.phase == "failed":
            return
        if self.phase != "quiz":
            return
        self._load_question()

    # ------------------------------------------------------------------ 专注度
    def update_focus(self, reading: FocusReading, now: Optional[float] = None) -> AgentDecision:
        now = now or time.time()
        self.last_reading = reading
        dt = max(0.0, now - self._last_focus_ts)
        self._last_focus_ts = now
        if reading.score < self.threshold:
            self._low_seconds += dt
        else:
            self._low_seconds = max(0.0, self._low_seconds - dt * 2)

        if now - self._last_sample_ts >= 1.0:
            self._last_sample_ts = now
            self._focus_sum += reading.score
            self._focus_n += 1

        decision = self.agent.evaluate(self._context())
        self.decision = decision
        if self.agent.should_emit(decision, now):
            self.db.log_decision(self.user.id, self.session_id, decision, reading.score)
        return decision

    def _context(self) -> AgentContext:
        return AgentContext(
            focus=self.last_reading.score,
            prev_focus=self._last_focus.score if self._last_focus else self.last_reading.score,
            low_focus_seconds=self._low_seconds,
            blink_rate=self.last_reading.blink_rate,
            face_found=self.last_reading.face_found,
            elapsed_seconds=time.time() - self.started_at,
            lives=self.lives,
            combo=self.combo,
            wrong_in_row=self._wrong_in_row,
            answered=self.answered,
            correct=self.correct,
            avg_focus=self.avg_focus,
            due_reviews=self.db.due_count(self.user.id),
            phase=self.phase,
        )

    @property
    def avg_focus(self) -> float:
        return self._focus_sum / self._focus_n if self._focus_n else float(self.last_reading.score or 0)

    def try_distraction_penalty(self) -> bool:
        """专注度不足时点击卡片：扣一颗心（3 秒冷却）。"""
        now = time.time()
        if now - self._last_penalty < 3.0 or self.phase == "failed":
            return False
        self._last_penalty = now
        if self.lives > 0:
            self.lives -= 1
        if self.lives <= 0:
            self._phase_before_fail = self.phase
            self.phase = "failed"
        return True

    def reset_low_focus(self) -> None:
        """用户完成/跳过休息后重置连续低专注计时。"""
        self._low_seconds = 0.0

    # ------------------------------------------------------------------ 道具
    def use_hint(self) -> Optional[set[int]]:
        if self.phase != "quiz" or self.question is None:
            return None
        if self.items.get("hint", 0) <= 0 or self.question.hint_used:
            return None
        wrong = [i for i in range(len(self.question.options))
                 if i != self.question.correct_index]
        self._rng.shuffle(wrong)
        masked = set(wrong[:2])
        self.question.masked |= masked
        self.question.hint_used = True
        self.items["hint"] -= 1
        self.db.set_item_count(self.user.id, "hint", self.items["hint"])
        return masked

    def use_skip(self) -> bool:
        if self.phase != "quiz" or self.question is None:
            return False
        if self.items.get("skip", 0) <= 0:
            return False
        self.items["skip"] -= 1
        self.db.set_item_count(self.user.id, "skip", self.items["skip"])
        word = self.question.word
        card = self.scheduler.on_wrong(self._cards.get(word.word), word.word, self.bank)
        self._cards[word.word] = card
        self.db.save_card(self.user.id, card)
        self.skipped += 1
        self.combo = 0
        self.question = None
        self._load_question()
        return True

    def use_revive(self) -> bool:
        if self.phase != "failed" or self.revive_used:
            return False
        if self.items.get("revive", 0) <= 0:
            return False
        self.items["revive"] -= 1
        self.db.set_item_count(self.user.id, "revive", self.items["revive"])
        self.revive_used = True
        self.lives = 1
        self.phase = "quiz"
        if not self._queue:
            self._queue.appendleft(self.words[-1]) if self.words else None
        self._load_question()
        return True

    def buy_item(self, item: str) -> bool:
        if item not in ITEMS:
            return False
        _, _, price, _ = ITEMS[item]
        if self.user.coins < price:
            return False
        self.user.coins -= price
        self.db.update_user(self.user.id, coins=self.user.coins)
        self.items[item] = self.items.get(item, 0) + 1
        self.db.set_item_count(self.user.id, item, self.items[item])
        return True

    # ------------------------------------------------------------------ 结算
    def _stars(self) -> int:
        if self.kind != "level" or self.lives <= 0:
            return 0
        accuracy = self.correct / self.answered if self.answered else 0.0
        if accuracy >= 0.9:
            return 3
        if accuracy >= 0.75:
            return 2
        if accuracy >= 0.5:
            return 1
        return 0

    def _finish(self) -> SessionResult:
        if self.finished and self.result:
            return self.result
        self.phase = "result" if self.lives > 0 else "failed"
        seconds = max(1, int(time.time() - self.started_at))
        stars = self._stars()
        accuracy = self.correct / self.answered if self.answered else 0.0
        avg_focus = self.avg_focus

        bonus = self._bonus_multiplier(avg_focus, accuracy)
        coins = int(self.score // 10 + stars * 5 + (20 if avg_focus >= 85 else 0))
        coins = int(coins * bonus)

        self.db.finish_session(
            self.session_id,
            seconds=seconds,
            answered=self.answered,
            correct=self.correct,
            score=self.score,
            avg_focus=avg_focus,
            max_combo=self.max_combo,
            stars=stars,
        )
        self.db.bump_daily(
            self.user.id,
            words=len(self.studied_words),
            seconds=seconds,
            answered=self.answered,
            correct=self.correct,
            focus_sum=self._focus_sum,
            focus_n=self._focus_n,
        )
        self.db.update_user(
            self.user.id,
            coins=self.user.coins + coins,
            total_seconds=self.user.total_seconds + seconds,
        )
        self.user.coins += coins
        self.user.total_seconds += seconds
        self.db.touch_streak(self.user.id)
        if self.kind == "level" and stars > 0:
            self.db.save_progress(self.user.id, self.bank, self.level_no,
                                  stars, self.score, accuracy)
        new_achievements = self.achievements.evaluate(self.db, self.user.id)

        self.result = SessionResult(
            kind=self.kind,
            bank=self.bank,
            level_no=self.level_no,
            answered=self.answered,
            correct=self.correct,
            seconds=seconds,
            score=self.score,
            avg_focus=avg_focus,
            max_combo=self.max_combo,
            stars=stars,
            coins=coins,
            new_achievements=new_achievements,
        )
        self.finished = True
        return self.result

    def _bonus_multiplier(self, avg_focus: float, accuracy: float) -> float:
        if accuracy >= 1.0 and avg_focus >= 85:
            return 1.2
        if avg_focus >= 85:
            return 1.1
        return 1.0

    def finish(self) -> SessionResult:
        return self._finish()

    # ------------------------------------------------------------------ 展示辅助
    @property
    def alive(self) -> bool:
        return self.lives > 0

    def item_count(self, item: str) -> int:
        return self.items.get(item, 0)

    def next_level_unlocked(self) -> bool:
        return self.result is not None and self.result.stars > 0
