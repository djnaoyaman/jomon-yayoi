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
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


BASE_URL = "https://djnaoyaman.github.io/jomon-yayoi/"
BASE_PATH = "/jomon-yayoi/"
SITE_NAME = "縄文・弥生の教科書 MINA"
HOME_SOCIAL_IMAGE = "assets/social/home-cover-02.png"
HOME_SOCIAL_IMAGE_ALT = "遮光器土偶を描いた『縄文・弥生の教科書 MINA』の表紙02"
INVENTORY_PATH = "docs/launch-url-inventory.json"
ANALYTICS_CONFIG_PATH = "tools/launch-config.json"
MEASUREMENT_ID_RE = re.compile(r"G-[A-Z0-9]{10}\Z")
HEAD_RE = re.compile(r"(<head\b[^>]*>)([\s\S]*?)(</head>)", re.I)
SCRIPT_RE = re.compile(r"<script\b([^>]*)>[\s\S]*?</script>", re.I)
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
    "現代にも受け継がれる縄文思想。": "features/thought.html",
}
MANAGED_NAMES = {"description", "viewport", "robots", "theme-color"}
MANAGED_RELS = {
    "canonical", "icon", "apple-touch-icon", "apple-touch-icon-precomposed",
    "mask-icon", "manifest",
}


def load_analytics_id(root: Path) -> str | None:
    """Read the public, non-secret stream ID; null keeps all analytics disabled."""
    config = json.loads((root / ANALYTICS_CONFIG_PATH).read_text(encoding="utf-8"))
    if (not isinstance(config, dict) or set(config) != {"schema_version", "ga4_measurement_id"}
            or type(config["schema_version"]) is not int or config["schema_version"] != 1):
        raise ValueError("Invalid launch-config.json schema")
    measurement_id = config["ga4_measurement_id"]
    if measurement_id is not None and (
        not isinstance(measurement_id, str) or not MEASUREMENT_ID_RE.fullmatch(measurement_id)
        or measurement_id in {"G-XXXXXXXXXX", "G-0000000000", "G-YYYYYYYYYY"}
    ):
        raise ValueError("ga4_measurement_id must be null or an issued G-XXXXXXXXXX measurement ID")
    return measurement_id


def analytics_csp_sources(measurement_id: str | None) -> dict[str, list[str]]:
    # Google's documented configuration without Ads features. No ad networks.
    # https://developers.google.com/tag-platform/security/guides/csp
    if measurement_id is None:
        return {"script-src": [], "img-src": [], "connect-src": []}
    return {
        "script-src": ["https://www.googletagmanager.com"],
        "img-src": ["https://www.googletagmanager.com", "https://*.google-analytics.com"],
        "connect-src": ["https://www.googletagmanager.com", "https://*.google-analytics.com", "https://*.google.com"],
    }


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


def classify(path: str, ledger: dict[str, dict[str, str]]) -> tuple[str, str, bool]:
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
    if kind == "guide":
        return bounded_description(existing or "記事の探し方、ページの共有、スマートフォンのホーム画面への追加方法を案内する、縄文・弥生の教科書 MINA の使い方です。")
    if path == "atlas.html":
        return "北の縄文をめぐる。北海道・北東北の縄文遺跡群を構成する17遺跡の位置索引です。緯度経度に基づく位置図と、各遺跡の個別解説・地図へのリンクをまとめています。"
    if kind == "collection":
        category, intro = COLLECTIONS[path.split("/", 1)[0]]
        return f"{category}{counts[category]}記事の一覧。{intro}縄文・弥生の教科書 MINA の各記事と出典へ進めます。"
    summary = existing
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
    return HOME_SOCIAL_IMAGE_ALT if page["path"] == "index.html" else page["heading"] + " | " + SITE_NAME


