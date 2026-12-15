"""全局配置：路径、词库信息、游戏常量。"""

from __future__ import annotations

import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    # 打包为 exe 后：数据库等可写数据放在 exe 同级 data 目录，词库随 exe 一起解包
    ROOT = Path(sys.executable).resolve().parent
    RESOURCE_ROOT = Path(getattr(sys, "_MEIPASS", ROOT))
else:
    ROOT = Path(__file__).resolve().parent.parent
    RESOURCE_ROOT = ROOT

DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "focusword.db"
WORDS_PATH = RESOURCE_ROOT / "data" / "words.json"
ASSET_DIR = RESOURCE_ROOT / "assets"
EXPORT_DIR = DATA_DIR / "export"

APP_NAME = "专注单词"
APP_SUBTITLE = "基于专注度的单词记忆闯关游戏"
APP_VERSION = "1.0.0"

# 词库顺序与展示信息
BANKS = {
    "junior": {"name": "中学", "desc": "中考核心词", "color": "#6B7F5B"},
    "senior": {"name": "高中", "desc": "高考大纲词", "color": "#5B7186"},
    "cet4": {"name": "四级", "desc": "CET-4 大纲词", "color": "#2E6B5E"},
    "cet6": {"name": "六级", "desc": "CET-6 大纲词", "color": "#7A5C82"},
    "kaoyan": {"name": "考研", "desc": "考研英语词", "color": "#8A5B3B"},
    "ielts": {"name": "雅思", "desc": "IELTS 词库", "color": "#3B6C8A"},
    "toefl": {"name": "托福", "desc": "TOEFL 词库", "color": "#8A6B3B"},
}

LEVELS_PER_BANK = 50          # 每个词库 50 关
DEFAULT_LEVEL_WORDS = 20      # 设计内容：每关 20 词（可在设置中改为 50）
FOCUS_THRESHOLD = 70          # 专注度门槛
DEFAULT_LIVES = 3             # 生命值
FOCUS_REFRESH_MS = 120        # 专注度刷新间隔（毫秒）

# 艾宾浩斯复习间隔（天）
EBBINGHAUS_DAYS = (1, 2, 4, 7, 15, 30)

# 道具：键 -> (名称, 说明, 金币价格, 初始数量)
ITEMS = {
    "hint": ("提示", "排除两个错误选项", 50, 3),
    "skip": ("跳过", "跳过当前题目", 80, 2),
    "revive": ("复活", "恢复一颗心，每关限一次", 150, 1),
}

# 智能体参数
AGENT_MIN_FOCUS = 70          # 解锁阈值
AGENT_WARN_FOCUS = 55         # 警告阈值
AGENT_LOW_SECONDS = 12        # 连续低专注触发休息
AGENT_REST_SECONDS = 20       # 建议休息时长

WEEKDAY_CN = ("一", "二", "三", "四", "五", "六", "日")
