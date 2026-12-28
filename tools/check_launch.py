#!/usr/bin/env python3
"""Audit the launch inventory and, with --live, the exact published bytes.

Uses only Python's standard library. This checks machine-observable publishing
properties; it does not claim historical review, physical-device testing,
social-network previews, analytics reception, or search-engine indexing.

Run after prepare_launch.py, card/icon generation, and finalize_launch.py:
    python3 tools/check_launch.py
    python3 tools/check_launch.py --live
"""
from __future__ import annotations

import argparse
import base64
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from prepare_launch import analytics_csp_sources, load_analytics_id, load_gtm_id
from gtm_shared import GTM_VERSION, public_path


ROOT = Path(__file__).resolve().parents[1]
LIMITATIONS = [
    "スマートフォン実機での表示・操作は、この自動検査では未確認。",
    "SNS各社の実際のカードプレビュー・キャッシュ更新は未確認。",
    "GA4の実受信はこの静的・HTTP監査の対象外。測定IDがnullの場合は外部計測を無効化しています。",
    "Google Search Consoleの設定・取得・登録は、この静的・HTTP監査の対象外。確認結果はlaunch-google-audit.jsonに記録。",
    "歴史記述・出典内容・ルビの専門的な正確性は、この公開監査の対象外。",
    "外部出典サイトの到達性・内容とホストルートのrobots.txtの管理状態は対象外。",
]
REQUIRED_META = (
    "description", "robots", "og:type", "og:site_name", "og:title", "og:description",
    "og:url", "og:image", "og:image:width", "og:image:height", "og:image:alt",
    "twitter:card", "twitter:title", "twitter:description", "twitter:image",
    "twitter:image:alt",
)
PAGE_TYPES = {"WebPage", "CollectionPage", "SearchResultsPage", "AboutPage", "ProfilePage"}


def stamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def norm(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value or "").split())


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Page(HTMLParser):
    """Collect actual head fields, links, IDs and ruby-free h1 text."""

    def __init__(self, text: str):
        super().__init__(convert_charrefs=True)
        self.head_depth = 0
        self.head_count = 0
        self.titles: list[str] = []
        self.title_parts: list[str] | None = None
        self.meta: dict[str, list[str]] = defaultdict(list)
        self.canonicals: list[str] = []
        self.charsets: list[str] = []
        self.csp: list[str] = []
        self.links: list[dict] = []
        self.references: list[dict] = []
        self.ids: list[str] = []
        self.h1: list[str] = []
        self.h1_parts: list[str] | None = None
        self.ruby_skip = 0
        self.scripts: list[dict] = []
        self.script: dict | None = None
        self.inline_handlers: list[dict] = []
        self.base_tags: list[str] = []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {key.lower(): value or "" for key, value in attrs}
        if tag == "head":
            self.head_depth += 1
            self.head_count += 1
        if tag == "title" and self.head_depth:
            self.title_parts = []
        if tag == "h1":
            self.h1_parts = []
            self.ruby_skip = 0
        if tag in ("rt", "rp") and self.h1_parts is not None:
            self.ruby_skip += 1
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "a" and a.get("name") and a["name"] != a.get("id"):
            self.ids.append(a["name"])
        if tag == "meta" and self.head_depth:
            key = (a.get("property") or a.get("name") or "").lower()
            if key:
                self.meta[key].append(a.get("content", ""))
            if "charset" in a:
                self.charsets.append(a["charset"].lower())
            if a.get("http-equiv", "").lower() == "content-security-policy":
                self.csp.append(a.get("content", ""))
        if tag == "link" and self.head_depth:
            self.links.append(a)
            if "canonical" in a.get("rel", "").lower().split():
                self.canonicals.append(a.get("href", ""))
        if tag == "base":
            self.base_tags.append(a.get("href", ""))
        if tag == "script":
            self.script = {"attrs": a, "text": "", "line": self.getpos()[0], "in_head": bool(self.head_depth)}
        for key in ("href", "src", "xlink:href"):
            if key in a:
                self.references.append({"value": a[key], "tag": tag, "attribute": key, "line": self.getpos()[0]})
        if "srcset" in a and not a["srcset"].lstrip().startswith("data:"):
            for item in a["srcset"].split(","):
                if item.strip():
                    self.references.append({"value": item.strip().split()[0], "tag": tag,
                                            "attribute": "srcset", "line": self.getpos()[0]})
        for key in a:
            if key.startswith("on"):
                self.inline_handlers.append({"tag": tag, "attribute": key, "line": self.getpos()[0]})

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag in ("script", "head", "title", "h1", "rt", "rp"):
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title" and self.title_parts is not None:
            self.titles.append("".join(self.title_parts).strip())
            self.title_parts = None
        if tag in ("rt", "rp") and self.h1_parts is not None:
            self.ruby_skip = max(0, self.ruby_skip - 1)
        if tag == "h1" and self.h1_parts is not None:
            self.h1.append("".join(self.h1_parts).strip())
            self.h1_parts = None
        if tag == "script" and self.script is not None:
            self.scripts.append(self.script)
            self.script = None
        if tag == "head":
            self.head_depth = max(0, self.head_depth - 1)

    def handle_data(self, data: str) -> None:
        if self.title_parts is not None:
            self.title_parts.append(data)
        if self.h1_parts is not None and not self.ruby_skip:
            self.h1_parts.append(data)
        if self.script is not None:
            self.script["text"] += data


