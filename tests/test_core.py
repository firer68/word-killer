"""核心逻辑单元测试：词库、复习调度、智能体决策与闯关流程。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from wordfocus.achievements import AchievementEngine
from wordfocus.config import EBBINGHAUS_DAYS
from wordfocus.db import Database
from wordfocus.focus.agent import FocusCoachAgent
from wordfocus.focus.simulated import SimulatedFocusDetector
from wordfocus.game import GameSession
from wordfocus.models import AgentContext, FocusReading
from wordfocus.scheduler import ReviewScheduler
from wordfocus.wordbank import WordBank


def agent_ctx(**kwargs) -> AgentContext:
    base = dict(
        focus=80, prev_focus=80, low_focus_seconds=0, blink_rate=15,
        face_found=True, elapsed_seconds=60, lives=3, combo=0, wrong_in_row=0,
        answered=0, correct=0, avg_focus=80, due_reviews=0, phase="quiz",
    )
    base.update(kwargs)
    return AgentContext(**base)


class WordBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bank = WordBank()

    def test_coverage_over_8000(self) -> None:
        self.assertGreaterEqual(self.bank.coverage(), 8000)

    def test_levels(self) -> None:
        for name in ("junior", "senior", "cet4", "cet6", "kaoyan", "ielts", "toefl"):
            self.assertGreaterEqual(self.bank.levels_available(name, 20), 50, name)
            level = self.bank.level(name, 50, 20)
            self.assertEqual(len(level.words), 20)
            self.assertEqual(len({w.word for w in level.words}), 20)

    def test_distractors_unique(self) -> None:
        word = self.bank.bank_words("cet4")[0]
        distractors = self.bank.distractors(word, "cet4", 3)
        self.assertEqual(len(distractors), 3)
        self.assertNotIn(word.meaning, [d.meaning for d in distractors])


class SchedulerTests(unittest.TestCase):
    def test_intervals(self) -> None:
        scheduler = ReviewScheduler()
        self.assertEqual(scheduler.interval_for(0), 1)
        self.assertEqual(scheduler.interval_for(1), 2)
        self.assertEqual(scheduler.interval_for(2), 4)
        self.assertEqual(scheduler.interval_for(3), 7)
        self.assertEqual(scheduler.interval_for(4), 15)
        self.assertEqual(scheduler.interval_for(5), 30)
        self.assertEqual(scheduler.interval_for(9), EBBINGHAUS_DAYS[-1])

    def test_wrong_resets_stage(self) -> None:
        scheduler = ReviewScheduler()
        card = scheduler.on_correct(None, "abandon", "cet4")
        card = scheduler.on_correct(card, "abandon", "cet4")
        self.assertEqual(card.stage, 2)
        card = scheduler.on_wrong(card, "abandon", "cet4")
        self.assertEqual(card.stage, 0)
        self.assertEqual(card.wrong_count, 1)


class AgentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.agent = FocusCoachAgent(threshold=70)

    def test_unlock_when_focus_high(self) -> None:
        decision = self.agent.evaluate(agent_ctx(focus=85))
        self.assertTrue(decision.allow)
        self.assertEqual(decision.action, "unlock")

    def test_warn_between_55_and_70(self) -> None:
        decision = self.agent.evaluate(agent_ctx(focus=62))
        self.assertFalse(decision.allow)
        self.assertEqual(decision.action, "focus_warn")

    def test_block_below_55(self) -> None:
        decision = self.agent.evaluate(agent_ctx(focus=40))
        self.assertFalse(decision.allow)
        self.assertEqual(decision.action, "focus_block")

    def test_rest_intervention_priority(self) -> None:
        decision = self.agent.evaluate(agent_ctx(focus=80, low_focus_seconds=15))
        self.assertFalse(decision.allow)
        self.assertEqual(decision.action, "rest")
        self.assertGreaterEqual(decision.rest_seconds, 10)

    def test_face_missing(self) -> None:
        decision = self.agent.evaluate(agent_ctx(focus=0, face_found=False))
        self.assertFalse(decision.allow)
        self.assertEqual(decision.action, "face_missing")

    def test_fatigue(self) -> None:
        decision = self.agent.evaluate(
            agent_ctx(focus=80, elapsed_seconds=600, blink_rate=45)
        )
        self.assertEqual(decision.action, "fatigue")

    def test_hint_recommendation(self) -> None:
        decision = self.agent.evaluate(agent_ctx(focus=80, wrong_in_row=2))
        self.assertEqual(decision.recommended_item, "hint")

    def test_revive_recommendation(self) -> None:
        decision = self.agent.evaluate(agent_ctx(focus=50, lives=1))
        self.assertEqual(decision.recommended_item, "revive")

    def test_perfect_bonus(self) -> None:
        decision = self.agent.evaluate(
            agent_ctx(phase="result", answered=10, correct=10, avg_focus=90)
        )
        self.assertAlmostEqual(decision.score_multiplier, 1.2)


class GameSessionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "test.db")
        self.user = self.db.ensure_user("测试用户")
        self.db.init_inventory(self.user.id)
        self.bank = WordBank()
        self.words = self.bank.level("cet4", 1, 5).words
        self.session = GameSession(
            db=self.db,
            user=self.user,
            bank="cet4",
            level_no=1,
            words=self.words,
            wordbank=self.bank,
            kind="level",
            agent=FocusCoachAgent(threshold=70),
            achievements=AchievementEngine(),
        )

    def tearDown(self) -> None:
        self.db.close()
        self.tmp.cleanup()

    def _focus(self, score: int = 90) -> None:
        self.session.update_focus(
            FocusReading(score=score, face_found=True, blink_rate=12, status="ok"),
            now=self.session.started_at + 1,
        )

    def test_memorize_then_quiz_flow(self) -> None:
        self._focus(90)
        self.assertEqual(self.session.phase, "memorize")
        for _ in range(5):
            self.assertTrue(self.session.reveal_memorize())
            self.session.advance_memorize()
        self.assertEqual(self.session.phase, "quiz")
        while self.session.question is not None and self.session.lives > 0:
            index = self.session.question.correct_index
            self.session.answer(index)
            self.session.advance_question()
        result = self.session.result
        self.assertIsNotNone(result)
        self.assertEqual(result.answered, 5)
        self.assertEqual(result.stars, 3)
        self.assertGreater(result.coins, 0)
        progress = self.db.progress_map(self.user.id, "cet4")
        self.assertEqual(progress[1].stars, 3)
        cards = self.db.card_map(self.user.id)
        self.assertEqual(len(cards), 5)
        self.assertEqual(self.db.due_count(self.user.id), 0)  # 次日才到期

    def test_wrong_answer_costs_life_and_requeues(self) -> None:
        self._focus(90)
        for _ in range(5):
            self.session.advance_memorize()
            self.session.memorize_revealed = True
        # 简化：直接进入测试阶段
        self.session._start_quiz(self.words)  # noqa: SLF001
        question = self.session.question
        self.assertIsNotNone(question)
        wrong_index = (question.correct_index + 1) % len(question.options)
        outcome = self.session.answer(wrong_index)
        self.assertFalse(outcome.correct)
        self.assertEqual(outcome.lives, 2)
        self.assertTrue(outcome.requeued)

    def test_focus_gate_blocks_reveal(self) -> None:
        self._focus(40)
        self.assertFalse(self.session.decision.allow)
        self.assertFalse(self.session.reveal_memorize())

    def test_distraction_penalty_cooldown(self) -> None:
        self.assertTrue(self.session.try_distraction_penalty())
        self.assertFalse(self.session.try_distraction_penalty())
        self.assertEqual(self.session.lives, 2)

    def test_hint_item(self) -> None:
        self._focus(90)
        for _ in range(5):
            self.session.reveal_memorize()
            self.session.advance_memorize()
        masked = self.session.use_hint()
        self.assertIsNotNone(masked)
        self.assertEqual(len(masked), 2)
        self.assertEqual(self.session.item_count("hint"), 2)


if __name__ == "__main__":
    unittest.main()
