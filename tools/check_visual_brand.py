#!/usr/bin/env python3
"""Reject unreviewed artwork and changed visual bytes before publishing MINA."""
from __future__ import annotations
import argparse, hashlib, json, re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = "data/visual-brand-registry.json"
YAMATAI = {"features/yamatai.html", *(f"chapters/01-{i:02}.html" for i in range(2,21))}
TRANSITION = {"features/transition.html", *(f"chapters/02-{i:02}.html" for i in range(2,21))}
EDITORIAL_FEATURES = YAMATAI | TRANSITION
RETIRED_TRANSITION_PLATES = {
    "2b8e9ab82facab0b0760.webp", "48da678f39d63d1258b8.webp", "315ae1570c549e4b50ca.webp",
    "54b98cf4e56e30ce1c02.webp", "ee16b2d8f26407c07ce7.webp", "5b3fb91dcc0bb0b5db74.webp",
    "63efe0ba2c66f791aed9.webp",
}
# These specific compositions were retired after editorial review: they
# add generic shapes or repeat prose without helping the reader observe evidence.
RETIRED_LOW_VALUE_DIAGRAMS = {
    "unresolved-007-evidence-v1.svg",
    "unresolved-012-evidence-v1.svg",
}
RETIRED_INLINE_MARKERS = re.compile(
    r"\b(?:yme-hole-title|yme-plan-title|yme-cut-title|yme-earth-texture|yme-cut-earth)\b"
    r"|aria-label=[\"']架空の土地の断面"
    r"|class=[\"']remains[\"']"
    r"|class=[\"']ya-plan[\"']"
)
RETIRED_DRAFT_ARTWORK = {
    "1b9ebca7713bd816bfa4.webp",
    "1f654dc83aa902cca639.webp",
    "31bb4e4294d2c2f23aa9.webp",
    "31c4ab05c56b2877a641.webp",
    "392bb1e3fe2ba4a2f06b.webp",
    "39a1896d6adcb77194fc.webp",
    "3ba483b36fbcb93ccaf9.webp",
    "6d1fffca850883d30a1e.webp",
    "9b6f2eea410b1fb7217f.webp",
    "bc59a14506468f36045b.webp",
    "c191cb3752ce0b748800.webp",
    "c9a7325d6d873b87ef25.webp",
    "d08d458a8159f0f83f63.webp",
    "f350657ad165e07e1332.webp",
}
ACCEPTABLE_ROLES = {"mina-art", "evidence-diagram", "evidence-photo", "book-cover", "interface-mark"}
COLOR_ATTRIBUTES = re.compile(r"(?:\bfill|\bstroke|\bstop-color)\s*=\s*['\"](#(?:[0-9a-f]{6}|[0-9a-f]{3}))['\"]", re.I)
SVG = re.compile(r"<svg\b[^>]*>.*?</svg\s*>", re.S|re.I)
URLS = re.compile(r"""url\(\s*(?:"([^"]+)"|'([^']+)'|([^\s)]+))\s*\)""", re.I)
IMAGE = re.compile(r"\.(?:png|jpe?g|gif|svg|webp|avif|ico|bmp|tiff?)$",re.I)

def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()

def css_urls(text):
    return [next(i for i in m.groups() if i is not None) for m in URLS.finditer(text)]

