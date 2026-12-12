#!/usr/bin/env python3
"""Keep the shared article masthead and publisher links consistent.

Article text, page metadata, and the homepage's cover-led header are preserved.
Run this after adding pages and before the launch metadata/static checks.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLISHER_URL = "https://djnaoyaman.github.io/"
PUBLISHER_LINK = (
    f'<a class="publisher-link" href="{PUBLISHER_URL}" rel="author" '
    'aria-label="編集元 MINAのサイトへ">MINA <span aria-hidden="true">↗</span></a>'
)
HEADER = (
    '<header class="sitebar site-header">'
    '<a class="site-brand" href="/jomon-yayoi/" '
    'aria-label="縄文・弥生の教科書 トップページ">'
    '<img src="/jomon-yayoi/assets/icons/mina-dogu.svg" alt="" width="44" height="44">'
    '<span>縄文・弥生の教科書</span></a>'
    f'<a class="site-publisher" href="{PUBLISHER_URL}" rel="author" '
    'aria-label="編集元 MINAのサイトへ">MINA <span aria-hidden="true">↗</span></a>'
    '</header>'
)
SITEBAR = re.compile(r'<(div|header) class="sitebar(?: site-header)?">.*?</\1>', re.S)
FOOTER = re.compile(r'<footer\b[^>]*>.*?</footer>', re.S)


def update(source: str, *, home: bool) -> str:
    if not home:
        source = SITEBAR.sub(lambda _: HEADER, source)

    def publisher_link(match: re.Match) -> str:
        footer = match[0]
        if 'class="publisher-link"' in footer:
            return footer
        if "MINA" not in footer:
            raise ValueError("Expected a MINA publisher credit in the existing footer")
        return footer.replace("MINA", PUBLISHER_LINK, 1)

    source, footers = FOOTER.subn(publisher_link, source)
    if footers == 0:
        footer = (
            '<footer class="mina-publisher-footer">Since 1989 ©️ '
            + PUBLISHER_LINK + ' ｜ 公開版・継続更新</footer>'
        )
        if "</body>" not in source:
            raise ValueError("Expected a closing body tag")
        source = source.replace("</body>", footer + "</body>", 1)
    return source


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    changed = []
    mastheads = 0
    pages = 0
    for path in sorted(ROOT.rglob("*.html")):
        if any(part.startswith(".") for part in path.relative_to(ROOT).parts):
            continue
        source = path.read_text(encoding="utf-8")
        updated = update(source, home=path == ROOT / "index.html")
        pages += 1
        mastheads += updated.count('class="sitebar site-header"')
        if source != updated:
            changed.append(str(path.relative_to(ROOT)))
            if not args.check:
                path.write_text(updated, encoding="utf-8")
    print(json.dumps({"pages": pages, "article_mastheads": mastheads,
                      "changed_files": len(changed), "check": args.check}))
    if args.check and changed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
