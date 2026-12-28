#!/usr/bin/env python3
"""Regenerate launch metadata without changing page bodies or existing assets.

The article ledger decides which pages are articles. Each public HTML file gets
one canonical URL, social metadata, a page-type-specific schema graph, and the
shared launch assets. CSP, referrer policy, existing styles, and unrelated scripts
are preserved. Images, security headers, sitemaps, and publication are separate
steps owned by the launch workflow.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
from collections import Counter
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


BASE_URL = "https://djnaoyaman.github.io/jomon-yayoi/"
BASE_PATH = "/jomon-yayoi/"
SITE_NAME = "縄文・弥生の教科書 MINA"
PUBLISHER_URL = "https://djnaoyaman.github.io/"
HOME_SOCIAL_IMAGE = "assets/social/home-cover-02.png"
HOME_SOCIAL_IMAGE_ALT = "遮光器土偶を描いた『縄文・弥生の教科書 MINA』の表紙02"
INVENTORY_PATH = "docs/launch-url-inventory.json"
ANALYTICS_CONFIG_PATH = "tools/launch-config.json"
from gtm_shared import config as load_tracking_config, csp_sources, loader_tag, with_fallback
from seo_topic_overrides import load_topics, validate_topic, apply_page_topic, enrich_article, sync_indexes

MEASUREMENT_ID_RE = re.compile(r"G-[A-Z0-9]{10}\Z")
HEAD_RE = re.compile(r"(<head\b[^>]*>)([\s\S]*?)(</head>)", re.I)
SCRIPT_RE = re.compile(r"<script\b([^>]*)>[\s\S]*?</script>", re.I)
DATE_RE = re.compile(r'<span class="page-updated">更新日 <time datetime="(\d{4}-\d{2}-\d{2})">')
SOURCES_RE = re.compile(r'<h2\b([^>]*)>(出典・調査資料|出典)</h2>')
LEAD_RE = re.compile(r'<p class="(?:lead|mina-desk-lead|yt-first-lead|thought-lead)">[\s\S]*?</p>')
SOURCE_LINK = '<p class="source-jump"><a href="#references">出典・調査資料へ</a></p>'
COLLECTIONS = {
    "history": ("通史", "縄文から弥生への歩みを、年代順にたどります。"),
    "news": ("考古学ニュース", "発掘や研究、博物館に関する公表資料を読み解きます。"),
    "sites": ("遺跡図鑑", "各地の遺跡を、発掘されたものや暮らしの手がかりから紹介します。"),
    "objects": ("出土品図鑑", "土器や土偶、道具などの出土品から、当時の暮らしを考えます。"),
    "themes": ("テーマ別解説", "暮らしや社会、自然との関わりをテーマごとに読み解きます。"),
    "researchers": ("研究者図鑑", "縄文・弥生の研究に関わった人々と、その仕事を紹介します。"),
    "museums": ("博物館図鑑", "縄文・弥生の資料に出会える博物館や展示施設を紹介します。"),
    "terms": ("用語集", "考古学や縄文・弥生の学習で出会う言葉を解説します。"),
    "unresolved": ("未解決問題", "まだ答えが定まらない問いを、資料と研究の論点から考えます。"),
    "world": ("世界史比較", "世界の遺跡や文化との比較から、縄文・弥生を考えます。"),
}
FEATURES = {
    "邪馬台国はどこにあったのか？": "features/yamatai.html",
    "縄文時代と弥生時代の決定的な違い。": "features/transition.html",
    "私たちは、縄文に何を見ているのか。": "features/thought.html",
}
MANAGED_NAMES = {"description", "viewport", "robots", "theme-color"}
MANAGED_RELS = {
    "canonical", "icon", "apple-touch-icon", "apple-touch-icon-precomposed",
    "mask-icon", "manifest",
}


def load_analytics_id(root: Path) -> str | None:
    return load_tracking_config(root)[0]


def load_gtm_id(root: Path) -> str | None:
    return load_tracking_config(root)[1]


def analytics_csp_sources(measurement_id: str | None, gtm_container_id: str | None = None) -> dict[str, list[str]]:
    return csp_sources(measurement_id, gtm_container_id)


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


class TagParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.attributes: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.attributes = {key.lower(): value or "" for key, value in attrs}


def attributes(tag: str) -> dict[str, str]:
    parser = TagParser()
    parser.feed(tag)
    return parser.attributes


class PageText(HTMLParser):
    """Read visible headings and paragraphs; omit ruby readings from metadata."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.headings: list[str] = []
        self.paragraphs: list[dict[str, str]] = []
        self.active: dict[str, dict[str, str]] = {}
        self.ruby_reading = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"rt", "rp"}:
            self.ruby_reading += 1
        if tag in {"h1", "p"}:
            self.active[tag] = {"text": "", "class": dict(attrs).get("class") or ""}

    def handle_endtag(self, tag: str) -> None:
        if tag in {"rt", "rp"}:
            self.ruby_reading = max(0, self.ruby_reading - 1)
        if tag in self.active:
            item = self.active.pop(tag)
            item["text"] = clean_text(item["text"])
            if tag == "h1":
                self.headings.append(item["text"])
            else:
                self.paragraphs.append(item)

    def handle_data(self, data: str) -> None:
        if not self.ruby_reading:
            for item in self.active.values():
                item["text"] += data