def image_info(data: bytes) -> dict:
    """Read PNG/JPEG/WebP/GIF/ICO/SVG dimensions without rendering or editing."""
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        width, height = struct.unpack(">II", data[16:24])
        return {"format": "png", "width": width, "height": height}
    if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
        width, height = struct.unpack("<HH", data[6:10])
        return {"format": "gif", "width": width, "height": height}
    if data.startswith(b"\x00\x00\x01\x00") and len(data) >= 6:
        count = struct.unpack("<H", data[4:6])[0]
        sizes = []
        for i in range(count):
            start = 6 + 16 * i
            if start + 16 > len(data):
                raise ValueError("Truncated ICO directory")
            width, height = data[start] or 256, data[start + 1] or 256
            length, offset = struct.unpack("<II", data[start + 8:start + 16])
            if offset + length > len(data):
                raise ValueError("ICO entry points beyond the file")
            sizes.append([width, height])
        return {"format": "ico", "sizes": sizes}
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        pos = 12
        while pos + 8 <= len(data):
            kind = data[pos:pos + 4]
            size = int.from_bytes(data[pos + 4:pos + 8], "little")
            chunk = data[pos + 8:pos + 8 + size]
            if kind == b"VP8X" and len(chunk) >= 10:
                return {"format": "webp", "width": 1 + int.from_bytes(chunk[4:7], "little"),
                        "height": 1 + int.from_bytes(chunk[7:10], "little")}
            if kind == b"VP8 " and len(chunk) >= 10 and chunk[3:6] == b"\x9d\x01\x2a":
                w, h = struct.unpack("<HH", chunk[6:10])
                return {"format": "webp", "width": w & 0x3FFF, "height": h & 0x3FFF}
            if kind == b"VP8L" and len(chunk) >= 5 and chunk[0] == 0x2F:
                bits = int.from_bytes(chunk[1:5], "little")
                return {"format": "webp", "width": (bits & 0x3FFF) + 1, "height": ((bits >> 14) & 0x3FFF) + 1}
            pos += 8 + size + (size & 1)
        raise ValueError("WebP dimensions missing")
    if data.startswith(b"\xff\xd8"):
        pos = 2
        while pos + 4 <= len(data):
            if data[pos] != 0xFF:
                pos += 1
                continue
            while pos < len(data) and data[pos] == 0xFF:
                pos += 1
            if pos >= len(data):
                break
            marker = data[pos]
            pos += 1
            if marker in (0xD8, 0xD9, 0x01) or 0xD0 <= marker <= 0xD7:
                continue
            length = int.from_bytes(data[pos:pos + 2], "big")
            if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
                height, width = struct.unpack(">HH", data[pos + 3:pos + 7])
                return {"format": "jpeg", "width": width, "height": height}
            if length < 2:
                break
            pos += length
        raise ValueError("JPEG dimensions missing")
    if b"<svg" in data[:4096]:
        svg = ET.fromstring(data.decode("utf-8-sig"))
        def scalar(value: str) -> float | None:
            match = re.fullmatch(r"([\d.]+)(?:px)?", value or "")
            return float(match[1]) if match else None
        width, height = scalar(svg.get("width", "")), scalar(svg.get("height", ""))
        if width is None or height is None:
            box = re.split(r"[ ,]+", svg.get("viewBox", "").strip())
            if len(box) == 4:
                width, height = float(box[2]), float(box[3])
        return {"format": "svg", "width": width, "height": height}
    raise ValueError("Unrecognized image format")


