"""SQLite 持久化层：所有学习数据、进度、日志均落盘保存。"""

from __future__ import annotations

import csv
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable, Optional

from .config import BANKS, DB_PATH, ITEMS, LEVELS_PER_BANK
from .models import (
    Achievement,
    AgentDecision,
    CardState,
    DailyStat,
    LeaderboardEntry,
    LevelProgress,
    UserProfile,
    now_str,
    today_str,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    current_bank TEXT NOT NULL DEFAULT 'cet4',
    focus_mode TEXT NOT NULL DEFAULT 'camera',
    focus_threshold INTEGER NOT NULL DEFAULT 70,
    level_word_count INTEGER NOT NULL DEFAULT 20,
    sound INTEGER NOT NULL DEFAULT 1,
    coins INTEGER NOT NULL DEFAULT 0,
    total_seconds INTEGER NOT NULL DEFAULT 0,
    streak_days INTEGER NOT NULL DEFAULT 0,
    last_study_date TEXT
);
CREATE TABLE IF NOT EXISTS progress(
    user_id INTEGER NOT NULL,
    bank TEXT NOT NULL,
    level_no INTEGER NOT NULL,
    stars INTEGER NOT NULL DEFAULT 0,
    best_score INTEGER NOT NULL DEFAULT 0,
    best_accuracy REAL NOT NULL DEFAULT 0,
    completed_at TEXT,
    PRIMARY KEY(user_id, bank, level_no)
);
CREATE TABLE IF NOT EXISTS cards(
    user_id INTEGER NOT NULL,
    word TEXT NOT NULL,
    bank TEXT NOT NULL,
    stage INTEGER NOT NULL DEFAULT 0,
    due_date TEXT,
    last_result INTEGER,
    right_count INTEGER NOT NULL DEFAULT 0,
    wrong_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT,
    PRIMARY KEY(user_id, word)
);
CREATE TABLE IF NOT EXISTS sessions(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    bank TEXT,
    level_no INTEGER,
    kind TEXT NOT NULL,
    started_at TEXT,
    ended_at TEXT,
    seconds INTEGER NOT NULL DEFAULT 0,
    answered INTEGER NOT NULL DEFAULT 0,
    correct INTEGER NOT NULL DEFAULT 0,
    score INTEGER NOT NULL DEFAULT 0,
    avg_focus REAL NOT NULL DEFAULT 0,
    max_combo INTEGER NOT NULL DEFAULT 0,
    stars INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS answers(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    word TEXT,
    bank TEXT,
    correct INTEGER NOT NULL,
    focus REAL NOT NULL DEFAULT 0,
    ts TEXT
);
CREATE TABLE IF NOT EXISTS daily(
    user_id INTEGER NOT NULL,
    day TEXT NOT NULL,
    words INTEGER NOT NULL DEFAULT 0,
    seconds INTEGER NOT NULL DEFAULT 0,
    answered INTEGER NOT NULL DEFAULT 0,
    correct INTEGER NOT NULL DEFAULT 0,
    focus_sum REAL NOT NULL DEFAULT 0,
    focus_n INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(user_id, day)
);
CREATE TABLE IF NOT EXISTS achievements(
    user_id INTEGER NOT NULL,
    code TEXT NOT NULL,
    unlocked_at TEXT,
    progress REAL NOT NULL DEFAULT 0,
    PRIMARY KEY(user_id, code)
);
CREATE TABLE IF NOT EXISTS inventory(
    user_id INTEGER NOT NULL,
    item TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(user_id, item)
);
CREATE TABLE IF NOT EXISTS agent_log(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    session_id INTEGER,
    ts TEXT,
    rule TEXT,
    action TEXT,
    reason TEXT,
    focus REAL,
    message TEXT
);
CREATE TABLE IF NOT EXISTS leaderboard(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    scope TEXT NOT NULL,
    weekly_score INTEGER NOT NULL,
    avatar TEXT
);
"""

# 离线演示用的榜单数据（无服务器时保证排行榜可用）
SEED_PLAYERS = [
    ("林一舟", "global", 9860), ("陈默", "global", 9240), ("许知远", "global", 8870),
    ("Zoe", "global", 8420), ("王一帆", "global", 8010), ("苏晚", "global", 7730),
    ("Nemo", "global", 7390), ("李森", "global", 7020), ("顾南", "global", 6680),
    ("孟星野", "global", 6310), ("Lily", "global", 6020), ("周与安", "global", 5680),
    ("Ken", "global", 5270), ("白露", "global", 4890), ("沈迟", "global", 4410),
    ("杨帆", "global", 3980), ("Ivy", "global", 3560), ("何遇", "global", 3120),
    ("温言", "global", 2780), ("宋亦然", "global", 2340),
    ("阿澈", "friend", 4120), ("小满", "friend", 3560), ("Kevin", "friend", 2980),
    ("叶子", "friend", 2410), ("程程", "friend", 1860), ("刘星", "friend", 1420),
    ("木木", "friend", 980), ("Tina", "friend", 620),
]


class Database:
    """数据库门面，集中提供各实体的读写方法。"""

    def __init__(self, path: Path = DB_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.conn = sqlite3.connect(str(path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()
        self._seed_leaderboard()

    # ------------------------------------------------------------------ 用户
    def ensure_user(self, name: str = "学习者") -> UserProfile:
        row = self.conn.execute("SELECT * FROM users WHERE name=?", (name,)).fetchone()
        if row is None:
            self.conn.execute(
                "INSERT INTO users(name, created_at) VALUES(?,?)", (name, now_str())
            )
            self.conn.commit()
            row = self.conn.execute("SELECT * FROM users WHERE name=?", (name,)).fetchone()
        return self._user_from_row(row)

    def _user_from_row(self, row: sqlite3.Row) -> UserProfile:
        return UserProfile(
            id=row["id"],
            name=row["name"],
            current_bank=row["current_bank"],
            focus_mode=row["focus_mode"],
            focus_threshold=row["focus_threshold"],
            level_word_count=row["level_word_count"],
            sound=bool(row["sound"]),
            coins=row["coins"],
            total_seconds=row["total_seconds"],
            streak_days=row["streak_days"],
            last_study_date=row["last_study_date"],
        )

    def get_user(self, user_id: int) -> UserProfile:
        row = self.conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return self._user_from_row(row)

    def update_user(self, user_id: int, **fields) -> None:
        allowed = {
            "current_bank", "focus_mode", "focus_threshold", "level_word_count",
            "sound", "coins", "total_seconds", "streak_days", "last_study_date",
        }
        keys = [k for k in fields if k in allowed]
        if not keys:
            return
        assignments = ", ".join(f"{k}=?" for k in keys)
        values = [fields[k] for k in keys]
        if "sound" in fields:
            values[keys.index("sound")] = 1 if fields["sound"] else 0
        values.append(user_id)
        self.conn.execute(f"UPDATE users SET {assignments} WHERE id=?", values)
        self.conn.commit()

    def reset_user(self, user_id: int) -> None:
        for table in ("progress", "cards", "sessions", "answers", "daily",
                      "achievements", "inventory", "agent_log"):
            self.conn.execute(f"DELETE FROM {table} WHERE user_id=?", (user_id,))
        self.conn.execute(
            "UPDATE users SET coins=0, total_seconds=0, streak_days=0, "
            "last_study_date=NULL WHERE id=?",
            (user_id,),
        )
        self.conn.commit()
        self.init_inventory(user_id)

    # ------------------------------------------------------------------ 关卡
    def progress_map(self, user_id: int, bank: str) -> dict[int, LevelProgress]:
        rows = self.conn.execute(
            "SELECT * FROM progress WHERE user_id=? AND bank=?", (user_id, bank)
        ).fetchall()
        result = {}
        for row in rows:
            result[row["level_no"]] = LevelProgress(
                bank=bank,
                level_no=row["level_no"],
                stars=row["stars"],
                best_score=row["best_score"],
                best_accuracy=row["best_accuracy"],
            )
        return result

    def best_progress(self, user_id: int) -> dict[str, int]:
        """各词库已通关（≥1 星）的最大关卡号。"""
        rows = self.conn.execute(
            "SELECT bank, MAX(level_no) AS mx FROM progress "
            "WHERE user_id=? AND stars>0 GROUP BY bank",
            (user_id,),
        ).fetchall()
        return {row["bank"]: row["mx"] for row in rows}

    def save_progress(self, user_id: int, bank: str, level_no: int,
                      stars: int, score: int, accuracy: float) -> None:
        row = self.conn.execute(
            "SELECT * FROM progress WHERE user_id=? AND bank=? AND level_no=?",
            (user_id, bank, level_no),
        ).fetchone()
        if row is None:
            self.conn.execute(
                "INSERT INTO progress(user_id,bank,level_no,stars,best_score,"
                "best_accuracy,completed_at) VALUES(?,?,?,?,?,?,?)",
                (user_id, bank, level_no, stars, score, accuracy, now_str()),
            )
        else:
            self.conn.execute(
                "UPDATE progress SET stars=MAX(stars,?), best_score=MAX(best_score,?),"
                " best_accuracy=MAX(best_accuracy,?), completed_at=? "
                "WHERE user_id=? AND bank=? AND level_no=?",
                (stars, score, accuracy, now_str(), user_id, bank, level_no),
            )
        self.conn.commit()

    def cleared_levels(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS c FROM progress WHERE user_id=? AND stars>0", (user_id,)
        ).fetchone()
        return row["c"]

    # ------------------------------------------------------------------ 记忆卡
    def card_map(self, user_id: int) -> dict[str, CardState]:
        rows = self.conn.execute("SELECT * FROM cards WHERE user_id=?", (user_id,)).fetchall()
        return {row["word"]: self._card_from_row(row) for row in rows}

    def _card_from_row(self, row: sqlite3.Row) -> CardState:
        return CardState(
            word=row["word"],
            bank=row["bank"],
            stage=row["stage"],
            due_date=row["due_date"],
            last_result=None if row["last_result"] is None else bool(row["last_result"]),
            right_count=row["right_count"],
            wrong_count=row["wrong_count"],
        )

    def save_card(self, user_id: int, card: CardState) -> None:
        self.conn.execute(
            "INSERT INTO cards(user_id,word,bank,stage,due_date,last_result,"
            "right_count,wrong_count,updated_at) VALUES(?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(user_id,word) DO UPDATE SET stage=excluded.stage,"
            "due_date=excluded.due_date,last_result=excluded.last_result,"
            "right_count=excluded.right_count,wrong_count=excluded.wrong_count,"
            "updated_at=excluded.updated_at",
            (
                user_id,
                card.word,
                card.bank,
                card.stage,
                card.due_date,
                None if card.last_result is None else int(card.last_result),
                card.right_count,
                card.wrong_count,
                now_str(),
            ),
        )
        self.conn.commit()

    def due_cards(self, user_id: int, limit: int = 100) -> list[CardState]:
        rows = self.conn.execute(
            "SELECT * FROM cards WHERE user_id=? AND due_date IS NOT NULL "
            "AND due_date<=? ORDER BY due_date, stage DESC LIMIT ?",
            (user_id, today_str(), limit),
        ).fetchall()
        return [self._card_from_row(row) for row in rows]

    def due_count(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS c FROM cards WHERE user_id=? AND due_date IS NOT NULL "
            "AND due_date<=?",
            (user_id, today_str()),
        ).fetchone()
        return row["c"]

    def learned_words(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS c FROM cards WHERE user_id=?", (user_id,)
        ).fetchone()
        return row["c"]

    # ------------------------------------------------------------------ 记录
    def create_session(self, user_id: int, bank: str, level_no: int, kind: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO sessions(user_id,bank,level_no,kind,started_at) VALUES(?,?,?,?,?)",
            (user_id, bank, level_no, kind, now_str()),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def finish_session(self, session_id: int, **fields) -> None:
        allowed = {"seconds", "answered", "correct", "score", "avg_focus",
                   "max_combo", "stars"}
        keys = [k for k in fields if k in allowed]
        if not keys:
            return
        assignments = ", ".join(f"{k}=?" for k in keys)
        values = [fields[k] for k in keys] + [now_str(), session_id]
        self.conn.execute(
            f"UPDATE sessions SET {assignments}, ended_at=? WHERE id=?", values
        )
        self.conn.commit()

    def add_answer(self, session_id: int, user_id: int, word: str, bank: str,
                   correct: bool, focus: float) -> None:
        self.conn.execute(
            "INSERT INTO answers(session_id,user_id,word,bank,correct,focus,ts) "
            "VALUES(?,?,?,?,?,?,?)",
            (session_id, user_id, word, bank, int(correct), focus, now_str()),
        )
        self.conn.commit()

    def bump_daily(self, user_id: int, words: int, seconds: int, answered: int,
                   correct: int, focus_sum: float, focus_n: int) -> None:
        self.conn.execute(
            "INSERT INTO daily(user_id,day,words,seconds,answered,correct,focus_sum,"
            "focus_n) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(user_id,day) DO UPDATE SET "
            "words=words+excluded.words, seconds=seconds+excluded.seconds,"
            "answered=answered+excluded.answered, correct=correct+excluded.correct,"
            "focus_sum=focus_sum+excluded.focus_sum, focus_n=focus_n+excluded.focus_n",
            (user_id, today_str(), words, seconds, answered, correct, focus_sum, focus_n),
        )
        self.conn.commit()

    def touch_streak(self, user_id: int) -> int:
        """更新连续打卡天数并返回最新值。"""
        user = self.get_user(user_id)
        today = date.today()
        if user.last_study_date == today.isoformat():
            return user.streak_days
        streak = 1
        if user.last_study_date:
            try:
                last = date.fromisoformat(user.last_study_date)
                if (today - last).days == 1:
                    streak = user.streak_days + 1
            except ValueError:
                streak = 1
        self.update_user(user_id, streak_days=streak, last_study_date=today.isoformat())
        return streak

    def daily_stats(self, user_id: int, days: int = 14) -> list[DailyStat]:
        start = (date.today() - timedelta(days=days - 1)).isoformat()
        rows = self.conn.execute(
            "SELECT * FROM daily WHERE user_id=? AND day>=? ORDER BY day",
            (user_id, start),
        ).fetchall()
        data = {
            row["day"]: DailyStat(
                day=row["day"], words=row["words"], seconds=row["seconds"],
                answered=row["answered"], correct=row["correct"],
                focus_sum=row["focus_sum"], focus_n=row["focus_n"],
            )
            for row in rows
        }
        result = []
        for offset in range(days - 1, -1, -1):
            day = (date.today() - timedelta(days=offset)).isoformat()
            result.append(data.get(day, DailyStat(day=day)))
        return result

    def lifetime(self, user_id: int) -> dict[str, float]:
        row = self.conn.execute(
            "SELECT COALESCE(SUM(words),0) AS words, COALESCE(SUM(answered),0) AS answered,"
            " COALESCE(SUM(correct),0) AS correct, COALESCE(SUM(seconds),0) AS seconds,"
            " COALESCE(SUM(focus_sum),0) AS fsum, COALESCE(SUM(focus_n),0) AS fn "
            "FROM daily WHERE user_id=?",
            (user_id,),
        ).fetchone()
        answered = row["answered"]
        return {
            "words": row["words"],
            "answered": answered,
            "correct": row["correct"],
            "seconds": row["seconds"],
            "accuracy": (row["correct"] / answered) if answered else 0.0,
            "avg_focus": (row["fsum"] / row["fn"]) if row["fn"] else 0.0,
            "sessions": self._session_count(user_id),
            "focus_seconds": row["seconds"],
        }

    def _session_count(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS c FROM sessions WHERE user_id=? AND ended_at IS NOT NULL",
            (user_id,),
        ).fetchone()
        return row["c"]

    def weekly_score(self, user_id: int) -> int:
        start = (date.today() - timedelta(days=6)).isoformat()
        row = self.conn.execute(
            "SELECT COALESCE(SUM(score),0) AS s FROM sessions WHERE user_id=? "
            "AND date(ended_at)>=?",
            (user_id, start),
        ).fetchone()
        return int(row["s"])

    def focus_trend(self, user_id: int, days: int = 14) -> list[float]:
        start = (date.today() - timedelta(days=days - 1)).isoformat()
        rows = self.conn.execute(
            "SELECT day, focus_sum, focus_n FROM daily WHERE user_id=? AND day>=? "
            "ORDER BY day",
            (user_id, start),
        ).fetchall()
        mapping = {row["day"]: (row["focus_sum"] / row["focus_n"] if row["focus_n"] else 0)
                   for row in rows}
        result = []
        for offset in range(days - 1, -1, -1):
            day = (date.today() - timedelta(days=offset)).isoformat()
            result.append(round(mapping.get(day, 0.0), 1))
        return result

    # ------------------------------------------------------------------ 道具
    def init_inventory(self, user_id: int) -> None:
        for item, (_, _, _, initial) in ITEMS.items():
            self.conn.execute(
                "INSERT OR IGNORE INTO inventory(user_id,item,count) VALUES(?,?,?)",
                (user_id, item, initial),
            )
        self.conn.commit()

    def inventory(self, user_id: int) -> dict[str, int]:
        self.init_inventory(user_id)
        rows = self.conn.execute(
            "SELECT item, count FROM inventory WHERE user_id=?", (user_id,)
        ).fetchall()
        return {row["item"]: row["count"] for row in rows}

    def set_item_count(self, user_id: int, item: str, count: int) -> None:
        self.conn.execute(
            "INSERT INTO inventory(user_id,item,count) VALUES(?,?,?) "
            "ON CONFLICT(user_id,item) DO UPDATE SET count=excluded.count",
            (user_id, item, max(0, count)),
        )
        self.conn.commit()

    # ------------------------------------------------------------------ 成就
    def achievement_rows(self, user_id: int) -> dict[str, tuple[Optional[str], float]]:
        rows = self.conn.execute(
            "SELECT code, unlocked_at, progress FROM achievements WHERE user_id=?",
            (user_id,),
        ).fetchall()
        return {row["code"]: (row["unlocked_at"], row["progress"]) for row in rows}

    def save_achievement(self, user_id: int, code: str, progress: float,
                         unlocked: bool) -> None:
        row = self.conn.execute(
            "SELECT unlocked_at FROM achievements WHERE user_id=? AND code=?",
            (user_id, code),
        ).fetchone()
        unlocked_at = row["unlocked_at"] if row else None
        if unlocked and not unlocked_at:
            unlocked_at = now_str()
        self.conn.execute(
            "INSERT INTO achievements(user_id,code,unlocked_at,progress) VALUES(?,?,?,?) "
            "ON CONFLICT(user_id,code) DO UPDATE SET unlocked_at=excluded.unlocked_at,"
            "progress=excluded.progress",
            (user_id, code, unlocked_at, progress),
        )
        self.conn.commit()

    def unlocked_achievements(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS c FROM achievements WHERE user_id=? AND unlocked_at IS NOT NULL",
            (user_id,),
        ).fetchone()
        return row["c"]

    # ------------------------------------------------------------------ 智能体
    def log_decision(self, user_id: int, session_id: Optional[int],
                     decision: AgentDecision, focus: float) -> None:
        self.conn.execute(
            "INSERT INTO agent_log(user_id,session_id,ts,rule,action,reason,focus,message) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (user_id, session_id, now_str(), decision.rule, decision.action,
             decision.reason, focus, decision.message),
        )
        self.conn.commit()

    def agent_logs(self, user_id: int, limit: int = 30) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM agent_log WHERE user_id=? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]

    # ------------------------------------------------------------------ 排行榜
    def _seed_leaderboard(self) -> None:
        row = self.conn.execute("SELECT COUNT(*) AS c FROM leaderboard").fetchone()
        if row["c"]:
            return
        self.conn.executemany(
            "INSERT INTO leaderboard(name,scope,weekly_score,avatar) VALUES(?,?,?,?)",
            [(name, scope, score, name[0]) for name, scope, score in SEED_PLAYERS],
        )
        self.conn.commit()

    def leaderboard(self, scope: str, user_name: str, my_score: int) -> list[LeaderboardEntry]:
        rows = self.conn.execute(
            "SELECT name, weekly_score, scope FROM leaderboard WHERE scope=? "
            "ORDER BY weekly_score DESC",
            (scope,),
        ).fetchall()
        entries = [
            LeaderboardEntry(name=row["name"], score=row["weekly_score"],
                             scope=row["scope"], avatar=row["name"][0])
            for row in rows
        ]
        entries.append(
            LeaderboardEntry(name=user_name, score=my_score, scope=scope,
                             is_me=True, avatar=user_name[0] if user_name else "我")
        )
        entries.sort(key=lambda e: (-e.score, e.name))
        return entries

    # ------------------------------------------------------------------ 导出
    def export_csv(self, user_id: int, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.writer(fh)
            writer.writerow(["日期", "学习词数", "学习秒数", "答题数", "正确数", "平均专注"])
            for stat in self.daily_stats(user_id, days=3650):
                writer.writerow([stat.day, stat.words, stat.seconds, stat.answered,
                                 stat.correct, round(stat.avg_focus, 1)])
        return path

    def level_rows(self, user_id: int) -> Iterable[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM progress WHERE user_id=? ORDER BY bank, level_no", (user_id,)
        ).fetchall()

    def max_combo(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COALESCE(MAX(max_combo),0) AS c FROM sessions WHERE user_id=?",
            (user_id,),
        ).fetchone()
        return int(row["c"])

    def perfect_levels(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS c FROM progress WHERE user_id=? AND best_accuracy>=0.999 "
            "AND stars>=3",
            (user_id,),
        ).fetchone()
        return int(row["c"])

    def banks_cleared(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(DISTINCT bank) AS c FROM progress WHERE user_id=? AND stars>0",
            (user_id,),
        ).fetchone()
        return int(row["c"])

    def review_answered(self, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COALESCE(SUM(a.answered),0) AS c FROM sessions a "
            "WHERE a.user_id=? AND a.kind='review' AND a.ended_at IS NOT NULL",
            (user_id,),
        ).fetchone()
        return int(row["c"])

    def total_levels(self) -> int:
        return len(BANKS) * LEVELS_PER_BANK

    def close(self) -> None:
        self.conn.close()