def read_description(head: str) -> str:
    for match in re.finditer(r"<meta\b[^>]*>", head, re.I):
        attrs = attributes(match.group())
        if attrs.get("name", "").lower() == "description":
            return clean_text(attrs.get("content", ""))
    return ""


def sentence(text: str) -> str:
    return text if not text or text[-1] in "。！？!?…" else text + "。"


def bounded_description(text: str) -> str:
    text = clean_text(re.sub(r"\[\d+(?:[–,-]\d+)*\]", "", text))
    text = re.sub(r"。{2,}", "。", text)
    if len(text) <= 160:
        return text
    stop = text.rfind("。", 60, 159)
    return text[:stop + 1] if stop >= 0 else text[:159].rstrip() + "…"


def plain_markup(markup: str) -> str:
    markup = re.sub(r'<(?:rt|rp)\b[^>]*>[\s\S]*?</(?:rt|rp)>', '', markup)
    markup = re.sub(r'<(?:small|span)\b(?=[^>]*(?:class="kind"|>\s*(?:事実・公開資料|事実・調査資料|資料の解釈・留意点)))[^>]*>[\s\S]*?</(?:small|span)>', '', markup)
    return clean_text(re.sub(r'<[^>]+>', '', markup))


def enhance_sources(body: str, *, add_jump: bool) -> tuple[str, list[dict[str, str]]]:
    """Link to visible references, keeping original labels, URLs and caveats."""
    matches = list(SOURCES_RE.finditer(body))
    if len(matches) != 1:
        if add_jump:
            raise ValueError("Article must have exactly one reference heading")
        return body, []
    h = matches[0]
    if 'id="references"' not in h[1]:
        assert not re.search(r'\bid\s*=', h[1]) and 'id="references"' not in body
        body = body[:h.start()] + '<h2 id="references"' + h[1] + '>' + h[2] + '</h2>' + body[h.end():]
    if add_jump and not re.search(r'<a\b[^>]*\bhref="#references"', body):
        body, count = LEAD_RE.subn(lambda m: m[0] + SOURCE_LINK, body, count=1)
        assert count == 1
    match = SOURCES_RE.search(body)
    assert match is not None
    section = body[match.end():].split("</section>", 1)[0]
    excluded = re.compile(r'書誌のみ|研究文献の探索用|原典への探索リンク|現物未確認|本文未確認|図版所在の探索')
    citations = []
    seen = set()
    chunks = re.findall(r'<li\b[^>]*>[\s\S]*?</li>', section) or [section]
    for chunk in chunks:
        if excluded.search(plain_markup(chunk)):
            continue
        for link in re.finditer(r'(<a\b[^>]*>)([\s\S]*?)</a>', chunk, re.I):
            url = attributes(link[1]).get("href", "")
            name = plain_markup(link[2])
            parsed = urlsplit(url)
            if parsed.scheme == "https" and parsed.hostname and parsed.hostname != "djnaoyaman.github.io" and not parsed.username and not parsed.password and name and url not in seen:
                seen.add(url)
                citations.append({"@type": "CreativeWork", "name": name, "url": url})
    return body, citations


