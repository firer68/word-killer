"""从 ECDICT 词库构建本项目使用的 JSON 词库。

用法:
    python tools/build_words.py build_cache/ecdict.csv data/words.json

ECDICT 词条 tag 字段取值: zk 中考 / gk 高考 / cet4 / cet6 / ky 考研 / ielts / toefl
输出字段: w 单词, p 音标, t 中文释义, b 所属词库列表, r 词频排名(越小越常见)
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

# 词库标识 -> ECDICT tag
BANK_TAGS = {
    "junior": "zk",
    "senior": "gk",
    "cet4": "cet4",
    "cet6": "cet6",
    "kaoyan": "ky",
    "ielts": "ielts",
    "toefl": "toefl",
}

WORD_PATTERN = re.compile(r"^[a-z][a-z'\-]*$")


def clean_translation(text: str) -> str:
    """把 ECDICT 的多行释义压缩成适合卡片展示的一行短释义。"""
    lines = [ln.strip() for ln in text.replace("\\n", "\n").split("\n")]
    lines = [ln for ln in lines if ln and not ln.startswith("[")]
    if not lines:
        return ""
    first = lines[0]
    first = re.sub(r"\s+", " ", first).strip(" ;；")
    if len(first) > 70:
        first = first[:70].rstrip(" ;；,，") + "…"
    return first


def main() -> None:
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "build_cache/ecdict.csv")
    dst = Path(sys.argv[2] if len(sys.argv) > 2 else "data/words.json")

    words: dict[str, dict] = {}
    with src.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            word = (row["word"] or "").strip().lower()
            if not WORD_PATTERN.match(word) or len(word) < 2:
                continue
            tags = set((row["tag"] or "").split())
            banks = [bank for bank, tag in BANK_TAGS.items() if tag in tags]
            if not banks:
                continue
            trans = clean_translation(row["translation"] or row["definition"] or "")
            if not trans:
                continue
            try:
                freq = int(row["frq"] or 0) or int(row["bnc"] or 0) or 10**9
            except ValueError:
                freq = 10**9
            if word in words:
                words[word]["b"] = sorted(set(words[word]["b"]) | set(banks))
                continue
            words[word] = {
                "w": word,
                "p": (row["phonetic"] or "").strip(),
                "t": trans,
                "b": banks,
                "r": freq,
            }

    items = sorted(words.values(), key=lambda it: (it["r"], it["w"]))
    for idx, it in enumerate(items, start=1):
        it["id"] = idx

    per_bank = {bank: sum(1 for it in items if bank in it["b"]) for bank in BANK_TAGS}
    payload = {
        "meta": {
            "source": "ECDICT (https://github.com/skywind3000/ECDICT)",
            "total": len(items),
            "per_bank": per_bank,
        },
        "words": items,
    }
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("总词条:", len(items))
    for bank, cnt in per_bank.items():
        print(f"  {bank}: {cnt}")
    print("输出:", dst, dst.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
