"""把 docs/uml 下的 .puml 渲染为 PNG（使用 PlantUML 官方服务器）。

用法:
    python tools/render_uml.py
"""

from __future__ import annotations

import sys
import zlib
from pathlib import Path

import requests

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"


def encode(text: str) -> str:
    data = zlib.compress(text.encode("utf-8"))[2:-4]
    out = []
    for i in range(0, len(data), 3):
        b1 = data[i]
        b2 = data[i + 1] if i + 1 < len(data) else 0
        b3 = data[i + 2] if i + 2 < len(data) else 0
        out.append(ALPHABET[b1 >> 2])
        out.append(ALPHABET[((b1 & 0x3) << 4) | (b2 >> 4)])
        out.append(ALPHABET[((b2 & 0xF) << 2) | (b3 >> 6)])
        out.append(ALPHABET[b3 & 0x3F])
    return "".join(out)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    uml_dir = root / "docs" / "uml"
    for source in sorted(uml_dir.glob("*.puml")):
        text = source.read_text(encoding="utf-8")
        url = "https://www.plantuml.com/plantuml/png/" + encode(text)
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()
        target = source.with_suffix(".png")
        target.write_bytes(resp.content)
        print("rendered", target.name, len(resp.content) // 1024, "KB")
        if len(resp.content) < 3000:
            print("  警告：图片较小，可能渲染失败", resp.text[:200])


if __name__ == "__main__":
    sys.exit(main())