def article_description(body: str, heading: str) -> str:
    lead_match = LEAD_RE.search(body)
    lead = plain_markup(lead_match[0]) if lead_match else ""
    # Prefer the article's own opening. Never excerpt a half-sentence or drop
    # the end of a lead that qualifies the first sentence.
    if lead and len(lead) >= 23 and len(heading + lead) <= 148:
        return sentence(heading) + sentence(lead)
    facts = re.search(r'<h2\b[^>]*>知る</h2>([\s\S]*?)(?:</section>|<h2\b)', body)
    paragraphs = re.findall(r'<p(?:\s[^>]*)?>([\s\S]*?)</p>', facts[1]) if facts else []
    forbidden = re.compile(r'初稿|制作日|後工程|次工程|再点検|確認日|原典未閲覧と明記')
    def sentences(text: str) -> list[str]:
        return [s.strip() for s in re.findall(r'[^。！？]+(?:[。！？]+|$)', text) if s.strip()]
    prefix = sentence(heading)
    for p in paragraphs:
        if re.fullmatch(r"\s*<small\b[^>]*>[\s\S]*?</small>\s*", p):
            continue
        v = clean_text(re.sub(r'\[\d+(?:[–,-]\d+)*\]', '', plain_markup(p)))
        if len(v) < 23 or forbidden.search(v) or "…" in v:
            continue
        if v.startswith(("出典", "資料の確認", "MINAの学習提案")):
            continue
        # Quoting the whole first paragraph preserves its caveats and limits.
        if len(prefix + v) <= 142 and v not in lead:
            return bounded_description(prefix + sentence(v))
        ss = sentences(v)
        if ss and len(ss[0]) >= 32 and len(prefix + ss[0]) <= 142:
            if any(re.search(r'^(?:ただし|一方|しかし|なお|現在も)|とは限|未確定|可能性|断定', x) for x in ss[1:]):
                continue
            if not ss[0].startswith(("これ", "その", "このこと", "ここで")):
                extra = ''
                if len(ss[0]) < 66 and len(ss) > 1 and len(prefix + ss[0]+ss[1]) <= 142:
                    extra = ss[1]
                return bounded_description(prefix + sentence(ss[0]) + sentence(extra))
    return bounded_description(prefix + sentence(lead))


def classify(path: str, ledger: dict[str, dict[str, str]]) -> tuple[str, str, bool]:
    if path == "chapters/01-01.html":
        # Standalone reading view for the feature indexed at its permanent cover URL.
        return "feature_intro", "邪馬台国はどこにあったのか？", True
    if path in ledger:
        return "article", ledger[path]["カテゴリ"], True
    if path == "index.html":
        return "home", "トップ", True
    if path == "library.html":
        return "search", "記事索引", False
    if path == "search-v06.html":
        return "legacy", "旧版記事一覧", False
    if path == "404.html":
        return "not_found", "ページ案内", False
    if path == "about/editor.html":
        return "page", "編者について", True
    if path.startswith("about/") or path.startswith("use/") or path in {"about.html", "use.html"}:
        return "guide", "サイト案内", False
    if path == "atlas.html":
        return "collection", "遺跡位置索引", True
    section = path.split("/", 1)[0]
    if path == section + "/index.html" and section in COLLECTIONS:
        return "collection", COLLECTIONS[section][0], True
    raise ValueError(f"Unclassified public page: {path}")


