#!/usr/bin/env python3
"""PostToolUse フック：ツールの結果が英語中心のとき、次の返事を日本語で書くよう念押しする。

英語の結果を読んだ直後に、返事まで英語になりやすいため。
念押しは additionalContext で、ツールの結果の横に入る。画面には出ない。

- 数え方は japanese-check.py と同じ。コード、URL、パスは数えない
- 英字が少ない結果、日本語が多い結果には何もしない
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

MIN_CHARS = 200  # 英字と日本語の文字がこれより少ない結果には念押ししない
MIN_RATIO = 0.3  # 日本語の文字の割合がこれ未満なら英語中心とみなす

REMINDER = (
    "このツールの結果は英語中心だった。ユーザーへの返事と、ツールの合間に書く文は、日本語で書く。"
    "コード、パス、URL、コマンド、ツールの名前は元の表記のままでよい"
)


def _load_check():
    path = Path(__file__).with_name("japanese-check.py")
    spec = importlib.util.spec_from_file_location("japanese_check", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _strings(obj) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, dict):
        return [s for v in obj.values() for s in _strings(v)]
    if isinstance(obj, list):
        return [s for v in obj for s in _strings(v)]
    return []


def main() -> int:
    data = json.load(sys.stdin)
    text = "\n".join(_strings(data.get("tool_response")))
    ratio, total = _load_check().japanese_ratio(text)
    if total < MIN_CHARS or ratio >= MIN_RATIO:
        return 0
    print(
        json.dumps(
            {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": REMINDER}},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
