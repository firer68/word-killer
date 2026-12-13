"""词库服务：加载 JSON 词库、按 50 关切分、生成干扰项。"""

from __future__ import annotations

import json
import random
from pathlib import Path

from .config import BANKS, DEFAULT_LEVEL_WORDS, LEVELS_PER_BANK, WORDS_PATH
from .models import LevelSpec, Word


class WordBank:
    """词库门面。词条按词频升序排列，越靠前越常见。"""

    def __init__(self, path: Path = WORDS_PATH) -> None:
        if not path.exists():
            raise FileNotFoundError(f"词库文件不存在: {path}")
        payload = json.loads(path.read_text(encoding="utf-8"))
        self.meta = payload.get("meta", {})
        self._words: list[Word] = []
        for item in payload["words"]:
            self._words.append(
                Word(
                    word=item["w"],
                    phonetic=item.get("p", ""),
                    meaning=item["t"],
                    banks=tuple(item.get("b", [])),
                    rank=item.get("r", 10 ** 9),
                    wid=item.get("id", 0),
                )
            )
        self._index = {w.word: w for w in self._words}
        self._by_bank: dict[str, list[Word]] = {bank: [] for bank in BANKS}
        for word in self._words:
            for bank in word.banks:
                if bank in self._by_bank:
                    self._by_bank[bank].append(word)
        for bank in self._by_bank:
            self._by_bank[bank].sort(key=lambda w: (w.rank, w.word))
        self._rng = random.Random()

    # ------------------------------------------------------------------ 查询
    def bank_words(self, bank: str) -> list[Word]:
        return self._by_bank.get(bank, [])

    def bank_size(self, bank: str) -> int:
        return len(self.bank_words(bank))

    def total_words(self) -> int:
        return len(self._words)

    def coverage(self) -> int:
        """四六级/考研/雅思/托福覆盖的去重词数。"""
        key_banks = ("cet4", "cet6", "kaoyan", "ielts", "toefl")
        return len({w.word for bank in key_banks for w in self.bank_words(bank)})

    def lookup(self, word: str) -> Word | None:
        return self._index.get(word)

    def levels_available(self, bank: str, size: int = DEFAULT_LEVEL_WORDS) -> int:
        count = len(self.bank_words(bank)) // max(1, size)
        return max(1, min(LEVELS_PER_BANK, count))

    def level(self, bank: str, number: int, size: int = DEFAULT_LEVEL_WORDS) -> LevelSpec:
        words = self.bank_words(bank)
        size = max(1, size)
        start = (number - 1) * size
        chunk = words[start:start + size]
        return LevelSpec(bank=bank, number=number, words=chunk)

    # ------------------------------------------------------------------ 题目
    def distractors(self, word: Word, bank: str, count: int = 3) -> list[Word]:
        """生成与正确答案不同的干扰释义，优先选择长度接近的词。"""
        pool = [w for w in self.bank_words(bank)
                if w.word != word.word and w.meaning != word.meaning]
        if len(pool) < count:
            pool = [w for w in self._words
                    if w.word != word.word and w.meaning != word.meaning]
        self._rng.shuffle(pool)
        pool.sort(key=lambda w: abs(len(w.meaning) - len(word.meaning)))
        shortlist = pool[: max(count * 4, 12)]
        self._rng.shuffle(shortlist)
        chosen, seen = [], set()
        for candidate in shortlist:
            key = candidate.meaning[:12]
            if key in seen:
                continue
            seen.add(key)
            chosen.append(candidate)
            if len(chosen) == count:
                break
        return chosen

    def random_words(self, bank: str, count: int) -> list[Word]:
        pool = self.bank_words(bank)
        if count >= len(pool):
            return list(pool)
        return self._rng.sample(pool, count)

    def words_by_names(self, names: list[str]) -> list[Word]:
        return [self._index[n] for n in names if n in self._index]

    def summary(self) -> dict[str, int]:
        return {bank: self.bank_size(bank) for bank in BANKS}