class Images(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls = []
        self.errors = []
    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if tag in {"img","source","image","use","video","input"}:
            keys = {"img":("src","data-src","srcset","data-srcset"),
                    "source":("srcset","data-srcset"),
                    "image":("href","xlink:href"), "use":("href","xlink:href"),
                    "video":("poster",), "input":("src",)}[tag]
            for key in keys:
                value = attrs.get(key)
                if not value: continue
                if key.endswith("srcset"):
                    if "data:" in value.lower(): self.errors.append("data: srcset is not a reviewed asset")
                    self.urls.extend(item.strip().split()[0] for item in value.split(",") if item.strip())
                else: self.urls.append(value)
        if tag in {"object","canvas","embed"}:
            self.errors.append(f"unreviewed visual container <{tag}>")
        if attrs.get("style"): self.urls.extend(css_urls(attrs["style"]))

def rel_asset(root, page, value):
    if value.startswith("#"): return None
    u = urlsplit(value)
    if u.netloc or u.scheme:
        raise ValueError(f"unreviewed remote or embedded visual {value[:120]}")
    src = unquote(u.path)
    if not src: return None
    if src.startswith("/jomon-yayoi/"):
        target = root / src.removeprefix("/jomon-yayoi/")
    elif src.startswith("/"):
        raise ValueError(f"image outside the site: {src}")
    else:
        target = (root/page).parent / src
    return target.resolve().relative_to(root).as_posix()

def is_neutral(color):
    raw = color.lower().lstrip("#")
    if len(raw)==3: raw="".join(c+c for c in raw)
    return raw[:2]==raw[2:4]==raw[4:6]

def inventory(root):
    paths, vectors, issues = {}, {}, []
    pages = sorted(p for p in root.rglob("*.html") if ".git" not in p.relative_to(root).parts)
    for file in pages:
        page=file.relative_to(root).as_posix()
        s=file.read_text()
        if RETIRED_INLINE_MARKERS.search(s):
            issues.append((page,"retired low-value diagram: use reviewed artwork, factual text or a necessary measured diagram"))
        if re.search(r"図解試作|正式挿絵の考証は未完了|画風見本",s):
            issues.append((page,"public placeholder or draft visual caption"))
        h=Images();h.feed(s)
        for block in re.findall(r"<style\b[^>]*>(.*?)</style>",s,re.S|re.I):h.urls.extend(css_urls(block))
        issues.extend((page,error) for error in h.errors)
        if re.search(r"""class\s*=\s*['\"][^'\"]*\byt-object(?:\s|['\"])""",s):issues.append((page,"retired decorative pictogram (.yt-object)"))
        for i,m in enumerate(SVG.finditer(s),1):
            key=f"{page}#{i}"
            raw=m.group()
            vectors[key]=hash_bytes(raw.encode())
            if page in EDITORIAL_FEATURES:
                for color in COLOR_ATTRIBUTES.findall(raw):
                    if color.lower()!="#ff49c6" and not is_neutral(color):
                        issues.append((key,f"off-palette illustration colour {color}"))
        for url in h.urls:
            try:
                asset=rel_asset(root,page,url)
                if asset and page in TRANSITION and Path(asset).name in RETIRED_TRANSITION_PLATES:
                    issues.append((page, f"retired placeholder plate ({asset})"))
                if asset and Path(asset).name in RETIRED_DRAFT_ARTWORK | RETIRED_LOW_VALUE_DIAGRAMS:
                    issues.append((page,f"retired draft art ({asset})"))
                if asset:paths.setdefault(asset,set()).add(page)
            except ValueError as e: issues.append((page,str(e)))
    for file in sorted((root/"assets").rglob("*.css")):
        page=file.relative_to(root).as_posix()
        for value in css_urls(file.read_text()):
            if not value.startswith(("http:","https:","//","data:")) and not IMAGE.search(urlsplit(value).path):
                continue
            try:
                asset=rel_asset(root,page,value)
                if asset and Path(asset).name in RETIRED_DRAFT_ARTWORK | RETIRED_LOW_VALUE_DIAGRAMS:
                    issues.append((page,f"retired draft art ({asset})"))
                if asset:paths.setdefault(asset,set()).add(page)
            except ValueError as e: issues.append((page,str(e)))
    return paths,vectors,issues,len(pages)

def check(root):
    expected=json.loads((root / REGISTRY).read_text())
    if expected.get("version")!=1: raise ValueError("Unsupported visual registry version")
    contents,vectors,issues,n=inventory(root)
    for maps in (expected["assets"],expected["inline_svg"]):
        for key,value in maps.items():
            if value.get("role") not in ACCEPTABLE_ROLES or not value.get("review_basis"):
                issues.append((key,"visual role and review basis are required"))
    for src, pages in contents.items():
        path=root/src; label=", ".join(sorted(pages)[:3])
        known=expected["assets"].get(src)
        if not known:issues.append((label,f"unreviewed artwork: {src}"))
        elif not path.is_file() or hash_bytes(path.read_bytes())!=known.get("sha256"):
            issues.append((label,f"missing or changed reviewed artwork: {src}"))
        elif known.get("role") == "book-cover":
            if pages != {known.get("page")} or not known.get("source_url", "").startswith("https://"):
                issues.append((label, f"book cover is limited to its reviewed article and requires a source: {src}"))
    for key,digest in vectors.items():
        known=expected["inline_svg"].get(key)
        if not known or digest!=known.get("sha256"):
            issues.append((key,"new or changed inline SVG needs visual review"))
    return issues, n, len(contents), len(vectors)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--inventory",action="store_true",help="Print candidate assets for review without approving them")
    args=parser.parse_args()
    root=args.root.resolve()
    if args.inventory:
        a,b,issues,n=inventory(root)
        for k,v in a.items():print(k,sorted(v))
        for k,v in b.items():print(k,v)
    else:
        from check_image_seo import check as check_image_seo
        issues,n,assets,svgs=check(root)
        print(f"MINA visual review gate: {n} HTML pages, {assets} image assets, {svgs} inline SVG; {len(issues)} error(s).")
        seo_issues, seo_stats = check_image_seo(root)
        print("MINA image SEO gate:", json.dumps({**seo_stats, "errors": len(seo_issues)}, ensure_ascii=False))
        issues.extend(seo_issues)
    for where,error in issues:print(f"{where}: {error}")
    return int(bool(issues))
if __name__=="__main__":raise SystemExit(main())