def make_description(page: dict, counts: Counter, duplicate_descriptions: set[str]) -> str:
    path, kind, heading = page["path"], page["kind"], page["heading"]
    existing = page["existing_description"]
    if kind == "home":
        return "文字のない時代を、読む。邪馬台国、縄文と弥生の違い、現代につながる縄文思想を軸に、遺跡・出土品・用語など全570記事を紹介するMINAの教科書。史実・学説・考察を区別し、出典とともに学べます。"
    if kind == "search":
        return "縄文・弥生の教科書 MINA の全570記事を探せる記事索引。キーワードで検索し、特集・通史・遺跡・出土品・用語などの読み物と、遺跡位置索引へ進めます。"
    if kind == "legacy":
        return "v0.6で追加した18記事の旧版一覧です。現在の縄文・弥生の教科書 MINA では、全570記事をトップページと全記事検索から探せます。"
    if kind == "not_found":
        return "お探しのページが見つからない場合は、縄文・弥生の教科書 MINA のトップページまたは全記事検索から、読みたい記事を探せます。"
    if kind == "page":
        return existing
    if kind == "guide":
        return bounded_description(existing or "記事の探し方、ページの共有、スマートフォンのホーム画面への追加方法を案内する、縄文・弥生の教科書 MINA の使い方です。")
    if path == "atlas.html":
        return "北の縄文をめぐる。北海道・北東北の縄文遺跡群を構成する17遺跡の位置索引です。緯度経度に基づく位置図と、各遺跡の個別解説・地図へのリンクをまとめています。"
    if kind == "collection":
        category, intro = COLLECTIONS[path.split("/", 1)[0]]
        return f"{category}{counts[category]}記事の一覧。{intro}縄文・弥生の教科書 MINA の各記事と出典へ進めます。"
    featured = {
        "chapters/01-01.html": "邪馬台国はどこにあったのか？ 第1章。魏志倭人伝の「水行十日、陸行一月」を読み、卑弥呼の都までの出発点を二通りの図で比べます。",
        "features/yamatai.html": "邪馬台国はどこにあったのか？ 魏志倭人伝の方角・距離・日数を読み、九州説と畿内説を比較。卑弥呼、吉野ヶ里遺跡、纒向遺跡を手がかりに、所在地を決めきれない理由を出典とともにたどります。",
        "features/transition.html": "縄文時代と弥生時代は何が違う？ 採集・漁労・狩猟と水田稲作を、食事、住まい、働き方から比較します。列島のどこでも一斉に暮らしが変わったわけではありません。",
        "features/thought.html": "縄文思想をめぐる20の問い。垣ノ島遺跡の足形付土版、土偶、墓、環状列石、岡本太郎の縄文土器論を通して、古代の痕跡と現代の解釈を読み分けます。",
    }
    # Feature 02 has reviewed summaries independent of its interactive chapter openings.
    if path.startswith("chapters/02-") and existing:
        return existing
    if path in featured:
        return featured[path]
    summary = page.get("article_description") or existing
    if not summary or summary in duplicate_descriptions:
        candidates = [
            item["text"] for item in page["paragraphs"]
            if len(item["text"]) >= 35
            and item["text"] != existing
            and not ({"note", "callout"} & set(item["class"].split()))
            and not item["text"].startswith(("情報日", "制作初稿", "出典", "確認日"))
        ]
        summary = candidates[0] if candidates else existing
    # A heading prefix makes short existing descriptions unambiguous and unique.
    if not summary.startswith(heading):
        summary = sentence(heading) + sentence(summary)
    return bounded_description(sentence(summary))


def social_image_alt(page: dict) -> str:
    if page["path"] == "unresolved/unresolved-026.html":
        return "三内丸山遺跡の六つの柱穴を三つずつ二列に示す模式図。右は一か所の断面と、地中に残ったクリの柱の一部。"
    return HOME_SOCIAL_IMAGE_ALT if page["path"] == "index.html" else f"『{page['heading']}』の題名を組んだ縄文・弥生の教科書 MINA の共有カード"