class Audit:
    def __init__(self, root: Path, inventory: dict):
        self.root = root
        self.inventory = inventory
        self.base = inventory["base_url"]
        self.base_parts = urlsplit(self.base)
        self.pages = inventory["pages"]
        self.issues: list[dict] = []
        self.parsed: dict[str, Page] = {}
        self.page_results: list[dict] = []
        self.resources: dict[str, dict] = {}
        self.image_results: list[dict] = []
        self.icon_results: list[dict] = []
        self.reference_count = 0
        self.fragment_count = 0
        self.duplicates: dict[str, list[dict]] = {}
        self.started_at = stamp()
        self.analytics_id = load_analytics_id(root)
        self.gtm_id = load_gtm_id(root)

    def issue(self, code: str, path: str, message: str, details=None, severity="error") -> None:
        item = {"severity": severity, "code": code, "path": path, "message": message}
        if details is not None:
            item["details"] = details
        self.issues.append(item)

    def local(self, url: str) -> Path | None:
        parts = urlsplit(url)
        if parts.netloc != self.base_parts.netloc or not parts.path.startswith(self.base_parts.path):
            return None
        path = unquote(parts.path[len(self.base_parts.path):])
        result = self.root / path
        if parts.path.endswith("/"):
            result = result / "index.html"
        result = result.resolve()
        if not result.is_relative_to(self.root):
            return None
        return result

    def resource(self, url: str, kind: str = "asset") -> dict | None:
        url = urlsplit(url)._replace(query="", fragment="").geturl()
        local = self.local(url)
        if not local or not local.is_file():
            return None
        if url not in self.resources:
            data = local.read_bytes()
            self.resources[url] = {"url": url, "path": str(local.relative_to(self.root)),
                                   "kind": kind, "sha256": digest(data), "bytes": len(data)}
            if local.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg", ".gif", ".ico", ".svg"}:
                try:
                    self.resources[url]["image"] = image_info(data)
                except (ValueError, ET.ParseError, UnicodeError, struct.error) as error:
                    self.issue("image_decode", str(local.relative_to(self.root)), str(error))
        if kind in ("social_image", "icon", "manifest", "sitemap"):
            self.resources[url]["kind"] = kind
        return self.resources[url]

    def parse_file(self, path: str) -> Page | None:
        if path in self.parsed:
            return self.parsed[path]
        try:
            parsed = Page((self.root / path).read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, ValueError) as error:
            self.issue("html_read", path, str(error))
            return None
        self.parsed[path] = parsed
        return parsed

    def json_ld(self, path: str, expected: dict, parsed: Page) -> None:
        scripts = [s for s in parsed.scripts if s["attrs"].get("type", "").lower() == "application/ld+json"]
        if len(scripts) != 1:
            self.issue("jsonld_count", path, "JSON-LDブロックは1組である必要があります。", len(scripts))
            return
        try:
            data = json.loads(scripts[0]["text"])
        except (json.JSONDecodeError, TypeError) as error:
            self.issue("jsonld_parse", path, str(error))
            return
        if not isinstance(data, dict) or data.get("@context") != "https://schema.org":
            self.issue("jsonld_context", path, "schema.orgのcontextとオブジェクトを確認できません。")
            return
        nodes = data.get("@graph", [data])
        if not isinstance(nodes, list) or not all(isinstance(n, dict) for n in nodes):
            self.issue("jsonld_graph", path, "JSON-LD graphが不正です。")
            return
        def has_type(node: dict, values: set[str]) -> bool:
            types = node.get("@type", [])
            return bool(set(types if isinstance(types, list) else [types]) & values)
        primary = [n for n in nodes if has_type(n, PAGE_TYPES)]
        if len(primary) != 1:
            self.issue("jsonld_webpage_count", path, "WebPage相当ノードが1件ではありません。", len(primary))
        else:
            item = primary[0]
            expected_fields = {"url": expected["url"], "name": expected["title"], "description": expected["description"]}
            for key, value in expected_fields.items():
                if item.get(key) != value:
                    self.issue("jsonld_webpage_value", path, f"WebPage.{key}が台帳と異なります。", {"actual": item.get(key), "expected": value})
            if item.get("inLanguage") not in ("ja", "ja-JP"):
                self.issue("jsonld_language", path, "WebPageの言語が日本語ではありません。")
            image = item.get("primaryImageOfPage", {})
            image_id = image.get("@id") if isinstance(image, dict) else image
            if image_id != expected["image"]:
                self.issue("jsonld_primary_image", path, "WebPageの主画像がOG画像と一致しません。", image_id)
        images = [n for n in nodes if has_type(n, {"ImageObject"})]
        if not any(n.get("url") == expected["image"] and n.get("width") == 1200 and n.get("height") == 630 for n in images):
            self.issue("jsonld_image", path, "1200×630の正しいImageObjectを確認できません。")
        articles = [n for n in nodes if has_type(n, {"Article"})]
        if expected.get("kind") == "article":
            if len(articles) != 1:
                self.issue("jsonld_article_count", path, "記事のArticleノードが1件ではありません。", len(articles))
            else:
                item = articles[0]
                for key, value in {"url": expected["url"], "headline": expected["heading"],
                                   "description": expected["description"], "image": expected["image"]}.items():
                    if item.get(key) != value:
                        self.issue("jsonld_article_value", path, f"Article.{key}が台帳と異なります。")
                expected_date = expected.get("date_modified")
                if expected_date and (item.get("dateModified") != expected_date or primary and primary[0].get("dateModified") != expected_date):
                    self.issue("jsonld_modified", path, "記事とページのdateModifiedが台帳と一致しません。")
                citations = item.get("citation", [])
                visible_links = {r["value"] for r in parsed.references if r["tag"] == "a"}
                if not isinstance(citations, list) or any(not isinstance(x, dict) or x.get("@type") != "CreativeWork" or not x.get("name") or x.get("url") not in visible_links for x in citations):
                    self.issue("jsonld_citation", path, "記事に表示される出典リンクとcitationが一致しません。")
                if expected.get("sources_url") and (
                    parsed.ids.count("references") != 1 or "#references" not in visible_links
                ):
                    self.issue("sources_anchor", path, "出典への本文リンク・安定したアンカーがありません。")
                target = item.get("mainEntityOfPage", {})
                target_id = target.get("@id") if isinstance(target, dict) else target
                if target_id != expected["url"] + "#webpage":
                    self.issue("jsonld_article_page", path, "ArticleのmainEntityOfPageが正規ページを参照していません。")
        elif articles:
            self.issue("jsonld_unexpected_article", path, "記事以外のページにArticleが付いています。")
        for breadcrumb in [n for n in nodes if has_type(n, {"BreadcrumbList"})]:
            items = breadcrumb.get("itemListElement", [])
            if not isinstance(items, list) or not items:
                self.issue("jsonld_breadcrumb", path, "パンくずの項目が空または不正です。")
                continue
            positions = [item.get("position") for item in items if isinstance(item, dict)]
            if positions != list(range(1, len(items) + 1)):
                self.issue("jsonld_breadcrumb_positions", path, "パンくずの順番が連続していません。", positions)
            for item in items:
                if not isinstance(item, dict):
                    continue
                link = item.get("item", "")
                link = link.get("@id", link.get("url", "")) if isinstance(link, dict) else link
                if not isinstance(link, str) or not link.startswith(self.base):
                    self.issue("jsonld_breadcrumb_url", path, "パンくずURLがサイト内の絶対URLではありません。", link)
                elif not (self.local(link) and self.local(link).is_file()):
                    self.issue("jsonld_breadcrumb_missing", path, "パンくずのリンク先が存在しません。", link)
            last = items[-1].get("item", "") if isinstance(items[-1], dict) else ""
            last = last.get("@id", last.get("url", "")) if isinstance(last, dict) else last
            if last != expected["url"]:
                self.issue("jsonld_breadcrumb_last", path, "パンくずの末尾が正規URLと異なります。", last)

    def csp_check(self, path: str, parsed: Page) -> None:
        if len(parsed.csp) != 1:
            self.issue("csp_count", path, "CSP metaが1件ではありません。", len(parsed.csp))
            return
        directives = {}
        for declaration in parsed.csp[0].split(";"):
            tokens = declaration.strip().split()
            if tokens:
                directives[tokens[0].lower()] = tokens[1:]
        allowed = directives.get("script-src-elem", directives.get("script-src", directives.get("default-src", [])))
        if "'unsafe-inline'" in allowed or "'unsafe-eval'" in allowed:
            self.issue("csp_unsafe_script", path, "scriptポリシーがunsafe-inlineまたはunsafe-evalを許可しています。")
        for script in parsed.scripts:
            source = script["attrs"].get("src")
            if source:
                absolute = urlsplit(urljoin(self.base, source))
                origin = f"{absolute.scheme}://{absolute.netloc}"
                same_origin = absolute.netloc == self.base_parts.netloc and absolute.scheme == self.base_parts.scheme
                if not ((same_origin and "'self'" in allowed) or origin in allowed):
                    self.issue("csp_external_script", path, "scriptの読み込み元がCSPで許可されていません。", source)
                continue
            value = "'sha256-" + base64.b64encode(hashlib.sha256(script["text"].encode("utf-8")).digest()).decode("ascii") + "'"
            if value not in allowed:
                self.issue("csp_inline_hash", path, "inline scriptの実内容に対応するCSP hashがありません。", {"line": script["line"], "required": value})
        if parsed.inline_handlers:
            self.issue("csp_inline_handlers", path, "inlineイベント属性は現在のCSPで実行できません。", parsed.inline_handlers)
        if parsed.base_tags:
            self.issue("csp_base_tag", path, "baseタグが残っています。", parsed.base_tags)
        expected_sources = analytics_csp_sources(self.analytics_id, self.gtm_id)
        for directive in ("script-src", "img-src", "connect-src", "frame-src"):
            values = allowed if directive == "script-src" else directives.get(directive, directives.get("default-src", []))
            external = {value for value in values if not value.startswith("'") and value != "data:"}
            if external != set(expected_sources[directive]):
                self.issue("analytics_csp", path, "計測設定とCSPの外部許可先が一致しません。", {
                    "directive": directive, "actual": sorted(external), "expected": expected_sources[directive]})

    def analytics_check(self, path: str, parsed: Page, expected: dict) -> None:
        expected_src = self.base_parts.path + "assets/analytics.js" + (f"?v={GTM_VERSION}" if self.gtm_id else "")
        runtimes = [script for script in parsed.scripts
                    if urlsplit(script["attrs"].get("src", "")).path.endswith("/assets/analytics.js")]
        approved = bool(expected["indexable"] and self.gtm_id)
        if len(runtimes) != int(approved):
            self.issue("analytics_runtime_count", path, "許可ページのみ共通計測scriptが1件必要です。", len(runtimes))
        elif approved:
            runtime = runtimes[0]
            attrs = runtime["attrs"]
            if attrs.get("src") != expected_src or "defer" not in attrs or "async" in attrs or not runtime["in_head"]:
                self.issue("analytics_runtime_tag", path, "計測scriptのパス・defer・head配置が不正です。", attrs)
            if attrs.get("data-measurement-id", "") != (self.analytics_id or ""):
                self.issue("analytics_measurement_id", path, "測定IDが設定ファイルと一致しません。", attrs.get("data-measurement-id"))
            if attrs.get("data-gtm-container-id", "") != (self.gtm_id or ""):
                self.issue("analytics_gtm_id", path, "コンテナIDが設定ファイルと一致しません。", attrs.get("data-gtm-container-id"))
            if attrs.get("data-mina-page") != public_path(expected["url"]):
                self.issue("analytics_route_marker", path, "計測許可パスが正規URLと一致しません。")
            launch = [script for script in parsed.scripts
                      if urlsplit(script["attrs"].get("src", "")).path.endswith("/assets/launch.js")]
            if len(launch) != 1 or parsed.scripts.index(runtime) >= parsed.scripts.index(launch[0]):
                self.issue("analytics_runtime_order", path, "計測scriptが共通UI scriptより前に1回だけ読み込まれていません。")
        for ref in parsed.references:
            if ref["tag"] == "iframe" and (urlsplit(ref["value"]).hostname or "").endswith(("googletagmanager.com", "google-analytics.com")):
                self.issue("analytics_iframe", path, "同意前に送信するiframeは許可されません。")
        for script in parsed.scripts:
            attrs = script["attrs"]
            host = urlsplit(urljoin(self.base, attrs.get("src", ""))).hostname or ""
            if host.endswith(("googletagmanager.com", "google-analytics.com")):
                self.issue("analytics_duplicate_tag", path, "共通計測script以外のGoogleタグが残っています。", attrs.get("src"))
            if (not attrs.get("src") and attrs.get("type", "").lower() != "application/ld+json"
                    and re.search(r"\b(?:gtag\s*\(|dataLayer\b)", script["text"])):
                self.issue("analytics_duplicate_init", path, "共通計測script以外のGoogleタグ初期化が残っています。")

    def references_check(self, path: str, expected: dict, parsed: Page) -> None:
        for reference in parsed.references:
            value = reference["value"].strip()
            if value.lower().startswith("javascript:"):
                self.issue("javascript_link", path, "javascript:リンクが残っています。", reference)
                continue
            if not value or value.startswith(("data:", "mailto:", "tel:", "blob:")):
                continue
            resolved = urljoin(expected["url"], value)
            target = self.local(resolved)
            if target is None:
                continue
            self.reference_count += 1
            if not target.is_file():
                self.issue("internal_target_missing", path, "内部リンク・アセットの実体がありません。", reference)
                continue
            fragment = unquote(urlsplit(resolved).fragment.split(":~:text=", 1)[0])
            if fragment and target.suffix.lower() in (".html", ".svg"):
                self.fragment_count += 1
                if target.suffix.lower() == ".html":
                    other = self.parse_file(str(target.relative_to(self.root)))
                    ids = set(other.ids) if other else set()
                else:
                    try:
                        ids = {n.attrib["id"] for n in ET.fromstring(target.read_bytes()).iter() if "id" in n.attrib}
                    except ET.ParseError:
                        ids = set()
                if fragment not in ids:
                    self.issue("internal_fragment_missing", path, "リンク先のfragmentが存在しません。", reference)
            if target.suffix.lower() != ".html":
                self.resource(resolved)

        if path == "index.html":
            # The other four covers are selected by JS rather than an HTML src.
            # Read only these fixed quoted paths; never execute page scripts.
            cover_paths = {
                match.group(2)
                for script in parsed.scripts
                for match in re.finditer(r"(['\"])(assets/covers/portrait-[0-9]{2}\.webp)\1", script["text"])
            }
            for value in sorted(cover_paths):
                self.reference_count += 1
                resolved = urljoin(expected["url"], value)
                if self.resource(resolved) is None:
                    self.issue("cover_asset_missing", path, "表紙切り替えで使う画像の実体がありません。", value)

    def icon(self, url: str, declared: str, origin: str) -> None:
        asset = self.resource(url, "icon")
        if asset is None:
            self.issue("icon_missing", origin, "アイコンファイルが存在しません。", url)
            return
        info = asset.get("image", {})
        if not info:
            return
        actual = info.get("sizes") or [[info.get("width"), info.get("height")]]
        expected_sizes = [list(map(int, item.split("x"))) for item in declared.lower().split()
                          if re.fullmatch(r"\d+x\d+", item)]
        for size in expected_sizes:
            if size not in actual:
                self.issue("icon_dimensions", origin, "宣言されたアイコン寸法と実体が異なります。", {"url": url, "declared": size, "actual": actual})
        entry = {"url": url, "path": asset["path"], "declared_sizes": declared, **info}
        if entry not in self.icon_results:
            self.icon_results.append(entry)

    def manifest_check(self, url: str) -> None:
        asset = self.resource(url, "manifest")
        if asset is None:
            self.issue("manifest_missing", "", "manifestの実体がありません。", url)
            return
        try:
            data = json.loads((self.root / asset["path"]).read_text())
        except (OSError, json.JSONDecodeError) as error:
            self.issue("manifest_parse", asset["path"], str(error))
            return
        for key in ("start_url", "scope"):
            value = data.get(key)
            if not value or not urljoin(url, value).startswith(self.base):
                self.issue("manifest_scope", asset["path"], f"{key}がプロジェクト範囲と一致しません。", value)
        icons = data.get("icons", [])
        if not icons:
            self.issue("manifest_icons", asset["path"], "manifestにアイコンがありません。")
        for item in icons:
            self.icon(urljoin(url, item.get("src", "")), item.get("sizes", ""), asset["path"])

    def sitemap_check(self) -> dict:
        path = self.root / "sitemap.xml"
        expected = {p["url"] for p in self.pages if p.get("indexable")}
        try:
            tree = ET.fromstring(path.read_bytes())
            ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            nodes = tree.findall("s:url", ns)
            lastmods = {n.findtext("s:loc", namespaces=ns): n.findtext("s:lastmod", namespaces=ns) for n in nodes}
            urls = [n.findtext("s:loc", namespaces=ns) for n in nodes]
            for p in self.pages:
                if p.get("indexable") and p.get("date_modified") and lastmods.get(p["url"]) != p["date_modified"]:
                    self.issue("sitemap_lastmod", "sitemap.xml", "更新日が記事台帳と一致しません。", p["url"])
        except (OSError, ET.ParseError) as error:
            self.issue("sitemap_read", "sitemap.xml", str(error))
            return {"expected": len(expected), "actual": None}
        missing, extra = sorted(expected - set(urls)), sorted(set(urls) - expected)
        duplicate = [url for url, count in Counter(urls).items() if count > 1]
        if missing or extra or duplicate:
            self.issue("sitemap_set", "sitemap.xml", "indexableな正規URLの集合と一致しません。", {"missing": missing, "extra": extra, "duplicates": duplicate})
        self.resource(urljoin(self.base, "sitemap.xml"), "sitemap")
        return {"expected": len(expected), "actual": len(urls), "missing": missing, "extra": extra, "duplicates": duplicate}

    def run(self) -> dict:
        paths = [p["path"] for p in self.pages]
        for path, count in Counter(paths).items():
            if count != 1:
                self.issue("inventory_path_duplicate", path, "台帳のファイルが重複しています。", count)
        actual_html = {str(p.relative_to(self.root)) for p in self.root.rglob("*.html")
                       if ".git" not in p.relative_to(self.root).parts and "node_modules" not in p.relative_to(self.root).parts}
        if actual_html != set(paths):
            self.issue("inventory_coverage", "docs/launch-url-inventory.json", "台帳と実HTMLの集合が一致しません。",
                       {"unlisted_html": sorted(actual_html - set(paths)), "missing_html": sorted(set(paths) - actual_html)})
        value_maps = {key: defaultdict(list) for key in ("title", "description", "canonical", "og:url", "og:image")}
        image_hashes = defaultdict(list)
        manifests = set()
        for expected in self.pages:
            path = expected["path"]
            parsed = self.parse_file(path)
            if parsed is None:
                continue
            if parsed.head_count != 1:
                self.issue("head_count", path, "headが1件ではありません。", parsed.head_count)
            if len(parsed.titles) != 1:
                self.issue("title_count", path, "titleが1件ではありません。", len(parsed.titles))
            elif parsed.titles[0] != expected["title"]:
                self.issue("title_inventory", path, "titleが台帳と異なります。", parsed.titles[0])
            if parsed.charsets != ["utf-8"]:
                self.issue("charset", path, "UTF-8宣言が1件ではありません。", parsed.charsets)
            if len(parsed.meta.get("viewport", [])) != 1:
                self.issue("viewport_count", path, "viewport宣言が1件ではありません。")
            for key in REQUIRED_META:
                values = parsed.meta.get(key, [])
                if len(values) != 1 or not values[0].strip():
                    self.issue("meta_count", path, f"{key}が有効な1件ではありません。", values)
            for key, values in parsed.meta.items():
                if key.startswith(("og:", "twitter:")) and len(values) > 1:
                    self.issue("social_meta_duplicate", path, f"{key}が複数あります。", values)
            expected_meta = {"description": expected["description"], "og:title": expected["title"],
                             "og:description": expected["description"], "og:url": expected["url"],
                             "og:image": expected["image"], "og:image:width": "1200", "og:image:height": "630",
                             "twitter:card": "summary_large_image", "twitter:title": expected["title"],
                             "twitter:description": expected["description"], "twitter:image": expected["image"]}
            for key, value in expected_meta.items():
                if len(parsed.meta.get(key, [])) == 1 and parsed.meta[key][0] != value:
                    self.issue("meta_inventory", path, f"{key}が台帳と異なります。", {"actual": parsed.meta[key][0], "expected": value})
            if parsed.canonicals != [expected["url"]]:
                self.issue("canonical", path, "canonicalが台帳どおりの1件ではありません。", parsed.canonicals)
            if not expected["url"].startswith(self.base) or urlsplit(expected["url"]).scheme != "https":
                self.issue("canonical_scope", path, "正規URLが公開HTTPSの範囲外です。", expected["url"])
            robots = {t.lower() for value in parsed.meta.get("robots", []) for t in re.split(r"[\s,;]+", value) if t}
            if bool(expected.get("indexable")) == ("noindex" in robots):
                self.issue("robots_indexability", path, "robotsが台帳のindexable指定と異なります。", sorted(robots))
            if len(parsed.h1) != 1 or norm(parsed.h1[0]) != norm(expected["heading"]):
                self.issue("h1_inventory", path, "rubyの読みを除いたh1が台帳の見出し1件と一致しません。", {"actual": parsed.h1, "expected": expected["heading"]})
            repeated_ids = [value for value, count in Counter(parsed.ids).items() if count > 1]
            if repeated_ids:
                self.issue("duplicate_ids", path, "HTML内のidが重複しています。", repeated_ids)
            self.json_ld(path, expected, parsed)
            self.csp_check(path, parsed)
            self.analytics_check(path, parsed, expected)
            self.references_check(path, expected, parsed)
            for link in parsed.links:
                roles = link.get("rel", "").lower().split()
                url = urljoin(expected["url"], link.get("href", ""))
                if "icon" in roles or "apple-touch-icon" in roles or "apple-touch-icon-precomposed" in roles:
                    self.icon(url, link.get("sizes", ""), path)
                if "manifest" in roles:
                    manifests.add(url)
            if not any("icon" in a.get("rel", "").lower().split() for a in parsed.links):
                self.issue("icon_reference", path, "faviconへの参照がありません。")
            if not any("apple-touch-icon" in a.get("rel", "").lower().split() for a in parsed.links):
                self.issue("apple_icon_reference", path, "Apple Touch Iconへの参照がありません。")
            image = self.resource(expected["image"], "social_image")
            if image is None:
                self.issue("social_image_missing", path, "OG画像の実体がありません。", expected["image"])
            elif image.get("image") != {"format": "png", "width": 1200, "height": 630}:
                self.issue("social_image_dimensions", path, "OG画像が1200×630 PNGではありません。", image.get("image"))
            if image:
                image_hashes[image["sha256"]].append(path)
                self.image_results.append({"page": path, "url": expected["image"], "sha256": image["sha256"],
                                           "bytes": image["bytes"], **image.get("image", {})})
            actual_fields = {"title": parsed.titles[0] if parsed.titles else "",
                             "description": (parsed.meta.get("description") or [""])[0],
                             "canonical": parsed.canonicals[0] if parsed.canonicals else "",
                             "og:url": (parsed.meta.get("og:url") or [""])[0],
                             "og:image": (parsed.meta.get("og:image") or [""])[0]}
            for key, value in actual_fields.items():
                if value:
                    value_maps[key][norm(value)].append({"path": path, "indexable": expected.get("indexable", False)})
            self.page_results.append({"path": path, "url": expected["url"], "indexable": expected.get("indexable", False),
                                      "kind": expected.get("kind"), "sha256": digest((self.root / path).read_bytes()),
                                      "title": actual_fields["title"], "h1": parsed.h1, "og_image": actual_fields["og:image"]})
        for key, mapping in value_maps.items():
            groups = [{"value": value, "pages": rows} for value, rows in mapping.items() if len(rows) > 1]
            self.duplicates[key] = groups
            for group in groups:
                if sum(bool(p["indexable"]) for p in group["pages"]) > 1:
                    self.issue("site_metadata_duplicate", "", f"indexableなページ間で{key}が重複しています。", group)
                else:
                    self.issue("site_metadata_duplicate_noindex", "", f"noindexを含むページ間で{key}が重複しています。", group, severity="warning")
        for hash_value, pages in image_hashes.items():
            if len(pages) > 1:
                self.issue("social_image_hash_duplicate", "", "異なるページのOG画像の実バイトが同一です。", {"sha256": hash_value, "pages": pages})
        for url in sorted(manifests):
            self.manifest_check(url)
        if not manifests:
            self.issue("manifest_reference", "", "manifestへの参照がありません。")
        sitemap = self.sitemap_check()
        for name in ("robots.txt", "llms.txt"):
            if (self.root / name).is_file():
                self.resource(urljoin(self.base, name))
        return {
            "schema_version": 1, "mode": "static", "started_at": self.started_at, "finished_at": stamp(),
            "base_url": self.base, "source_commit": git_commit(self.root),
            "scope": {"inventory_pages": len(self.pages), "html_files": len(actual_html),
                      "indexable_pages": sum(bool(p.get("indexable")) for p in self.pages),
                      "internal_references_checked": self.reference_count, "fragments_checked": self.fragment_count,
                      "social_images": len(self.image_results), "unique_icon_declarations": len(self.icon_results),
                      "unique_assets": len(self.resources)},
            "summary": summary(self.issues), "issues": self.issues, "duplicates": self.duplicates,
            "sitemap": sitemap, "pages": self.page_results, "social_images": self.image_results,
            "icons": self.icon_results,
            "analytics": {"configured": self.analytics_id is not None or self.gtm_id is not None,
                          "gtm_container_id": self.gtm_id,
                          "measurement_id": self.analytics_id, "receipt_verified": False},
            "limitations": LIMITATIONS,
        }


