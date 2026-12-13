"""学习统计服务：把数据库记录聚合成界面需要的指标与曲线数据。"""

from __future__ import annotations

from .config import BANKS
from .db import Database


class StatsService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def summary(self, user_id: int) -> dict[str, float]:
        user = self.db.get_user(user_id)
        life = self.db.lifetime(user_id)
        daily = self.db.daily_stats(user_id, days=7)
        today = daily[-1] if daily else None
        return {
            "coins": user.coins,
            "streak": user.streak_days,
            "total_seconds": user.total_seconds,
            "learned": self.db.learned_words(user_id),
            "lifetime_words": life["words"],
            "accuracy": life["accuracy"],
            "avg_focus": life["avg_focus"],
            "cleared": self.db.cleared_levels(user_id),
            "sessions": life["sessions"],
            "due": self.db.due_count(user_id),
            "today_words": today.words if today else 0,
            "today_minutes": round((today.seconds if today else 0) / 60, 1),
            "today_accuracy": today.accuracy if today else 0.0,
        }

    def trend(self, user_id: int, days: int = 14) -> dict:
        daily = self.db.daily_stats(user_id, days)
        return {
            "days": daily,
            "labels": [stat.day[5:] for stat in daily],
            "accuracy": [round(stat.accuracy * 100, 1) for stat in daily],
            "focus": [round(stat.avg_focus, 1) for stat in daily],
            "minutes": [round(stat.seconds / 60, 1) for stat in daily],
            "words": [stat.words for stat in daily],
        }

    def bank_overview(self, user_id: int) -> list[dict]:
        overview = []
        best = self.db.best_progress(user_id)
        for bank, info in BANKS.items():
            overview.append(
                {
                    "bank": bank,
                    "name": info["name"],
                    "desc": info["desc"],
                    "cleared": best.get(bank, 0),
                    "total": 50,
                }
            )
        return overview

    def focus_distribution(self, user_id: int, days: int = 7) -> list[tuple[str, int]]:
        """按专注度区间统计答题次数，用于分布条形图。"""
        from datetime import date, timedelta

        start = (date.today() - timedelta(days=days - 1)).isoformat()
        rows = self.db.conn.execute(
            "SELECT focus FROM answers WHERE user_id=? AND date(ts)>=?",
            (user_id, start),
        ).fetchall()
        buckets = {"<55": 0, "55-69": 0, "70-84": 0, "85+": 0}
        for row in rows:
            focus = row["focus"]
            if focus < 55:
                buckets["<55"] += 1
            elif focus < 70:
                buckets["55-69"] += 1
            elif focus < 85:
                buckets["70-84"] += 1
            else:
                buckets["85+"] += 1
        return list(buckets.items())
