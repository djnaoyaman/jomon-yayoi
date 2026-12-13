#!/usr/bin/env python3
"""Validate MINA's accessible body images and keep the existing sitemap image-aware."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urljoin, urlsplit
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET

from check_launch import image_info

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://djnaoyaman.github.io/jomon-yayoi/"
HOST = urlsplit(BASE).netloc
PREFIX = urlsplit(BASE).path
XML = "http://www.sitemaps.org/schemas/sitemap/0.9"
IMAGE = "http://www.google.com/schemas/sitemap-image/1.1"
DECORATIVE = {"assets/icons/mina-dogu.svg", "assets/headers/mina-logo.svg"}


class ImagePage(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.images = []
        self.inline = []
        self.canonical = ""
        self.noindex = False
        self.picture = None
        self.ids = set()
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if d.get("id"):
            self.ids.add(d["id"])
        if tag == "link" and (d.get("rel") or "").lower() == "canonical":
            self.canonical = d.get("href") or ""
        if tag == "meta" and (d.get("name") or "").lower() in ("robots","googlebot") and re.search(r"\bnoindex\b",d.get("content") or "",re.I):
            self.noindex = True
        if tag == "picture":
            self.picture = []
        elif tag == "source" and self.picture is not None:
            self.picture.append(d)
        elif tag == "img":
            self.images.append((d, list(self.picture or [])))
        elif tag == "svg":
            self.inline.append(d)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == "picture":
            self.picture = None


def resolve(page, value):
    u = urlsplit(urljoin(BASE + page, value))
    if u.scheme != "https" or u.netloc != HOST or not u.path.startswith(PREFIX) or u.query or u.fragment:
        raise ValueError(f"image is not a stable local URL: {value}")
    asset = unquote(u.path.removeprefix(PREFIX))
    if not asset.startswith("assets/") or ".." in Path(asset).parts:
        raise ValueError(f"image is not a local asset: {value}")
    return asset, u.geturl()


def candidates(value):
    for part in value.split(","):
        p = part.strip().split()
        if not p:
            continue
        if len(p) == 1:
            yield p[0], None
        elif len(p) == 2 and re.fullmatch(r"[1-9]\d*w", p[1]):
            yield p[0], int(p[1][:-1])
        elif len(p) == 2 and re.fullmatch(r"(?:\d+(?:\.\d+)?)x",p[1]) and float(p[1][:-1])>0:
            yield p[0], None
        else:
            raise ValueError(f"invalid srcset candidate {part}")


def inspect(root):
    stats = Counter()
    pages = {}
    issues = []
    unique = set()
    @lru_cache(maxsize=None)
    def size(asset):
        r = image_info((root/asset).read_bytes())
        return r["width"],r["height"],r["format"]

    def ratio_close(w,h,rw,rh):
        return min(w,h,rw,rh)>0 and abs(w/h-rw/rh) < .015*(rw/rh)

    def attributes(d):
        w,h = int(d.get("width") or "0"),int(d.get("height") or "0")
        if min(w,h)<=0:
            raise ValueError("width and height are required")
        return w,h

    def variants(page,d,w,h):
        chosen = []
        widths = []
        for src,choice_w in candidates(d.get("srcset") or ""):
            asset,url=resolve(page,src)
            aw,ah,_=size(asset)
            if choice_w and choice_w!=aw:
                raise ValueError(f"srcset width does not match {asset}")
            if not ratio_close(aw,ah,w,h):
                raise ValueError(f"srcset changes intended proportions: {asset}")
            if choice_w:
                widths.append(choice_w)
            chosen.append((aw,url))
        if widths and (len(set(widths))!=len(widths) or not (d.get("sizes") or "").strip()):
            raise ValueError("width-based srcset needs unique widths and sizes")
        return chosen

    for file in sorted(root.rglob("*.html")):
        page=file.relative_to(root).as_posix()
        if ".git" in file.relative_to(root).parts:
            continue
        p=ImagePage(file.read_text())
        stats["html_pages"]+=1
        discovered=[]
        if sum(1 for x,_ in p.images if x.get("fetchpriority")=="high")>1:
            issues.append((page,"only one primary image can have high priority"))
        for img,sources in p.images:
            stats["img_tags"]+=1
            try:
                if not img.get("src"):
                    raise ValueError("plain src fallback is required")
                asset,url=resolve(page,img["src"])
                aw,ah,fmt=size(asset)
                w,h=attributes(img)
                if (fmt=="svg" and not ratio_close(w,h,aw,ah)) or (fmt!="svg" and (w,h)!=(aw,ah)):
                    raise ValueError(f"attributes do not match intrinsic size ({aw}×{ah})")
                if "alt" not in img:
                    raise ValueError("missing alt (use alt=\"\" only for decoration)")
                alt=(img["alt"] or "").strip()
                decorative=(asset in DECORATIVE or img.get("aria-hidden")=="true" or img.get("role") in ("presentation","none"))
                if decorative:
                    if alt:
                        raise ValueError("decorative images must use empty alt")
                    stats["decorative_img_tags"]+=1
                else:
                    if not alt:
                        raise ValueError("a meaningful image requires descriptive alt")
                    if img.get("loading") not in ("lazy","eager"):
                        raise ValueError("set eager for the initial main image or lazy for later ones")
                    if img.get("decoding")!="async":
                        raise ValueError("set decoding=async on editorial HTML images")
                    if img.get("fetchpriority")=="high" and img.get("loading")!="eager":
                        raise ValueError("do not lazy-load the high priority image")
                    stats["editorial_img_tags"]+=1
                    discovered.append(url)
                v=variants(page,img,w,h)
                stats["srcset_candidates"]+=len(v)
                for source in sources:
                    sw,sh=attributes(source)
                    sv=variants(page,source,sw,sh)
                    if not sv:
                        raise ValueError("picture source needs at least one URL")
                    stats["srcset_candidates"]+=len(sv)
                    if not decorative:
                        # An art-directed alternative is a distinct image; density variants aren't.
                        discovered.append(max(sv)[1])
            except (KeyError,ValueError,OSError,TypeError) as ex:
                issues.append((page, f"{img.get('src')}: {ex}"))
        for svg in p.inline:
            stats["inline_svg"]+=1
            if svg.get("aria-hidden") == "true" or svg.get("role") in ("presentation","none"):
                continue
            labels=(svg.get("aria-labelledby") or "").split()
            if svg.get("role")!="img" or not ((svg.get("aria-label") or "").strip() or (labels and all(x in p.ids for x in labels))):
                issues.append((page,"meaningful inline SVG needs role=img and an accessible name"))
        if discovered and not p.noindex:
            if not p.canonical.startswith(BASE):
                issues.append((page,"image-bearing page needs a canonical URL"))
            else:
                pages[p.canonical]=list(dict.fromkeys(discovered))
                unique.update(pages[p.canonical])
    stats["image_sitemap_pages"]=len(pages)
    stats["image_sitemap_unique_images"]=len(unique)
    stats["image_sitemap_entries"]=sum(map(len,pages.values()))
    return pages,issues,dict(stats)


def sync_sitemap(root):
    pages,issues,_=inspect(root)
    if issues:
        raise ValueError(issues[:10])
    path=root/"sitemap.xml"
    s=path.read_text()
    s=re.sub(r'<image:image>.*?</image:image>','',s,flags=re.S)
    if 'xmlns:image=' not in s:
        s=s.replace(f'<urlset xmlns="{XML}">',f'<urlset xmlns="{XML}" xmlns:image="{IMAGE}">',1)
    seen=set()
    def add(m):
        url=unescape(m[1])
        seen.add(url)
        tags="".join(f'<image:image><image:loc>{escape(x)}</image:loc></image:image>' for x in pages.get(url,[]))
        return m[0]+tags
    new=re.sub(r'<url><loc>([^<]+)</loc>(?:<lastmod>[^<]+</lastmod>)?',add,s)
    if set(pages)-seen:
        raise ValueError("Add image-bearing canonical pages to existing site sitemap first.")
    if new != path.read_text():
        path.write_text(new)
    return check(root)


def check(root):
    pages,issues,stats=inspect(root)
    try:
        t=ET.parse(root/"sitemap.xml").getroot()
        actual={}
        for u in t.findall(f"{{{XML}}}url"):
            v=[f.findtext(f"{{{IMAGE}}}loc") for f in u.findall(f"{{{IMAGE}}}image")]
            if v:
                actual[u.findtext(f"{{{XML}}}loc")]=v
        if actual!=pages:
            issues.append(("sitemap.xml","image entries are out of date; run tools/check_image_seo.py --sync-sitemap"))
    except (OSError,ET.ParseError) as ex:
        issues.append(("sitemap.xml",str(ex)))
    return issues,stats


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--sync-sitemap",action="store_true")
    a=p.parse_args()
    issues,stats=(sync_sitemap if a.sync_sitemap else check)(a.root.resolve())
    print(json.dumps({**stats,"errors":len(issues)},ensure_ascii=False))
    for page,error in issues:
        print(f"{page}: {error}")
    return int(bool(issues))

if __name__=="__main__":
    raise SystemExit(main())