def schema_graph(page: dict, category_urls: dict[str, str]) -> dict:
    url, image, kind = page["url"], page["image"], page["kind"]
    publisher_id, site_id = BASE_URL + "#publisher", BASE_URL + "#website"
    graph = [
        {"@type": "Organization", "@id": publisher_id, "name": "MINA", "url": BASE_URL},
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
        graph.append({
            "@type": "Article", "@id": article_id, "url": url,
            "headline": page["heading"], "description": page["description"],
            "inLanguage": "ja", "articleSection": page["category"], "image": image,
            "author": {"@id": publisher_id}, "publisher": {"@id": publisher_id},
            "mainEntityOfPage": {"@id": url + "#webpage"},
        })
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
              measurement_id: str | None = None) -> str:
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
    analytics_attribute = f' data-measurement-id="{esc(measurement_id)}"' if measurement_id else ""
    shared += [f'<script type="application/ld+json">{schema}</script>',
               f'<script src="{BASE_PATH}assets/analytics.js"{analytics_attribute} defer></script>',
               f'<script src="{BASE_PATH}assets/launch.js" defer></script>']
    unchanged = clean_head(old_head)
    return "\n" + "\n".join(metadata) + ("\n" + unchanged if unchanged else "") + "\n" + "\n".join(shared) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--check", action="store_true", help="Report stale generated output without writing it")
    args = parser.parse_args()
    root = args.root.resolve()
    measurement_id = load_analytics_id(root)
    with (root / "docs/production-ledger.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    ledger = {row["公開URL相対パス"]: row for row in rows}
    if len(ledger) != len(rows) or len(ledger) != 570:
        raise ValueError("The launch article ledger must contain 570 unique article paths")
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
        visible = PageText()
        visible.feed(source[head.end():])
        if len(visible.headings) != 1 or not visible.headings[0]:
            raise ValueError(f"Expected one visible h1: {path}: {visible.headings}")
        kind, category, indexable = classify(path, ledger)
        heading = visible.headings[0]
        image_path = (HOME_SOCIAL_IMAGE if path == "index.html"
                      else "assets/social/" + path.removesuffix(".html").replace("/", "--") + ".png")
        pages.append({
            "path": path, "url": BASE_URL if path == "index.html" else BASE_URL + path,
            "title": heading + " | " + SITE_NAME, "heading": heading,
            "description": "", "category": category, "indexable": indexable,
            "kind": kind, "image": BASE_URL + image_path,
            "existing_description": read_description(head.group(2)),
            "paragraphs": visible.paragraphs, "source": source,
            "original_source": original_source, "head_match": head,
        })
    present = {page["path"] for page in pages}
    if missing := set(ledger) - present:
        raise ValueError(f"Article files are missing: {sorted(missing)}")
    existing_counts = Counter(page["existing_description"] for page in pages if page["existing_description"])
    duplicates = {value for value, count in existing_counts.items() if count > 1}
    for page in pages:
        page["description"] = make_description(page, counts, duplicates)
    for field in ("title", "description", "url", "image"):
        duplicate_values = [value for value, count in Counter(page[field] for page in pages).items() if count > 1]
        if duplicate_values:
            raise ValueError(f"Duplicate {field}: {duplicate_values}")
    changed = []
    inventory_pages = []
    for page in pages:
        source, match = page["source"], page["head_match"]
        replacement = make_head(page, match.group(2), category_urls, measurement_id)
        updated = source[:match.start(2)] + replacement + source[match.end(2):]
        # Keep the entire body and every character outside the head unchanged.
        assert updated[:match.start(2)] == source[:match.start(2)]
        assert updated[HEAD_RE.search(updated).end():] == source[match.end():]
        if updated != page["original_source"]:
            changed.append(page["path"])
            if not args.check:
                (root / page["path"]).write_text(updated, encoding="utf-8")
        inventory_pages.append({key: page[key] for key in (
            "path", "url", "title", "heading", "description", "category", "indexable", "kind", "image"
        )})
    inventory = {"schema_version": 2, "base_url": BASE_URL, "site_name": SITE_NAME, "pages": inventory_pages}
    encoded = json.dumps(inventory, ensure_ascii=False, indent=2) + "\n"
    destination = root / INVENTORY_PATH
    if not destination.exists() or destination.read_text(encoding="utf-8") != encoded:
        changed.append(INVENTORY_PATH)
        if not args.check:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(encoded, encoding="utf-8")
    print(json.dumps({"pages": len(pages), "articles": sum(page["kind"] == "article" for page in pages),
                      "indexable": sum(page["indexable"] for page in pages),
                      "by_kind": dict(Counter(page["kind"] for page in pages)),
                      "changed_files": len(changed), "check": args.check}, ensure_ascii=False))
    if args.check and changed:
        print("Stale files: " + ", ".join(changed[:12]) + (" ..." if len(changed) > 12 else ""))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