def git_commit(root: Path) -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def summary(issues: list[dict]) -> dict:
    errors = sum(item["severity"] == "error" for item in issues)
    warnings = sum(item["severity"] == "warning" for item in issues)
    return {"errors": errors, "warnings": warnings, "automated_checks_passed": errors == 0}


def content_type_ok(kind: str, mime: str, image: dict | None) -> bool:
    if kind in ("page", "missing_page"):
        return mime in ("text/html", "application/xhtml+xml")
    if image:
        allowed = {"png": {"image/png"}, "jpeg": {"image/jpeg"}, "webp": {"image/webp"},
                   "gif": {"image/gif"}, "svg": {"image/svg+xml"},
                   "ico": {"image/x-icon", "image/vnd.microsoft.icon", "image/ico"}}
        return mime in allowed.get(image.get("format"), set())
    return True


def live_request(job: dict, root: Path, base: str, timeout: int) -> dict:
    last = {}
    for attempt in (1, 2):
        started = time.monotonic()
        result = {"url": job["url"], "path": job.get("path"), "kind": job["kind"],
                  "expected_status": job.get("expected_status", 200), "attempts": attempt, "issues": []}
        response = None
        data = b""
        try:
            request = Request(job["url"], headers={"User-Agent": "MINA-Launch-Audit/2.0",
                                                  "Accept-Encoding": "identity", "Cache-Control": "no-cache"})
            try:
                response = urlopen(request, timeout=timeout)
            except HTTPError as error:
                response = error
            with response:
                data = response.read()
                result["status"] = response.status
                result["final_url"] = response.geturl()
                result["content_type"] = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            result["bytes"] = len(data)
            result["sha256"] = digest(data)
            if result["status"] != result["expected_status"]:
                result["issues"].append({"code": "http_status", "message": f"HTTP {result['status']}（期待値 {result['expected_status']}）"})
            if urlsplit(result["final_url"]).scheme != "https":
                result["issues"].append({"code": "https_redirect", "message": "最終URLがHTTPSではありません。"})
            if not content_type_ok(job["kind"], result["content_type"], job.get("image")):
                result["issues"].append({"code": "mime_type", "message": "Content-Typeが対象ファイルの形式と一致しません。"})
            if job.get("sha256"):
                result["local_sha256"] = job["sha256"]
                result["byte_identical"] = result["sha256"] == job["sha256"]
                if not result["byte_identical"]:
                    result["issues"].append({"code": "published_content_mismatch", "message": "公開された実内容がローカルの監査対象と一致しません。"})
            if job.get("image"):
                try:
                    actual_image = image_info(data)
                    result["image"] = actual_image
                    if actual_image != job["image"]:
                        result["issues"].append({"code": "live_image_dimensions", "message": "公開画像の形式・寸法がローカルと一致しません。"})
                except (ValueError, ET.ParseError, UnicodeError, struct.error) as error:
                    result["issues"].append({"code": "live_image_decode", "message": str(error)})
            if job["kind"] in ("page", "missing_page") and data:
                try:
                    parsed = Page(data.decode("utf-8-sig"))
                    result["title"] = parsed.titles
                    result["canonical"] = parsed.canonicals
                    result["robots"] = parsed.meta.get("robots", [])
                    if job["kind"] == "page" and parsed.canonicals != [job["url"]]:
                        result["issues"].append({"code": "live_canonical", "message": "公開HTMLのcanonicalが要求した正規URLと一致しません。"})
                    if job["kind"] == "missing_page":
                        robots = ",".join(parsed.meta.get("robots", [])).lower()
                        links = {urljoin(job["url"], item["value"]) for item in parsed.references if item["tag"] == "a"}
                        result["noindex"] = "noindex" in re.split(r"[\s,;]+", robots)
                        result["return_links"] = {"home": base in links, "search": urljoin(base, "library.html") in links}
                        if not result["noindex"] or not all(result["return_links"].values()):
                            result["issues"].append({"code": "custom_404", "message": "404のnoindex・トップ・検索への復帰リンクが揃っていません。"})
                except (UnicodeError, ValueError) as error:
                    result["issues"].append({"code": "live_html_parse", "message": str(error)})
        except (URLError, TimeoutError, OSError, ValueError) as error:
            result["status"] = None
            result["issues"].append({"code": "fetch_failed", "message": str(error)})
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        result["ok"] = not result["issues"]
        if result["ok"]:
            return result
        last = result
        if attempt == 1:
            time.sleep(.5)
    return last


