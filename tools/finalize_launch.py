#!/usr/bin/env python3
"""Finalize hosting assets and deterministic security policies after head generation."""
from __future__ import annotations

import base64
import hashlib
import html
import io
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from xml.sax.saxutils import escape

from PIL import Image
from gtm_shared import config as load_tracking_config, with_fallback
from prepare_launch import analytics_csp_sources
from check_image_seo import sync_sitemap as sync_image_sitemap

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://djnaoyaman.github.io/jomon-yayoi/"


def security(text: str, measurement_id: str | None = None, gtm_container_id: str | None = None) -> str:
    hashes = []
    for match in re.finditer(r"<script\b([^>]*)>(.*?)</script\s*>", text, re.S | re.I):
        if re.search(r"\bsrc\s*=", match[1], re.I):
            continue
        digest = base64.b64encode(hashlib.sha256(match[2].encode()).digest()).decode()
        hashes.append("'sha256-" + digest + "'")
    analytics = analytics_csp_sources(measurement_id, gtm_container_id)
    policy = "; ".join([
        "default-src 'self'", "base-uri 'none'", "object-src 'none'",
        "script-src 'self' " + " ".join(sorted(set(hashes)) + analytics["script-src"]),
        "style-src 'self' 'unsafe-inline'", " ".join(["img-src 'self' data:"] + analytics["img-src"]),
        "font-src 'self'", " ".join(["connect-src 'self'"] + analytics["connect-src"]), "manifest-src 'self'",
        "form-action 'self'", "upgrade-insecure-requests",
        *(["frame-src " + " ".join(analytics["frame-src"])] if analytics["frame-src"] else []),
    ])
    text = re.sub(r'<meta\b(?=[^>]*(?:http-equiv\s*=\s*[\"\']Content-Security-Policy[\"\']|name\s*=\s*[\"\']referrer[\"\']))[^>]*>\s*', '', text, flags=re.I)
    tags = ('\n<meta http-equiv="Content-Security-Policy" content="' + html.escape(policy, quote=True) + '">'
            '\n<meta name="referrer" content="strict-origin-when-cross-origin">\n')
    charset = re.search(r'<meta\b[^>]*charset[^>]*>', text, re.I)
    if charset:
        text = text[:charset.end()] + tags + text[charset.end():]
    else:
        text = text.replace('<head>', '<head>' + tags, 1)
    return with_fallback(text, gtm_container_id)


def optimize_images(text: str, page: Path, changes: list[dict]) -> str:
    def replace(match: re.Match) -> str:
        tag = match[0]
        source = re.search(r'\bsrc\s*=\s*([\"\'])(data:image/(webp|png|jpeg);base64,([^\"\']+))\1', tag, re.I)
        if not source:
            return tag
        raw = base64.b64decode(source[4], validate=True)
        digest = hashlib.sha256(raw).hexdigest()
        suffix = {"jpeg": "jpg"}.get(source[3].lower(), source[3].lower())
        relative = f"assets/illustrations/{digest[:20]}.{suffix}"
        destination = ROOT / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
        with Image.open(io.BytesIO(raw)) as picture:
            width, height = picture.size
        tag = tag[:source.start(2)] + '/jomon-yayoi/' + relative + tag[source.end(2):]
        additions = ''
        if not re.search(r'\bwidth\s*=', tag):
            additions += f' width="{width}"'
        if not re.search(r'\bheight\s*=', tag):
            additions += f' height="{height}"'
        if not re.search(r'\bdecoding\s*=', tag):
            additions += ' decoding="async"'
        tag = re.sub(r'\s*/?>$', lambda end: additions + end[0], tag)
        changes.append({"page": str(page.relative_to(ROOT)), "asset": relative,
                        "bytes": len(raw), "sha256": digest, "width": width, "height": height})
        return tag
    return re.sub(r'<img\b[^>]*>', replace, text, flags=re.I)


from seo_topic_overrides import TRANSITION_COVER, TRANSITION_PATHS, YAMATAI_COVER, llms_line, yamatai_paths

