"""规则型单词学习陪练。

纯逻辑模块，不依赖 tkinter，便于单独测试。提供查词、出题考词、造句引导、
学习建议和帮助；所有回复基于本机词库与真实学习数据，完全离线可用。
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass
from typing import Callable, Optional

from .config import BANKS
from .wordbank import WordBank


@dataclass
class ChatReply:
    """一条陪练回复。action 为页面可执行的快捷跳转。"""

    text: str
    action: Optional[str] = None  # "review" | "level" | None
    action_label: str = ""


HELP_TEXT = (
    "我能帮你这些：\n"
    "· 查词：直接输入单词，或「abandon 什么意思」\n"
    "· 考我：我说中文释义，你猜英文单词\n"
    "· 造句：输入「造句 abandon」，看用法引导\n"
    "· 建议：输入「学习建议」，看你的进度和目标\n"
    "· 跳过：答题时输入「跳过」退出当前题"
)

_GREETINGS = ("你好", "您好", "嗨", "hi", "hello", "hey", "在吗")
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\-]*")
_QUIZ_WORDS = ("考我", "出题", "考考", "来一道", "测试", "小测", "quiz")
_ADVICE_WORDS = ("建议", "学得怎么样", "学习情况", "进度", "怎么样", "计划", "复习什么", "该学")


class ChatBot:
    """有状态的规则陪练：答题时会记住当前题目，等待用户作答。"""

    def __init__(self, bank: WordBank, context: Callable[[], dict]) -> None:
        self.bank = bank
        self._context = context
        self._quiz: Optional[dict] = None
        self._correct_streak = 0
        self._rng = random.Random()

    # ------------------------------------------------------------------ 公开接口
    def reply(self, message: str) -> ChatReply:
        text = (message or "").strip()
        if not text:
            return ChatReply("说点什么吧，我来陪你练词。")

        # 答题中：任何输入都先当作答案，除非明确跳过
        if self._quiz is not None:
            return self._answer_quiz(text)

        low = text.lower()
        if low in ("帮助", "help", "?", "？", "能做什么", "功能"):
            return ChatReply(HELP_TEXT)
        if any(w in low for w in _QUIZ_WORDS):
            return self._new_quiz()
        if any(w in low for w in _ADVICE_WORDS):
            return self._advice()
        if "造句" in text:
            return self._make_sentence(text)
        if any(g == low or low.startswith(g) for g in _GREETINGS):
            return ChatReply("你好！我是你的单词陪练，离线也能陪你练。\n"
                             "试试「考我」来一道题，或直接输入一个单词查意思。")

        # 查词：优先取能在词库里查到的英文词
        for token in _WORD_RE.findall(text):
            found = self.bank.lookup(token.lower())
            if found is not None:
                return self._lookup_reply(found)

        return ChatReply("我没太理解。试试「考我」来一道题，或直接输入一个英文单词查意思；"
                         "输入「帮助」看全部功能。")

    @property
    def in_quiz(self) -> bool:
        return self._quiz is not None

    # ------------------------------------------------------------------ 查词
    def _lookup_reply(self, word) -> ChatReply:
        banks = [BANKS[b]["name"] for b in word.banks if b in BANKS]
        lines = [f"{word.word}  {word.display_phonetic}".rstrip()]
        lines.append(f"释义：{word.meaning}")
        if banks:
            lines.append("词库：" + "、".join(banks))
        lines.append(f"词频排名：第 {word.rank} 名（越靠前越常用）")
        return ChatReply("\n".join(lines))

    # ------------------------------------------------------------------ 出题
    def _new_quiz(self) -> ChatReply:
        ctx = self._context()
        bank = ctx.get("bank", "cet4")
        pool = self.bank.bank_words(bank)
        if not pool:
            return ChatReply("当前词库没有可用单词，去设置换一个词库试试。")
        word = self._rng.choice(pool)
        self._quiz = {"word": word, "bank": bank}
        hint = word.word[0] if word.word else "?"
        return ChatReply(
            "来，猜一个词。\n"
            f"中文释义：{word.meaning}\n"
            f"提示：首字母 {hint}，共 {len(word.word)} 个字母。\n"
            "直接输入英文单词作答，输入「跳过」换一题。"
        )

    def _answer_quiz(self, text: str) -> ChatReply:
        quiz = self._quiz
        word = quiz["word"]
        low = text.strip().lower()

        if low in ("跳过", "换一题", "不会", "跳过这题", "pass"):
            self._quiz = None
            self._correct_streak = 0
            return ChatReply(f"这道题的答案是 {word.word}（{word.meaning}）。\n"
                             "输入「考我」继续。")

        if low == word.word.lower():
            self._quiz = None
            self._correct_streak += 1
            praise = "答对了！" if self._correct_streak < 3 else f"连对 {self._correct_streak} 题，厉害！"
            return ChatReply(f"{praise}\n{word.word} {word.display_phonetic}\n"
                             f"释义：{word.meaning}\n输入「考我」再来一题。")

        self._correct_streak = 0
        return ChatReply(f"不太对，再想想。\n"
                         f"你输入的是「{text}」。\n"
                         f"提示：首字母 {word.word[0]}，共 {len(word.word)} 个字母。\n"
                         "直接输入英文单词，或「跳过」看答案。")

    # ------------------------------------------------------------------ 造句
    def _make_sentence(self, text: str) -> ChatReply:
        for token in _WORD_RE.findall(text):
            word = self.bank.lookup(token.lower())
            if word is not None:
                return ChatReply(
                    f"用 {word.word} 造个句子吧！\n"
                    f"它的意思是「{word.meaning}」，{word.display_phonetic}\n"
                    "写好后对照释义自查：句意是否贴合、搭配是否自然。\n"
                    "（本地陪练暂不能自动批改句子，但会把用法要点摆给你。）"
                )
        return ChatReply("告诉我具体哪个词，比如「造句 abandon」。")

    # ------------------------------------------------------------------ 学习建议
    def _advice(self) -> ChatReply:
        ctx = self._context()
        s = ctx.get("summary", {})
        bank = ctx.get("bank", "cet4")
        name = BANKS.get(bank, {}).get("name", bank)
        next_level = ctx.get("next_level", 1)
        due = int(s.get("due", 0))
        streak = int(s.get("streak", 0))
        acc = float(s.get("accuracy", 0.0))
        learned = int(s.get("learned", 0))

        if due > 0:
            return ChatReply(
                f"你现在有 {due} 个单词到了复习窗口，建议先清掉再闯关。\n"
                f"目前累计认识 {learned} 个词，正确率 {acc * 100:.0f}%。\n"
                "复习完可以去练下一关。",
                action="review", action_label="去复习",
            )
        if streak == 0:
            return ChatReply(
                "今天还没开始学习。保持专注 3 分钟，先拿下第 1 关吧。\n"
                f"当前词库：{name}。",
                action="level", action_label="去闯关",
            )
        return ChatReply(
            f"已连续学习 {streak} 天，累计认识 {learned} 个词，正确率 {acc * 100:.0f}%。\n"
            f"状态不错，建议继续 {name} 第 {next_level} 关。",
            action="level", action_label="去闯关",
        )
