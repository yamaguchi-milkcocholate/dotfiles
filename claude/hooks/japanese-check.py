#!/usr/bin/env python3
"""Stop フック：Claude の最後の返事が日本語かを確かめ、英語なら日本語で書き直させる。

- 数えるのは、ひらがな・カタカナ・漢字と、英字の比。コードブロック、インラインのコード、
  URL、パスは数えない
- 文字が少ない返事は確かめない
- 書き直させるのは 1 回だけ。stop_hook_active が真なら何もしない
- 返事の文は、入力の last_assistant_message から取る。会話の記録のファイルは、
  フックが動く時点で最後の返事がまだ書かれていないことがあるため、無いときだけ使う
"""

from __future__ import annotations

import json
import re
import sys

MIN_CHARS = 40  # これより文字が少ない返事は確かめない
MIN_RATIO = 0.3  # 日本語の文字の割合がこれ未満なら英語とみなす

JP = re.compile(r"[぀-ヿ㐀-鿿ｦ-ﾟ]")
LATIN = re.compile(r"[A-Za-z]")
STRIP = [
    re.compile(r"```.*?```", re.S),
    re.compile(r"`[^`\n]*`"),
    re.compile(r"https?://\S+"),
    re.compile(r"(?:~|\.{0,2})?/[\w.\-~/]+"),
]


def last_reply(transcript_path: str) -> str:
    text = ""
    with open(transcript_path, encoding="utf-8") as f:
        for line in f:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("type") != "assistant":
                continue
            content = (d.get("message") or {}).get("content") or []
            parts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
            if any(p.strip() for p in parts):
                text = "\n".join(parts)
    return text


def japanese_ratio(text: str) -> tuple[float, int]:
    for pat in STRIP:
        text = pat.sub(" ", text)
    jp = len(JP.findall(text))
    latin = len(LATIN.findall(text))
    total = jp + latin
    return (jp / total if total else 1.0), total


def main() -> int:
    data = json.load(sys.stdin)
    if data.get("stop_hook_active"):
        return 0
    text = data.get("last_assistant_message")
    if not isinstance(text, str):
        path = data.get("transcript_path")
        if not path:
            return 0
        text = last_reply(path)
    ratio, total = japanese_ratio(text)
    if total < MIN_CHARS or ratio >= MIN_RATIO:
        return 0
    print(
        json.dumps(
            {
                "decision": "block",
                "reason": (
                    f"直前の返事が英語になっている（日本語の文字の割合 {ratio:.0%}）。"
                    "同じ内容を日本語で書き直す。コード、パス、URL、コマンドは元のままでよい"
                ),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
