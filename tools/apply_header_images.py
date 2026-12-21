#!/usr/bin/env python3
"""Apply approved header illustrations without reserializing article text.

Only manifest entries whose status is "ready" are considered. Image paths are
relative to the repository (assets/...) or start with /jomon-yayoi/assets/.
--dry-run validates and reports proposed changes; --check also requires that
those changes are already applied. Neither option writes files.
Existing, unowned hero images are preserved. The contents of the separate
data-header-image-signature element are retained on subsequent applications.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.parse import unquote, urlsplit

from check_launch import image_info
from prepare_brand_links import HEADER


ROOT = Path(__file__).resolve().parents[1]
PREFIX = "/jomon-yayoi/"
STYLESHEET = PREFIX + "assets/header-images.css"
DEFAULT_SIGNATURE = (
    '<span class="header-image-signature" data-header-image-signature>'
    '<a href="https://djnaoyaman.github.io/" rel="author" aria-label="編集 MINAのサイトへ">'
    '<img src="/jomon-yayoi/assets/headers/mina-logo.svg" alt="" width="24" height="24">'
    '<span>MINA</span></a></span>'
)
SIZES = ("(max-width: 363px) calc(100vw - 34px), "
         "(max-width: 650px) 330px, "
         "(max-width: 1040px) calc(40vw - 33.6px), 383px")
COLLECTIONS = {
    "history": "HISTORY", "news": "NEWS", "sites": "ATLAS",
    "objects": "OBJECTS", "themes": "THEMES", "researchers": "RESEARCHERS",
    "museums": "MUSEUMS", "terms": "TERMS", "unresolved": "OPEN QUESTIONS",
    "world": "WORLD COMPARISON",
}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}


@dataclass
class Node:
    tag: str
    attrs: dict[str, str]
    start: int
    opening_end: int
    closing_start: int
    end: int
    parent: Node | None = field(default=None, repr=False)

    def has_class(self, name: str) -> bool:
        return name in self.attrs.get("class", "").split()

    def inside(self, ancestor: Node) -> bool:
        return ancestor.opening_end <= self.start < ancestor.closing_start


class Document(HTMLParser):
    """Record source spans; leave all untouched HTML and ruby byte-for-byte."""

    def __init__(self, source: str):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.offsets = [0]
        self.offsets.extend(match.end() for match in re.finditer("\n", source))
        self.nodes: list[Node] = []
        self.stack: list[Node] = []
        self.feed(source)
        self.close()

    def source_offset(self) -> int:
        line, column = self.getpos()
        return self.offsets[line - 1] + column

    def start(self, tag: str, attrs, self_closing=False) -> None:
        start = self.source_offset()
        end = start + len(self.get_starttag_text())
        node = Node(tag, {key: value or "" for key, value in attrs}, start,
                    end, end, end, self.stack[-1] if self.stack else None)
        self.nodes.append(node)
        if tag not in VOID and not self_closing:
            self.stack.append(node)

    def handle_starttag(self, tag, attrs):
        self.start(tag, attrs)

    def handle_startendtag(self, tag, attrs):
        self.start(tag, attrs, True)

    def handle_endtag(self, tag):
        for position in range(len(self.stack) - 1, -1, -1):
            if self.stack[position].tag == tag:
                node = self.stack[position]
                node.closing_start = self.source_offset()
                node.end = self.source.find(">", node.closing_start) + 1
                del self.stack[position:]
                break

    def single(self, predicate, description: str) -> Node:
        found = [node for node in self.nodes if predicate(node)]
        if len(found) != 1:
            raise ValueError(f"Expected one {description}; found {len(found)}")
        return found[0]


def attribute(opening: str, name: str, value: str) -> str:
    pattern = re.compile(r"(?<![\w:-])" + re.escape(name)
                         + r"\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", re.I)
    encoded = name + '="' + escape(value, quote=True) + '"'
    if pattern.search(opening):
        return pattern.sub(lambda _: encoded, opening, count=1)
    return re.sub(r"\s*/?>$", lambda match: " " + encoded + match[0], opening)


def classes(source: str, node: Node, *names: str) -> str:
    values = node.attrs.get("class", "").split()
    values.extend(name for name in names if name not in values)
    return attribute(source[node.start:node.opening_end], "class", " ".join(values))


def replace_spans(source: str, edits: list[tuple[int, int, str]]) -> str:
    previous_end = -1
    for start, end, _ in sorted(edits):
        if start < previous_end:
            raise ValueError("Overlapping HTML edits")
        previous_end = end
    for start, end, value in sorted(edits, reverse=True):
        source = source[:start] + value + source[end:]
    return source


def local_path(root: Path, value: str, *, image=False) -> tuple[Path, str]:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("A nonempty repository path is required")
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment:
        raise ValueError(f"Expected a local path without query/fragment: {value}")
    path = unquote(parsed.path)
    if path.startswith(PREFIX):
        path = path[len(PREFIX):]
    relative = PurePosixPath(path)
    if relative.is_absolute() or ".." in relative.parts or "\\" in path:
        raise ValueError(f"Unsafe repository path: {value}")
    if image and (not relative.parts or relative.parts[0] != "assets"):
        raise ValueError(f"Header images must be in assets/: {value}")
    target = (root / relative).resolve()
    if not target.is_relative_to(root.resolve()) or not target.is_file():
        raise ValueError(f"Missing local file: {value}")
    return target, relative.as_posix()


def positive_integer(value, name: str) -> int:
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def validate_entry(entry: dict, root: Path, cache: dict) -> dict:
    result = dict(entry)
    page, result["page"] = local_path(root, entry.get("page", ""))
    if page.suffix != ".html" or PurePosixPath(result["page"]).parts[0] not in COLLECTIONS:
        raise ValueError("Only the ten chapter collections and their articles are supported")
    for name in ("alt", "caption", "kind"):
        if not isinstance(entry.get(name), str) or not entry[name].strip():
            raise ValueError(f"{name} must be nonempty plain text")
        result[name] = entry[name].strip()
    if "intro" in entry:
        if not isinstance(entry["intro"], str) or not entry["intro"].strip():
            raise ValueError("intro must be nonempty plain text when provided")
        if PurePosixPath(result["page"]).name != "index.html":
            raise ValueError("intro is only supported for chapter collection pages")
        result["intro"] = entry["intro"].strip()
    width = positive_integer(entry.get("width"), "width")
    height = positive_integer(entry.get("height"), "height")

    def inspect(value):
        path, relative = local_path(root, value, image=True)
        if relative not in cache:
            cache[relative] = image_info(path.read_bytes())
        return PREFIX + relative, cache[relative]

    result["src"], info = inspect(entry.get("src", ""))
    if (info.get("width"), info.get("height")) != (width, height):
        raise ValueError(f"Image dimensions differ from manifest: {entry['src']}")
    variants = entry.get("variants", [])
    if not isinstance(variants, list):
        raise ValueError("variants must be a list")
    candidates = {width: result["src"]}
    for variant in variants:
        variant_width = positive_integer(variant.get("width"), "variant width")
        url, detail = inspect(variant.get("src", ""))
        if detail.get("width") != variant_width:
            raise ValueError(f"Variant width differs from image: {url}")
        if abs(detail.get("height", 0) - height * variant_width / width) > 1:
            raise ValueError(f"Variant changes the illustration aspect ratio: {url}")
        if variant_width in candidates and candidates[variant_width] != url:
            raise ValueError(f"Duplicate srcset width: {variant_width}")
        candidates[variant_width] = url
    result["candidates"] = sorted(candidates.items())
    sources = entry.get("sources", [])
    if not isinstance(sources, list):
        raise ValueError("sources must be a list")
    for reference in sources:
        if not isinstance(reference, dict) or not isinstance(reference.get("label"), str) or not reference["label"].strip():
            raise ValueError("Every source needs a nonempty label")
        url = reference.get("url", "")
        if not isinstance(url, str) or urlsplit(url).scheme not in {"https", "http"} or not urlsplit(url).netloc:
            raise ValueError("Source URLs must use http or https")
    result["sources"] = sources
    related = entry.get("related_article")
    if related is not None:
        if not isinstance(related, dict) or not isinstance(related.get("label"), str) or not related["label"].strip():
            raise ValueError("Related article needs a plain-text label")
        _, target = local_path(root, related.get("page", ""))
        if not re.fullmatch(r"objects/object-\d{3}\.html", target) or target == result["page"]:
            raise ValueError(f"Invalid related catalogue article: {target}")
        result["related_article"] = {"page": PREFIX + target, "label": related["label"].strip()}
    return result


def illustration(entry: dict, signature: str) -> str:
    srcset = ""
    if len(entry["candidates"]) > 1:
        choices = ", ".join(f"{src} {width}w" for width, src in entry["candidates"])
        srcset = f' srcset="{escape(choices, quote=True)}" sizes="{SIZES}"'
    references = ""
    if entry["sources"]:
        links = "".join('<li><a href="' + escape(ref["url"], quote=True) + '">'
                        + escape(ref["label"]) + '</a></li>' for ref in entry["sources"])
        references = ('<details class="header-image-sources"><summary>図の参照資料</summary>'
                      '<ul>' + links + '</ul></details>')
    related_link = ""
    if entry.get("related_article"):
        related = entry["related_article"]
        related_link = ('<a class="header-image-related" href="' + escape(related["page"], quote=True)
                        + '">' + escape(related["label"]) + '</a>')
    return (
        '<figure class="header-illustration" data-header-image="1" data-kind="'
        + escape(entry["kind"], quote=True) + '">'
        '<div class="header-image-media"><img class="header-image-main" src="'
        + escape(entry["src"], quote=True) + '" alt="' + escape(entry["alt"], quote=True)
        + f'" width="{entry["width"]}" height="{entry["height"]}"'
        + srcset + ' loading="eager" fetchpriority="high" decoding="async"></div>'
        + signature + '<figcaption><p class="header-image-caption">'
        + escape(entry["caption"]) + '</p>' + related_link + references + '</figcaption></figure>'
    )


def transform(source: str, entry: dict) -> tuple[str, str]:
    """Return updated HTML and applied/preserved_existing status; do not write."""
    section, filename = entry["page"].split("/", 1)
    collection = filename == "index.html"
    document = Document(source)
    heroes = [node for node in document.nodes if node.tag == "section" and node.has_class("hero")]
    if not heroes:
        if not collection:
            raise ValueError("An article must already have one hero section")
        main = document.single(lambda n: n.tag == "main", "main element")
        heading = document.single(lambda n: n.tag == "h1" and n.inside(main), "chapter h1")
        navs = [node for node in document.nodes if node.tag == "nav" and node.parent is main and node.start > heading.end]
        if not navs:
            raise ValueError("Could not find the chapter article list")
        intro = source[heading.start:navs[0].start]
        hero = ('<section class="hero"><div><div class="eyebrow">MINA / '
                + COLLECTIONS[section] + '</div>' + intro + '</div></section>')
        source = source[:heading.start] + hero + source[navs[0].start:]
        document = Document(source)
    hero = document.single(lambda n: n.tag == "section" and n.has_class("hero"), "hero section")
    owned = [node for node in document.nodes if node.tag == "figure" and "data-header-image" in node.attrs and node.inside(hero)]
    if len(owned) > 1:
        raise ValueError("Multiple managed header illustrations")
    # Editorially enhanced headers may contain a carousel, additional views or hand-edited
    # navigation. Validate the primary artwork and keep the complete layout intact.
    if entry.get("preserve_editorial_layout"):
        if len(owned) != 1:
            raise ValueError("Protected editorial header is missing its managed figure")
        expected = entry["src"]
        def same_image(node):
            if node.tag != "img" or not node.inside(owned[0]):
                return False
            url = node.attrs.get("src", "")
            if url == expected:
                return True
            relative = PurePosixPath(entry["page"]).parent
            import posixpath
            return PREFIX + posixpath.normpath(str(relative / url)) == expected
        if not any(same_image(node) for node in document.nodes):
            raise ValueError("Protected editorial header is missing its registered image")
        return source, "preserved_existing"

    media = [node for node in document.nodes if node.tag in {"img", "picture", "svg", "figure"} and node.inside(hero)]
    if any(not any(node is figure or node.inside(figure) for figure in owned) for node in media):
        return source, "preserved_existing"
    signature = DEFAULT_SIGNATURE
    if owned:
        signatures = [node for node in document.nodes if "data-header-image-signature" in node.attrs and node.inside(owned[0])]
        if len(signatures) > 1:
            raise ValueError("Multiple signature elements in one header")
        if signatures and source[signatures[0].opening_end:signatures[0].closing_start].strip():
            signature = source[signatures[0].start:signatures[0].end]
    jumps = [node for node in document.nodes if "data-header-image-jump" in node.attrs and node.inside(hero)]
    intros = [node for node in document.nodes if "data-header-image-intro" in node.attrs and node.inside(hero)]
    source = replace_spans(source, [(node.start, node.end, "") for node in owned + jumps + intros])
    document = Document(source)
    hero = document.single(lambda n: n.tag == "section" and n.has_class("hero"), "hero section")
    copy = document.single(lambda n: n.tag == "div" and n.parent is hero, "hero text column")
    edits = [(hero.start, hero.opening_end, classes(source, hero, "header-image-hero", *(["header-image-collection"] if collection else []))),
             (copy.start, copy.opening_end, classes(source, copy, "header-image-copy"))]
    if collection:
        if entry.get("intro"):
            heading = document.single(lambda n: n.tag == "h1" and n.inside(copy), "chapter h1")
            intro = ('<p class="header-image-intro" data-header-image-intro>'
                     + escape(entry["intro"]) + '</p>')
            edits.append((heading.end, heading.end, intro))
        navs = [node for node in document.nodes if node.tag == "nav" and node.start >= hero.end]
        if not navs:
            raise ValueError("Could not find the chapter article list")
        # Prefer the existing article-list anchor; editorial guide navigation can precede it.
        nav = next((node for node in navs if node.attrs.get("id") == "chapter-articles"),
                   next((node for node in navs if node.has_class("toc")), navs[0]))
        target = nav.attrs.get("id", "chapter-articles")
        if not nav.attrs.get("id") and any(node.attrs.get("id") == target for node in document.nodes):
            raise ValueError("The chapter article-list id is already used")
        opening = attribute(source[nav.start:nav.opening_end], "id", target)
        opening = attribute(opening, "tabindex", "-1")
        edits.append((nav.start, nav.opening_end, opening))
        href, label = "#" + target, "記事一覧へ"
        if not any(node.has_class("sitebar") for node in document.nodes):
            body = document.single(lambda n: n.tag == "body", "body element")
            edits.append((body.opening_end, body.opening_end, HEADER))
    else:
        href, label = "index.html", "この章の記事一覧へ"
    jump = ('<p class="header-image-jump" data-header-image-jump><a href="'
            + escape(href, quote=True) + '">' + label + '</a></p>')
    edits.extend([(copy.closing_start, copy.closing_start, jump),
                  (hero.closing_start, hero.closing_start, illustration(entry, signature))])
    css = [node for node in document.nodes if node.tag == "link"
           and node.attrs.get("href", "").split("?")[0].endswith("assets/header-images.css")]
    if len(css) > 1:
        raise ValueError("The header stylesheet is included more than once")
    if not css:
        head = document.single(lambda n: n.tag == "head", "head element")
        edits.append((head.closing_start, head.closing_start,
                      f'<link rel="stylesheet" href="{STYLESHEET}">\n'))
    return replace_spans(source, edits), "applied"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--manifest", type=Path, default=Path("data/header-images.json"))
    parser.add_argument("--only", nargs="+", metavar="PAGE", help="Apply/check only these ready page paths")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    manifest = args.manifest if args.manifest.is_absolute() else root / args.manifest
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if data.get("version") != 1 or not isinstance(data.get("entries"), list):
            raise ValueError("Expected manifest version 1 and an entries list")
        entries = data["entries"]
        if any(not isinstance(entry, dict) for entry in entries):
            raise ValueError("Every manifest entry must be an object")
        ready = [entry for entry in entries if entry.get("status") == "ready"]
        paths = [entry.get("page") for entry in ready]
        if len(set(paths)) != len(paths):
            raise ValueError("Duplicate ready page entries")
        if args.only:
            missing = set(args.only) - set(paths)
            if missing:
                raise ValueError("Requested pages are not ready: " + ", ".join(sorted(missing)))
            ready = [entry for entry in ready if entry["page"] in args.only]
        if not (root / "assets/header-images.css").is_file():
            raise ValueError("Missing assets/header-images.css")
        if ready and not (root / "assets/headers/mina-logo.svg").is_file():
            raise ValueError("Missing the original MINA signature assets/headers/mina-logo.svg")
        cache, plans, preserved = {}, [], []
        # Validate and transform the complete batch before writing any page.
        for raw_entry in ready:
            try:
                entry = validate_entry(raw_entry, root, cache)
                path = root / entry["page"]
                source = path.read_text(encoding="utf-8")
                updated, status = transform(source, entry)
                if status == "preserved_existing":
                    preserved.append(entry["page"])
                elif updated != source:
                    plans.append((path, updated))
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                raise ValueError(f"{raw_entry.get('page', '?')}: {error}") from error
        changed = [str(path.relative_to(root)) for path, _ in plans]
        if not args.check and not args.dry_run:
            for path, updated in plans:
                path.write_text(updated, encoding="utf-8")
        print(json.dumps({"mode": "check" if args.check else "dry-run" if args.dry_run else "apply",
                          "ready_pages": len(ready), "images_checked": len(cache),
                          "changed_pages": changed, "preserved_existing": preserved,
                          "up_to_date": not changed}, ensure_ascii=False))
        return 1 if args.check and changed else 0
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"Header images: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