def run_live(audit: Audit, timeout: int, workers: int) -> dict:
    started = stamp()
    jobs = [{"url": p["url"], "path": p["path"], "kind": "page", "sha256": p["sha256"]}
            for p in audit.page_results]
    jobs.extend(audit.resources.values())
    missing = {"url": urljoin(audit.base, "__launch_missing_check__.html"), "path": "404.html",
               "kind": "missing_page", "expected_status": 404}
    if (audit.root / "404.html").is_file():
        missing["sha256"] = digest((audit.root / "404.html").read_bytes())
    jobs.append(missing)
    unique_jobs = {job["url"]: job for job in jobs}
    results = []
    with ThreadPoolExecutor(max_workers=min(12, workers)) as pool:
        futures = {pool.submit(live_request, job, audit.root, audit.base, timeout): job["url"] for job in unique_jobs.values()}
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as error:
                results.append({"url": futures[future], "ok": False, "issues": [{"code": "worker_error", "message": repr(error)}]})
            if len(results) % 25 == 0 or len(results) == len(unique_jobs):
                failures = sum(not row["ok"] for row in results)
                print(f"live {len(results)}/{len(unique_jobs)} checked; {failures} failed", flush=True)
    results.sort(key=lambda row: row["url"])
    issues = [{"severity": "error", "path": row.get("path") or row["url"], "url": row["url"], **item}
              for row in results for item in row.get("issues", [])]
    return {"schema_version": 1, "mode": "live", "started_at": started, "finished_at": stamp(),
            "base_url": audit.base, "source_commit": git_commit(audit.root),
            "request_settings": {"method": "GET", "parallel_requests": min(12, workers), "timeout_seconds": timeout,
                                 "maximum_attempts": 2, "cache_control": "no-cache"},
            "scope": {"urls": len(unique_jobs), "canonical_pages": len(audit.page_results),
                      "assets": len(audit.resources), "missing_page_checks": 1},
            "summary": {**summary(issues), "successful_urls": sum(row["ok"] for row in results),
                        "failed_urls": sum(not row["ok"] for row in results)},
            "issues": issues, "results": results, "limitations": LIMITATIONS}


