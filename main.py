"""程序入口。

用法:
    python main.py                # 启动
    python main.py --user 张三    # 指定本地用户名
"""

from __future__ import annotations

import argparse

from wordfocus.ui.app import FocusWordApp


def main() -> None:
    parser = argparse.ArgumentParser(description="专注单词 · 基于专注度的单词记忆闯关游戏")
    parser.add_argument("--user", default="学习者", help="本地用户名（不同用户数据相互独立）")
    args = parser.parse_args()
    app = FocusWordApp(user_name=args.user)
    app.mainloop()


if __name__ == "__main__":
    main()