def schema_graph(page: dict, category_urls: dict[str, str]) -> dict:
    url, image, kind = page["url"], page["image"], page["kind"]
    publisher_id, site_id = BASE_URL + "#publisher", BASE_URL + "#website"
    graph = [
        {"@type": "Organization", "@id": publisher_id, "name": "MINA", "url": PUBLISHER_URL,
         "logo": BASE_URL + "assets/icons/mina-dogu.svg"},
        {"@type": "WebSite", "@id": site_id, "url": BASE_URL, "name": SITE_NAME,
         "inLanguage": "ja", "publisher": {"@id": publisher_id}},
        {"@type": "ImageObject", "@id": image, "url": image, "width": 1200,
         "height": 630, "caption": social_image_alt(page)},
    ]
    page_type = {"collection": "CollectionPage", "search": "SearchResultsPage"}.get(kind, "WebPage")
    webpage = {
        "@type": page_type, "@id": url + "#webpage", "url": url,
        "name": page["title"], "description": page["description"], "inLanguage": "ja",
        "isPartOf": {"@id": site_id}, "primaryImageOfPage": {"@id": image},
    }
    if page.get("date_modified") and page["indexable"]:
        webpage["dateModified"] = page["date_modified"]
    if kind != "home":
        crumbs = [(SITE_NAME, BASE_URL)]
        parent_url = category_urls.get(page["category"])
        if kind == "article" and parent_url and parent_url != url:
            crumbs.append((page["category"], parent_url))
        crumbs.append((page["heading"], url))
        breadcrumb_id = url + "#breadcrumb"
        graph.append({"@type": "BreadcrumbList", "@id": breadcrumb_id,
                      "itemListElement": [{"@type": "ListItem", "position": i,
                                           "name": name, "item": href}
                                          for i, (name, href) in enumerate(crumbs, 1)]})
        webpage["breadcrumb"] = {"@id": breadcrumb_id}
    if kind == "article":
        article_id = url + "#article"
        webpage["mainEntity"] = {"@id": article_id}
        entry = {
            "@type": "Article", "@id": article_id, "url": url,
            "headline": page["heading"], "description": page["description"],
            "inLanguage": "ja", "articleSection": page["category"], "image": image,
            "author": {"@id": publisher_id}, "publisher": {"@id": publisher_id},
            "mainEntityOfPage": {"@id": url + "#webpage"},
        }
        if page.get("date_modified"):
            entry["dateModified"] = page["date_modified"]
        if page.get("citations"):
            entry["citation"] = page["citations"]
        enrich_article(entry, page.get("seo_topic", {}))
        graph.append(entry)
    # Keep credited in-article diagrams separate from the 1200 x 630 share card.
    for illustration in page.get("illustrations", []):
        graph.append(illustration)
        webpage.setdefault("associatedMedia", []).append({"@id": illustration["@id"]})
    graph.append(webpage)
    return {"@context": "https://schema.org", "@graph": graph}


def is_launch_asset(href: str, filename: str) -> bool:
    return urlsplit(href).path.endswith("/assets/" + filename) or href == "assets/" + filename


def is_security_meta(attrs: dict[str, str]) -> bool:
    return (attrs.get("http-equiv", "").lower() == "content-security-policy"
            or attrs.get("name", "").lower() == "referrer")


