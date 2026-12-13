"""成就系统：定义成就，并根据学习数据计算进度与解锁状态。"""

from __future__ import annotations

from dataclasses import dataclass

from .models import Achievement


@dataclass(frozen=True)
class AchievementDef:
    code: str
    title: str
    description: str
    target: float
    unit: str
    icon: str


ACHIEVEMENT_DEFS: tuple[AchievementDef, ...] = (
    AchievementDef("first_clear", "初次通关", "完成任意一关", 1, "关", "★"),
    AchievementDef("star3", "三星学者", "累计获得 5 个三星关卡", 5, "关", "☆"),
    AchievementDef("streak3", "三日不辍", "连续打卡 3 天", 3, "天", "◆"),
    AchievementDef("streak7", "七日精进", "连续打卡 7 天", 7, "天", "◆"),
    AchievementDef("words100", "百词斩获", "累计学习 100 个词", 100, "词", "✦"),
    AchievementDef("words1000", "千词之路", "累计学习 1000 个词", 1000, "词", "✦"),
    AchievementDef("focus90", "心流时刻", "单次学习平均专注度达到 90", 90, "分", "◉"),
    AchievementDef("combo10", "连击十连", "单次闯关连续答对 10 题", 10, "题", "✚"),
    AchievementDef("review100", "记忆守夜人", "累计完成 100 次复习作答", 100, "次", "◈"),
    AchievementDef("perfect3", "满分传说", "满分通关 3 个关卡", 3, "关", "♛"),
)


class AchievementEngine:
    """根据统计数据评估成就，返回本次新解锁的成就。"""

    def __init__(self, defs: tuple[AchievementDef, ...] = ACHIEVEMENT_DEFS) -> None:
        self.defs = defs

    def metrics(self, db, user_id: int) -> dict[str, float]:
        user = db.get_user(user_id)
        life = db.lifetime(user_id)
        return {
            "first_clear": float(db.cleared_levels(user_id)),
            "star3": float(sum(1 for row in db.level_rows(user_id) if row["stars"] >= 3)),
            "streak3": float(user.streak_days),
            "streak7": float(user.streak_days),
            "words100": float(life["words"]),
            "words1000": float(life["words"]),
            "focus90": float(life["avg_focus"]),
            "combo10": float(db.max_combo(user_id)),
            "review100": float(db.review_answered(user_id)),
            "perfect3": float(db.perfect_levels(user_id)),
        }

    def evaluate(self, db, user_id: int) -> list[Achievement]:
        metrics = self.metrics(db, user_id)
        stored = db.achievement_rows(user_id)
        newly: list[Achievement] = []
        for definition in self.defs:
            value = metrics.get(definition.code, 0.0)
            progress = min(1.0, value / definition.target) if definition.target else 0.0
            old_unlocked, _ = stored.get(definition.code, (None, 0.0))
            unlocked = value >= definition.target
            db.save_achievement(user_id, definition.code, progress, unlocked)
            if unlocked and not old_unlocked:
                newly.append(self.to_model(definition, progress))
        return newly

    def snapshot(self, db, user_id: int) -> list[tuple[Achievement, float, bool]]:
        metrics = self.metrics(db, user_id)
        stored = db.achievement_rows(user_id)
        result = []
        for definition in self.defs:
            value = metrics.get(definition.code, 0.0)
            progress = min(1.0, value / definition.target) if definition.target else 0.0
            unlocked = bool(stored.get(definition.code, (None, 0.0))[0])
            result.append((self.to_model(definition, progress), progress, unlocked))
        return result

    @staticmethod
    def to_model(definition: AchievementDef, progress: float) -> Achievement:
        return Achievement(
            code=definition.code,
            title=definition.title,
            description=definition.description,
            target=definition.target,
            unit=definition.unit,
            icon=definition.icon,
        )
