"""规则型智能体：专注度教练。

感知：专注度分数、眨眼频率、连续低专注时长、连击、错误、生命值、待复习数。
决策：见 RULES 中的分支，每个分支都有明确触发条件、动作与解释，
      既驱动游戏解锁，也通过界面上的「智能体」面板向用户解释原因。
"""

from __future__ import annotations

from ..config import (
    AGENT_LOW_SECONDS,
    AGENT_MIN_FOCUS,
    AGENT_REST_SECONDS,
    AGENT_WARN_FOCUS,
)
from ..models import AgentContext, AgentDecision


class FocusCoachAgent:
    """专注度教练智能体（规则型，≥3 个决策分支）。"""

    name = "专注教练"

    def __init__(self, threshold: int = AGENT_MIN_FOCUS) -> None:
        self.threshold = threshold
        self._last_key = ""
        self._last_ts = 0.0

    # ------------------------------------------------------------------ 决策
    def evaluate(self, ctx: AgentContext) -> AgentDecision:
        if ctx.phase == "result":
            return self._rule_reward(ctx)

        candidates: list[AgentDecision] = [self._rule_focus_gate(ctx)]

        if ctx.low_focus_seconds >= AGENT_LOW_SECONDS:
            candidates.append(self._rule_rest(ctx))
        if not ctx.face_found:
            candidates.append(self._rule_face_missing(ctx))
        if ctx.elapsed_seconds >= 480 and (ctx.blink_rate >= 40 or ctx.avg_focus < 65):
            candidates.append(self._rule_fatigue(ctx))

        decision = max(candidates, key=lambda d: d.priority)

        if ctx.wrong_in_row >= 2 and decision.recommended_item is None:
            decision.recommended_item = "hint"
            decision.reason += "；连续答错，建议使用提示"
        if ctx.lives == 1 and ctx.focus < 60 and decision.recommended_item is None:
            decision.recommended_item = "revive"
            decision.reason += "；仅剩一颗心，可准备复活道具"
        if ctx.due_reviews >= 15 and decision.action not in ("rest", "fatigue"):
            decision.message = f"{decision.message}｜另有 {ctx.due_reviews} 个词到期，建议课后复习"
        return decision

    # ------------------------------------------------------------------ 规则
    def _rule_focus_gate(self, ctx: AgentContext) -> AgentDecision:
        if ctx.focus >= self.threshold:
            return AgentDecision(
                rule="R1-专注解锁",
                action="unlock",
                message=f"专注度 {ctx.focus}，卡片已解锁，可以点击",
                allow=True,
                priority=80,
                reason=f"专注度 ≥ 阈值 {self.threshold}",
            )
        if ctx.focus >= AGENT_WARN_FOCUS:
            return AgentDecision(
                rule="R1-专注解锁",
                action="focus_warn",
                message=f"专注度 {ctx.focus}，还差一点，卡片暂时变暗",
                allow=False,
                priority=80,
                reason=f"专注度低于阈值 {self.threshold}，进入警告区",
            )
        return AgentDecision(
            rule="R1-专注解锁",
            action="focus_block",
            message=f"专注度 {ctx.focus}，注意力涣散，卡片已锁定",
            allow=False,
            priority=80,
            reason="专注度低于 55，判定为分心状态",
        )

    def _rule_rest(self, ctx: AgentContext) -> AgentDecision:
        return AgentDecision(
            rule="R2-休息干预",
            action="rest",
            message=f"已连续 {int(ctx.low_focus_seconds)} 秒注意力不足，先做 {AGENT_REST_SECONDS} 秒深呼吸",
            allow=False,
            priority=100,
            rest_seconds=AGENT_REST_SECONDS,
            reason="连续低专注超过阈值，记忆编码效率低，继续答题收益很小",
        )

    def _rule_face_missing(self, ctx: AgentContext) -> AgentDecision:
        return AgentDecision(
            rule="R3-人脸丢失",
            action="face_missing",
            message="看不到你的脸，请正对屏幕再继续",
            allow=False,
            priority=90,
            reason="摄像头未检测到人脸，无法判定专注度",
        )

    def _rule_fatigue(self, ctx: AgentContext) -> AgentDecision:
        return AgentDecision(
            rule="R4-疲劳检测",
            action="fatigue",
            message="学习已超过 8 分钟且眨眼频繁，建议休息 1 分钟",
            allow=True,
            priority=85,
            rest_seconds=60,
            reason="时长与眨眼频率同时超限，判断为视疲劳",
        )

    def _rule_reward(self, ctx: AgentContext) -> AgentDecision:
        accuracy = ctx.correct / ctx.answered if ctx.answered else 0.0
        if accuracy >= 1.0 and ctx.avg_focus >= 85:
            return AgentDecision(
                rule="R5-满分奖励",
                action="bonus",
                message="全程高专注且全对，本次得分 ×1.2",
                allow=True,
                priority=60,
                score_multiplier=1.2,
                reason="正确率 100% 且平均专注 ≥ 85",
            )
        if ctx.avg_focus >= 85:
            return AgentDecision(
                rule="R5-专注加成",
                action="bonus",
                message="全程保持高专注，本次金币 +20%",
                allow=True,
                priority=60,
                score_multiplier=1.1,
                reason="平均专注 ≥ 85，给予专注加成",
            )
        return AgentDecision(
            rule="R5-结算",
            action="settle",
            message="本次结算完成",
            allow=True,
            priority=10,
            reason="常规结算",
        )

    # ------------------------------------------------------------------ 节流
    def should_emit(self, decision: AgentDecision, now: float) -> bool:
        """相同决策 8 秒内只播报/记录一次，避免画面抖动。"""
        key = decision.action + decision.message
        if key != self._last_key or now - self._last_ts > 8:
            self._last_key = key
            self._last_ts = now
            return True
        return False
