#!/usr/bin/env python3
"""Read-only editorial checks. Repetitions are suggestions, never rewrite rules."""
import argparse
from collections import defaultdict, Counter
import csv
from html import unescape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PARTS = re.compile(r"<p\b([^>]*)>(.*?)</p>", re.S)
ENDS = re.compile(r"[^。！？]+[。！？]?")
MARKERS = ("手がかりです", "考えましょう", "する必要があります", "が重要です",
           "公表資料から読み解く", "見えてきます", "気になります", "たくなります",
           "みてください。", "という意味ではありません", "ところです。")


def paragraphs(source):
    body = source.partition("<body")[2].partition('id="references"')[0]
    for attrs, markup in PARTS.findall(body):
        if any(name in attrs for name in ("kicker", "source-jump", "previous-heading", "caption")):
            continue
        value = re.sub(r"<(rt|rp|sup|small|script|svg|style)\b[^>]*>.*?</\1>", "", markup, flags=re.S)
        value = unescape(re.sub(r"<[^>]+>", "", value)).strip()
        if len(value) >= 8 and " ｜ " not in value and not value.startswith(("情報日 ", "MINA / ")):
            yield value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true", help="show adjacent repeated endings")
    args = parser.parse_args()
    with (ROOT / "docs/production-ledger.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    by_sentence, last = defaultdict(set), {}
    seen, issues, counts, neighbors = set(), [], Counter(), []
    for row in rows:
        name, category = row["公開URL相対パス"], row["カテゴリ"]
        path = ROOT / name
        if name in seen or not path.is_file():
            issues.append(f"{name} 台帳の重複または本文の欠落")
            continue
        seen.add(name)
        source = path.read_text(encoding="utf-8")
        text = list(paragraphs(source))
        if not text or source.count('id="references"') != 1 or 'href="#references"' not in source:
            issues.append(f"{name} 本文または出典への導線を確認")
            continue
        for line in text:
            for sentence in ENDS.findall(line):
                if len(sentence) >= 20:
                    by_sentence[sentence].add(name)
            for phrase in MARKERS:
                counts[phrase] += line.count(phrase)
        pair = (text[0], text[-1])
        if category in last:
            prev, parts = last[category]
            for a, b, label in zip(parts, pair, ("導入", "結び")):
                if a[-8:] == b[-8:]:
                    neighbors.append((prev, name, label, b[-14:]))
        last[category] = (name, pair)
    print(f"{len(seen)}記事／本文・出典の構造エラー {len(issues)}件")
    for issue in issues:
        print(issue)
    print("読み直す候補（修正の要否は記事ごとに判断）")
    for phrase in MARKERS:
        print(f"{counts[phrase]:4}  {phrase}")
    for sentence, names in sorted(by_sentence.items()):
        if len(names) >= 3:
            print(f"共通文 {len(names)}件  {sentence[:90]}", ", ".join(sorted(names)[:3]))
    print(f"同じ分野で隣り合う記事の語尾一致 {len(neighbors)}組")
    if args.show:
        for pair in neighbors:
            print(*pair)
    return int(bool(issues) or not seen)


if __name__ == "__main__":
    raise SystemExit(main())