def main() -> None:
    measurement_id, gtm_container_id = load_tracking_config(ROOT)
    changes = []
    for page in sorted(ROOT.rglob('*.html')):
        if '.git' in page.parts:
            continue
        text = page.read_text()
        updated = optimize_images(text, page, changes)
        updated = security(updated, measurement_id, gtm_container_id)
        if updated != text:
            page.write_text(updated)
    if changes:
        (ROOT / 'docs/launch-image-extraction.json').write_text(json.dumps({
            'note': 'Original embedded image bytes retained exactly; only delivery and intrinsic dimensions changed.',
            'images': changes,
        }, ensure_ascii=False, indent=2) + '\n')

    inventory = json.loads((ROOT / 'docs/launch-url-inventory.json').read_text())
    indexable = [p for p in inventory['pages'] if p['indexable']]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    # Last-modification dates come from each page's visible, editor-set update
    # date, not the clock when the sitemap happens to be regenerated.
    for page in indexable:
        lastmod = page.get("date_modified")
        date_tag = f"<lastmod>{escape(lastmod)}</lastmod>" if lastmod else ""
        xml += f'  <url><loc>{escape(page["url"])}</loc>{date_tag}</url>\n'
    xml += '</urlset>\n'
    (ROOT / 'sitemap.xml').write_text(xml)
    image_issues, _ = sync_image_sitemap(ROOT)
    if image_issues:
        raise ValueError(image_issues)
    # This project-path copy is an explicit handoff, not a host-root robots policy.
    (ROOT / 'robots.txt').write_text(
        '# GitHub Pages project-path reference. Robots rules are read at the host root.\n'
        '# Public-page inclusion is controlled by each page robots meta tag.\n'
        'User-agent: *\nAllow: /jomon-yayoi/\n'
        f'Sitemap: {BASE}sitemap.xml\n')
    by_path = {page["path"]: page for page in indexable}
    lines = [
        '# 縄文・弥生の教科書 MINA', '',
        '> MINAが編集する日本語の縄文・弥生学習サイト。570記事で、遺跡・出土品・史料と研究を読み解きます。', '',
        '本文では、史料・出土品から分かること、学説や仮説、MINAの考察を区別しています。'
        '個々の記事の「出典・調査資料」で、参照した公開資料と確認範囲を確かめられます。', '',
        '## まず読む', '',
        f'- [教科書のトップ]({BASE})',
        f'- [全記事検索]({BASE}library.html)',
        f'- [編者について]({BASE}about/editor.html): MINAが教科書をつくった背景と、noteに掲載した4本のエッセイ。',
    ]
    for path in (YAMATAI_COVER, TRANSITION_COVER, "features/thought.html", "atlas.html"):
        page = by_path[path]
        lines.append(llms_line(page))
    lines += [f'- [正規URLのサイトマップ]({BASE}sitemap.xml)', '',
              '## 引用と出典', '',
              '- 引用には記事名・編集「MINA」・記事の正規URLを記載し、必要に応じてページの更新日を添えてください。',
              '- 本文の番号付き出典リンクと「出典・調査資料」へ進めます。記事は原史料や発掘報告そのものではありません。',
              '- 専門的な判断には原典・原報告を確認してください。共有カードや挿絵は史料そのものではありません。', '',
              '## 分野別の索引', '']
    for page in indexable:
        if page["kind"] == "collection" and page["path"] != "atlas.html":
            lines.append(llms_line(page))
    lines += ['', '## 記事', '']
    for category in dict.fromkeys(p["category"] for p in indexable if p["kind"] == "article"):
        lines += [f'### {category}', '']
        if category == by_path[YAMATAI_COVER]["category"]:
            # Cover already listed above. Chapter 1 is an indexable feature_intro.
            lines.extend(llms_line(by_path[path]) for path in yamatai_paths(ROOT)[1:])
        elif category == by_path[TRANSITION_COVER]["category"]:
            # The chapter 1 entry also serves as the feature cover in the reading list.
            lines.append("第1章は「まず読む」にある第二特集の表紙です。")
            lines.extend(llms_line(by_path[path]) for path in TRANSITION_PATHS[1:])
        else:
            lines.extend(llms_line(p)
                         for p in indexable if p["kind"] == "article" and p["category"] == category)
        lines.append('')
    (ROOT / 'llms.txt').write_text('\n'.join(lines))
    print(json.dumps({'pages': len(inventory['pages']), 'sitemap_urls': len(indexable),
                      'images_externalized_this_run': len(changes)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