def clean_head(head: str) -> str:
    head = re.sub(r"<title\b[^>]*>[\s\S]*?</title>", "", head, flags=re.I)

    def meta(match: re.Match) -> str:
        attrs = attributes(match.group())
        name = attrs.get("name", "").lower()
        prop = attrs.get("property", "").lower()
        managed = ("charset" in attrs or name in MANAGED_NAMES or is_security_meta(attrs)
                   or name.startswith(("og:", "twitter:"))
                   or prop.startswith(("og:", "twitter:")))
        return "" if managed else match.group()

    def link(match: re.Match) -> str:
        attrs = attributes(match.group())
        managed = bool(set(attrs.get("rel", "").lower().split()) & MANAGED_RELS)
        managed = managed or is_launch_asset(attrs.get("href", ""), "launch.css")
        return "" if managed else match.group()

    def script(match: re.Match) -> str:
        attrs = attributes("<script " + match.group(1) + ">")
        managed = (attrs.get("type", "").lower() == "application/ld+json"
                   or any(is_launch_asset(attrs.get("src", ""), name)
                          for name in ("launch.js", "analytics.js")))
        return "" if managed else match.group()

    head = re.sub(r"<meta\b[^>]*>", meta, head, flags=re.I)
    head = re.sub(r"<link\b[^>]*>", link, head, flags=re.I)
    return SCRIPT_RE.sub(script, head).strip()


