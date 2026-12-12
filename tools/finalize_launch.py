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
from prepare_launch import analytics_csp_sources, load_analytics_id

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://djnaoyaman.github.io/jomon-yayoi/"


def security(text: str, measurement_id: str | None = None) -> str:
    hashes = []
    for match in re.finditer(r"<script\b([^>]*)>(.*?)</script\s*>", text, re.S | re.I):
        if re.search(r"\bsrc\s*=", match[1], re.I):
            continue
        digest = base64.b64encode(hashlib.sha256(match[2].encode()).digest()).decode()
        hashes.append("'sha256-" + digest + "'")
    analytics = analytics_csp_sources(measurement_id)
    policy = "; ".join([
        "default-src 'self'", "base-uri 'none'", "object-src 'none'",
        "script-src 'self' " + " ".join(sorted(set(hashes)) + analytics["script-src"]),
        "style-src 'self' 'unsafe-inline'", " ".join(["img-src 'self' data:"] + analytics["img-src"]),
        "font-src 'self'", " ".join(["connect-src 'self'"] + analytics["connect-src"]), "manifest-src 'self'",
        "form-action 'self'", "upgrade-insecure-requests",
    ])
    text = re.sub(r'<meta\b(?=[^>]*(?:http-equiv\s*=\s*[\"\']Content-Security-Policy[\"\']|name\s*=\s*[\"\']referrer[\"\']))[^>]*>\s*', '', text, flags=re.I)
    tags = ('\n<meta http-equiv="Content-Security-Policy" content="' + html.escape(policy, quote=True) + '">'
            '\n<meta name="referrer" content="strict-origin-when-cross-origin">\n')
    charset = re.search(r'<meta\b[^>]*charset[^>]*>', text, re.I)
    if charset:
        text = text[:charset.end()] + tags + text[charset.end():]
    else:
        text = text.replace('<head>', '<head>' + tags, 1)
    return text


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


def main() -> None:
    measurement_id = load_analytics_id(ROOT)
    changes = []
    for page in sorted(ROOT.rglob('*.html')):
        if '.git' in page.parts:
            continue
        text = page.read_text()
        updated = optimize_images(text, page, changes)
        updated = security(updated, measurement_id)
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
    xml += ''.join(f'  <url><loc>{escape(p["url"])}</loc></url>\n' for p in indexable)
    xml += '</urlset>\n'
    (ROOT / 'sitemap.xml').write_text(xml)
    # This project-path copy is an explicit handoff, not a host-root robots policy.
    (ROOT / 'robots.txt').write_text(
        '# GitHub Pages project-path reference. Robots rules are read at the host root.\n'
        '# Public-page inclusion is controlled by each page robots meta tag.\n'
        'User-agent: *\nAllow: /jomon-yayoi/\n'
        f'Sitemap: {BASE}sitemap.xml\n')
    lines = [
        '# 縄文・弥生の教科書 MINA', '',
        '> 文字のない時代を、読む。縄文・弥生の570記事を公開する編集プロジェクト。', '',
        '史実・定説・学説・仮説・編集者の考察を区別して読むための資料です。'
        '出典は各記事に記載しています。全件の原報告照合が完了した専門事典ではありません。', '',
        '## 正規URL', '',
        f'- [トップ]({BASE})',
        f'- [全記事検索]({BASE}library.html)',
        f'- [サイトマップ]({BASE}sitemap.xml)', '',
        '## 記事と索引', '',
    ]
    lines.extend(f'- [{p["heading"]}]({p["url"]}): {p["description"]}'
                 for p in indexable if p['kind'] != 'home')
    lines.extend(['', '## 編集上の注意', '',
        '- 遺跡図鑑100件と、北の縄文の位置索引17件は別集計です。',
        '- 共有カードは記事タイトルを示す組版です。史料や出土品の復元図ではありません。',
        '- 研究内容を引用する際は、記事が挙げる原典・発掘報告・論文も確認してください。', ''])
    (ROOT / 'llms.txt').write_text('\n'.join(lines))
    print(json.dumps({'pages': len(inventory['pages']), 'sitemap_urls': len(indexable),
                      'images_externalized_this_run': len(changes)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