def write_report(root: Path, report: dict) -> None:
    mode = report["mode"]
    base = root / "docs" / f"launch-{mode}-audit"
    base.parent.mkdir(parents=True, exist_ok=True)
    base.with_suffix(".json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    label = "静的" if mode == "static" else "公開URL"
    status = report["summary"]
    checked_jst = datetime.fromisoformat(report["finished_at"]).astimezone(timezone(timedelta(hours=9)))
    lines = [f"# ローンチ {label}監査", "", f"確認日時 JST　{checked_jst.isoformat(timespec='seconds')}", "",
             f"自動検査のエラー {status['errors']}件、注意 {status['warnings']}件。", "",
             "## 確認範囲", ""]
    for key, value in report["scope"].items():
        lines.append(f"- {key}　{value}")
    lines += ["", "## 検出事項", ""]
    if not report["issues"]:
        lines.append("今回の自動検査の範囲では、エラー・注意事項を検出しませんでした。")
    else:
        lines += ["| 種別 | 対象 | 内容 |", "|---|---|---|"]
        for item in report["issues"]:
            clean = lambda value: str(value).replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {clean(item['severity'])} | {clean(item.get('path', ''))} | {clean(item['code'])} — {clean(item['message'])} |")
        lines += ["", f"値・URL・個別の実測値は {base.name}.json に記録しています。"]
    lines += ["", "## この監査では確認していないこと", ""]
    lines.extend(f"- {value}" for value in report["limitations"])
    base.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository checkout to inspect")
    parser.add_argument("--live", action="store_true", help="GET every canonical URL and unique referenced asset")
    parser.add_argument("--workers", type=int, default=6, choices=range(1, 13), metavar="1..12")
    parser.add_argument("--timeout", type=int, default=20, choices=range(1, 21), metavar="1..20")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        inventory = json.loads((root / "docs/launch-url-inventory.json").read_text(encoding="utf-8"))
        if not isinstance(inventory.get("pages"), list) or not inventory["pages"]:
            raise ValueError("Inventory pages array is empty or invalid")
        audit = Audit(root, inventory)
        static = audit.run()
    except (OSError, ValueError, KeyError) as error:
        print(f"Cannot run launch audit: {error}", file=sys.stderr)
        return 2
    write_report(root, static)
    print(json.dumps({"mode": "static", **static["scope"], **static["summary"]}, ensure_ascii=False), flush=True)
    failed = static["summary"]["errors"] > 0
    if args.live:
        live = run_live(audit, args.timeout, args.workers)
        write_report(root, live)
        print(json.dumps({"mode": "live", **live["scope"], **live["summary"]}, ensure_ascii=False), flush=True)
        failed = failed or live["summary"]["errors"] > 0
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