def make_head(page: dict, old_head: str, category_urls: dict[str, str],
              measurement_id: str | None = None, gtm_container_id: str | None = None) -> str:
    esc = lambda value: html.escape(str(value), quote=True)
    robots = "index,follow,max-image-preview:large" if page["indexable"] else "noindex,follow"
    title, description, url, image = (esc(page[key]) for key in ("title", "description", "url", "image"))
    image_alt = esc(social_image_alt(page))
    og_type = "article" if page["kind"] == "article" else "website"
    # Retain the security policies byte-for-byte, before every script or style.
    # finalize_launch.security() inserts these directly after charset and leaves
    # one empty line before viewport. Use the same layout so both stages converge.
    security = [match.group() for match in re.finditer(r"<meta\b[^>]*>", old_head, re.I)
                if is_security_meta(attributes(match.group()))]
    metadata = ['<meta charset="utf-8">']
    if security:
        metadata.extend(security)
        metadata.append("")
    metadata += [
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
        f"<title>{title}</title>",
        f'<meta name="description" content="{description}">',
        f'<meta name="robots" content="{robots}">',
        '<meta name="theme-color" content="#ffffff">',
        f'<link rel="canonical" href="{url}">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:site_name" content="{esc(SITE_NAME)}">',
        '<meta property="og:locale" content="ja_JP">',
        f'<meta property="og:title" content="{title}">',
        f'<meta property="og:description" content="{description}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{image}">',
        '<meta property="og:image:type" content="image/png">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{image_alt}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{title}">',
        f'<meta name="twitter:description" content="{description}">',
        f'<meta name="twitter:image" content="{image}">',
        f'<meta name="twitter:image:alt" content="{image_alt}">',
    ]
    shared = [
        f'<link rel="icon" href="{BASE_PATH}favicon.svg" type="image/svg+xml">',
        f'<link rel="icon" href="{BASE_PATH}favicon.ico" type="image/x-icon" sizes="any">',
        f'<link rel="icon" href="{BASE_PATH}favicon-32x32.png" type="image/png" sizes="32x32">',
        f'<link rel="apple-touch-icon" href="{BASE_PATH}apple-touch-icon.png" sizes="180x180">',
        f'<link rel="mask-icon" href="{BASE_PATH}safari-pinned-tab.svg" color="#ff49c6">',
        f'<link rel="manifest" href="{BASE_PATH}site.webmanifest">',
        f'<link rel="stylesheet" href="{BASE_PATH}assets/launch.css">',
    ]
    schema = json.dumps(schema_graph(page, category_urls), ensure_ascii=False, separators=(",", ":"))
    schema = schema.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    shared.append(f'<script type="application/ld+json">{schema}</script>')
    analytics_tag = loader_tag(measurement_id, gtm_container_id, page["url"] if page["indexable"] else None)
    if analytics_tag:
        shared.append(analytics_tag)
    shared.append(f'<script src="{BASE_PATH}assets/launch.js" defer></script>')
    # Preserve the relative order of the common and section-specific styles.
    launch_style = f'<link rel="stylesheet" href="{BASE_PATH}assets/launch.css">'
    if launch_style in old_head and re.search(r'<style\b|<link [^>]*rel="stylesheet"',old_head.split(launch_style, 1)[1]):
        shared.remove(launch_style)
        old_head = old_head.replace(launch_style, '<!--shared-style-->', 1)
    unchanged = clean_head(old_head).replace('<!--shared-style-->', launch_style)
    return "\n" + "\n".join(metadata) + ("\n" + unchanged if unchanged else "") + "\n" + "\n".join(shared) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--check", action="store_true", help="Report stale generated output without writing it")
    args = parser.parse_args()
    root = args.root.resolve()
    measurement_id, gtm_container_id = load_tracking_config(root)
    with (root / "docs/production-ledger.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    ledger = {row["公開URL相対パス"]: row for row in rows}
    if len(ledger) != len(rows) or not ledger:
        raise ValueError("The launch article ledger must list non-empty unique article paths")
    counts = Counter(row["カテゴリ"] for row in rows)
    category_urls = {label: BASE_URL + folder + "/index.html" for folder, (label, _) in COLLECTIONS.items()}
    category_urls.update({label: BASE_URL + path for label, path in FEATURES.items()})
    pages = []
    for file in sorted(root.rglob("*.html")):
        relative = file.relative_to(root)
        if any(part in {".git", "node_modules", ".venv"} for part in relative.parts):
            continue
        path = relative.as_posix()
        original_source = file.read_text(encoding="utf-8")
        source = original_source
        head = HEAD_RE.search(source)
        if not head:
            # The legacy page used HTML's optional head tags. Make that implicit
            # head explicit while keeping its body and existing content intact.
            html_tag = re.search(r"<html\b[^>]*>", source, re.I)
            body_tag = re.search(r"<body\b[^>]*>", source, re.I)
            if not html_tag or not body_tag or html_tag.end() > body_tag.start():
                raise ValueError(f"Missing head: {path}")
            source = (source[:html_tag.end()] + "<head>" + source[html_tag.end():body_tag.start()]
                      + "</head>" + source[body_tag.start():])
            head = HEAD_RE.search(source)
            assert head is not None
        kind, category, indexable = classify(path, ledger)
        body = source[head.end():]
        body, citations = enhance_sources(body, add_jump=kind == "article")
        source = source[:head.end()] + body
        dates = DATE_RE.findall(body)
        if len(dates) != 1:
            raise ValueError(f"Expected one reader-visible update date: {path}: {dates}")
        modified = date.fromisoformat(dates[0]).isoformat()
        visible = PageText()
        visible.feed(body)
        if len(visible.headings) != 1 or not visible.headings[0]:
            raise ValueError(f"Expected one visible h1: {path}: {visible.headings}")
        heading = visible.headings[0]
        illustrations = []
        if path.startswith("unresolved/"):
            schema = re.search(r'<script type="application/ld\+json">([\s\S]*?)</script>', head.group(2))
            if schema:
                for item in json.loads(schema[1]).get("@graph", []):
                    if item.get("@type") == "ImageObject" and item.get("url","").startswith((BASE_URL + "assets/illustrations/", BASE_URL + "assets/features/specimen-", BASE_URL + "assets/features/study-")):
                        illustrations.append(item)
        image_path = (HOME_SOCIAL_IMAGE if path == "index.html"
                      else "assets/social/about--editor.png?v=mina" if path == "about/editor.html"
                      else "assets/social/unresolved-026-evidence-v1.png" if path == "unresolved/unresolved-026.html"
                      else "assets/social/" + path.removesuffix(".html").replace("/", "--") + ".png")
        if path == "chapters/01-01.html":
            image_path = "assets/social/chapters--01-01.png"
        pages.append({
            "path": path, "url": BASE_URL if path == "index.html" else BASE_URL + path,
            "title": (SITE_NAME + " | " + heading if kind == "home" else "編者について | " + SITE_NAME if kind == "page" else heading + " | " + SITE_NAME),
            "heading": heading,
            "description": "", "category": category, "indexable": indexable,
            "kind": kind, "image": BASE_URL + image_path,
            "existing_description": read_description(head.group(2)),
            "article_description": article_description(body, heading) if kind == "article" else "",
            "date_modified": modified, "citations": citations if kind == "article" else [],
            "sources_url": (BASE_URL + path + "#references") if 'id="references"' in body else "",
            "illustrations": illustrations,
            "paragraphs": visible.paragraphs, "source": source,
            "original_source": original_source, "head_match": head,
        })
    present = {page["path"] for page in pages}
    if missing := set(ledger) - present:
        raise ValueError(f"Article files are missing: {sorted(missing)}")
    existing_counts = Counter(page["existing_description"] for page in pages if page["existing_description"])
    duplicates = {value for value, count in existing_counts.items() if count > 1}
    topics = load_topics(root)
    if missing := set(topics) - set(ledger):
        raise ValueError(f"SEO topic paths not in article ledger: {sorted(missing)}")
    for page in pages:
        page["description"] = make_description(page, counts, duplicates)
        if entry := topics.get(page["path"]):
            validate_topic(page["path"], entry, page["source"])
            apply_page_topic(page, entry)
            page["seo_topic"] = entry
    for field in ("title", "description", "url", "image"):
        duplicate_values = [value for value, count in Counter(page[field] for page in pages).items() if count > 1]
        if duplicate_values:
            raise ValueError(f"Duplicate {field}: {duplicate_values}")
    changed = []
    inventory_pages = []
    for page in pages:
        source, match = page["source"], page["head_match"]
        replacement = make_head(page, match.group(2), category_urls, measurement_id, gtm_container_id)
        updated = source[:match.start(2)] + replacement + source[match.end(2):]
        # Keep the entire body and every character outside the head unchanged.
        assert updated[:match.start(2)] == source[:match.start(2)]
        assert updated[HEAD_RE.search(updated).end():] == source[match.end():]
        # The editor's separately composed ProfilePage has a Person as its main entity.
        if page["path"] == "about/editor.html":
            from apply_site_analytics import patch as patch_analytics
            updated = patch_analytics(page["original_source"], measurement_id, gtm_container_id, page["url"] if page["indexable"] else None)
        updated = with_fallback(updated, gtm_container_id)
        # JSON-LD changes must not leave the previous CSP hash behind.
        from site_security import refresh_inline_hashes
        updated = refresh_inline_hashes(updated)
        if updated != page["original_source"]:
            changed.append(page["path"])
            if not args.check:
                (root / page["path"]).write_text(updated, encoding="utf-8")
        inventory_pages.append({key: page[key] for key in (
            "path", "url", "title", "heading", "description", "category", "indexable", "kind", "image",
            "date_modified", "sources_url"
        )})
        inventory_pages[-1].update({key: page[key] for key in ("keywords", "about", "mentions") if key in page})
    inventory = {"schema_version": 2, "base_url": BASE_URL, "site_name": SITE_NAME, "pages": inventory_pages}
    encoded = json.dumps(inventory, ensure_ascii=False, indent=2) + "\n"
    destination = root / INVENTORY_PATH
    if not destination.exists() or destination.read_text(encoding="utf-8") != encoded:
        changed.append(INVENTORY_PATH)
        if not args.check:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(encoded, encoding="utf-8")
    changed.extend(sync_indexes(root, topics, args.check))
    print(json.dumps({"pages": len(pages), "articles": sum(page["kind"] == "article" for page in pages),
                      "indexable": sum(page["indexable"] for page in pages),
                      "by_kind": dict(Counter(page["kind"] for page in pages)),
                      "changed_files": len(changed), "check": args.check}, ensure_ascii=False))
    if args.check and changed:
        print("Stale files: " + ", ".join(changed[:12]) + (" ..." if len(changed) > 12 else ""))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
