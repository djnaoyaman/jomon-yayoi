#!/usr/bin/env python3
"""Render page-specific 1200×630 cards, preserving the selected homepage cover.

Requires Pillow and Noto CJK fonts. Does not alter or generate article artwork.
Run prepare_launch.py first; metadata and cards use the same URL inventory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageDraw, ImageFont
from prepare_launch import HOME_SOCIAL_IMAGE

ROOT = Path(__file__).resolve().parents[1]
PINK = "#e9008e"
INK = "#111111"
SANS = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
BOLD = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
SERIF = Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc")
NO_START = set("、。，．？！：；）］｝〉》」』】〕…ーぁぃぅぇぉっゃゅょァィゥェォッャュョ")
NO_END = set("（［｛〈《「『【〔")
MANIFEST_KIND = "Page-specific sharing cards; homepage preserves selected cover 02"


@lru_cache(maxsize=64)
def font(size: int, kind: str = "sans") -> ImageFont.FreeTypeFont:
    path = {"sans": SANS, "bold": BOLD, "serif": SERIF}[kind]
    if not path.exists():
        raise SystemExit(f"Required font missing: {path}")
    return ImageFont.truetype(str(path), size, index=0)


def wrap(text: str, face: ImageFont.FreeTypeFont, width: int) -> list[str]:
    lines, current = [], ""
    for ch in text:
        if current and face.getlength(current + ch) > width:
            if ch in NO_START:
                # Keep punctuation with the previous character, without overflow.
                if len(current) > 1:
                    lines.append(current[:-1])
                    current = current[-1] + ch
                else:
                    lines.append(current)
                    current = ch
            elif current[-1] in NO_END:
                lines.append(current[:-1])
                current = current[-1] + ch
            else:
                lines.append(current)
                current = ch
        else:
            current += ch
    if current:
        lines.append(current)
    return lines


def balanced_wrap(text: str, face: ImageFont.FreeTypeFont, width: int) -> list[str]:
    greedy = wrap(text, face, width)
    count = len(greedy)
    if count <= 1 or count > 3:
        return greedy
    lengths = [0.0]
    for ch in text:
        lengths.append(lengths[-1] + face.getlength(ch))
    target = lengths[-1] / count
    best: tuple[float, list[str]] | None = None

    def choose(start: int, left: int, parts: list[str], penalty: float) -> None:
        nonlocal best
        if left == 1:
            line = text[start:]
            if not line or face.getlength(line) > width:
                return
            score = penalty + (face.getlength(line) - target) ** 2
            if best is None or score < best[0]:
                best = (score, parts + [line])
            return
        for end in range(start + 1, len(text) - left + 2):
            length = lengths[end] - lengths[start]
            if length > width + face.size:
                break
            if text[end] in NO_START or text[end - 1] in NO_END:
                continue
            line = text[start:end]
            exact_length = face.getlength(line)
            if exact_length > width:
                continue
            score = penalty + (exact_length - target) ** 2
            if text[end - 1] in "、。？！ /":
                score -= face.size ** 2 / 3
            if best is not None and score > best[0]:
                continue
            choose(end, left - 1, parts + [line], score)
    choose(0, count, [], 0)
    return best[1] if best else greedy


def category_label(page: dict) -> str:
    category = page.get("category") or "MINA EDITORIAL PROJECT"
    if page["kind"] == "home":
        return "日本の先史時代"
    if category.startswith("邪馬台国"):
        return "特集 01　邪馬台国"
    if category.startswith("縄文時代と弥生時代"):
        return "特集 02　縄文と弥生"
    if category.startswith(("現代にも", "私たちは、縄文")):
        return "特集 03　縄文思想"
    if page["kind"] == "collection" and category == page["heading"]:
        return "図鑑・通史の索引"
    return category


def render(page: dict) -> tuple[Image.Image, dict]:
    canvas = Image.new("RGB", (1200, 630), "white")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 1200, 14), fill=PINK)
    draw.text((78, 63), "縄文・弥生の教科書", font=font(40, "serif"), fill=INK)
    draw.line((78, 140, 1122, 140), fill=INK, width=2)
    category = category_label(page)
    category_face = font(27, "bold")
    if category_face.getlength(category) > 1010:
        category_face = font(22, "bold")
    draw.text((80, 173), category, font=category_face, fill=PINK)

    heading = page["heading"]
    for size in range(78, 45, -2):
        face = font(size, "serif")
        lines = balanced_wrap(heading, face, 1040)
        line_height = round(size * 1.43)
        if len(lines) <= 3 and line_height * len(lines) <= 286:
            break
    else:
        raise ValueError(f"Card title does not fit: {page['path']}: {heading}")
    y = 236 + (275 - line_height * len(lines)) // 2
    bounds = []
    for line in lines:
        box = draw.textbbox((78, y), line, font=face)
        if box[2] > 1128 or box[3] > 518:
            raise ValueError(f"Text exceeds card safe area: {page['path']}: {box}")
        bounds.append(list(box))
        draw.text((78, y), line, font=face, fill=INK)
        y += line_height

    draw.line((78, 543, 1122, 543), fill=INK, width=2)
    draw.text((80, 567), "JŌMON / YAYOI", font=font(24, "bold"), fill=PINK)
    credit = "MINA EDITORIAL PROJECT"
    draw.text((1122 - font(21, "bold").getlength(credit), 570), credit,
              font=font(21, "bold"), fill=INK)
    return canvas, {"font_size": size, "lines": lines, "title_bounds": bounds}


def preserved_home(page: dict, root: Path) -> dict:
    """Validate the completed cover without decoding/re-saving its pixel data."""
    local_path = urlsplit(page["image"]).path.removeprefix("/jomon-yayoi/")
    if local_path != HOME_SOCIAL_IMAGE:
        raise ValueError("Homepage card URL is stale; run prepare_launch.py first")
    source = root / local_path
    if not source.is_file():
        raise ValueError(f"Completed homepage cover is required: {source}")
    with Image.open(source) as image:
        if image.format != "PNG" or image.size != (1200, 630):
            raise ValueError("Completed homepage cover must be a 1200×630 PNG")
        image.verify()
    data = source.read_bytes()
    return {"page": "index.html", "path": local_path, "width": 1200, "height": 630,
            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "kind": "preserved-cover", "cover": "02", "subject": "遮光器土偶"}


def update_home_manifest(root: Path, pages: list[dict], home: dict) -> None:
    """Replace only the home entry, retaining all other existing card records."""
    path = root / "docs/launch-card-manifest.json"
    manifest = json.loads(path.read_text())
    cards = manifest["cards"]
    by_page = {card["page"]: card for card in cards}
    expected = {page["path"] for page in pages}
    if len(by_page) != len(cards) or set(by_page) != expected:
        raise ValueError("Existing card manifest must match the inventory before --home-only")
    manifest["kind"] = MANIFEST_KIND
    manifest["cards"] = [home if card["page"] == "index.html" else card for card in cards]
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository checkout to build")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sample", action="store_true", help="Render five representative cards only")
    mode.add_argument("--home-only", action="store_true", help="Validate the homepage cover and update only its manifest entry")
    args = parser.parse_args()
    root = args.root.resolve()
    inventory = json.loads((root / "docs/launch-url-inventory.json").read_text())
    all_pages = inventory["pages"]
    home_pages = [page for page in all_pages if page["path"] == "index.html"]
    if len(home_pages) != 1:
        raise ValueError("Expected one homepage in the inventory")
    # Preflight before rendering anything, so a missing cover cannot cause a
    # partial rebuild or silently replace the selected cover with typography.
    home = preserved_home(home_pages[0], root)
    pages = all_pages
    if args.home_only:
        pages = home_pages
    if args.sample:
        chosen = {"index.html", "features/yamatai.html", "sites/1632-007.html", "terms/term-100.html"}
        longest = max(pages, key=lambda p: len(p["heading"]))["path"]
        pages = [p for p in pages if p["path"] in chosen | {longest}]
    manifest = []
    for i, page in enumerate(pages, 1):
        if page["path"] == "index.html":
            manifest.append(home)
            continue
        local_path = urlsplit(page["image"]).path.removeprefix("/jomon-yayoi/")
        if not local_path.startswith("assets/social/") or ".." in local_path:
            raise ValueError("Unexpected card path")
        dest = root / local_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        if local_path in {"assets/social/unresolved-026-evidence-v1.png", "assets/social/about--editor.png"}:
            with Image.open(dest) as card:
                if card.size != (1200, 630) or card.format != "PNG":
                    raise ValueError(f"Invalid illustrated card: {dest}")
                card.verify()
            manifest.append({"page": page["path"], "path": local_path, "width": 1200,
                             "height": 630, "bytes": dest.stat().st_size,
                             "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
                             "kind": "preserved-illustration"})
            continue
        image, layout = render(page)
        # A restrained palette keeps small Japanese type sharp and the PNG light.
        image = image.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
        image.save(dest, format="PNG", optimize=True)
        manifest.append({"page": page["path"], "path": local_path, "width": 1200,
                         "height": 630, "bytes": dest.stat().st_size,
                         "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(), **layout})
        if i % 100 == 0:
            print(f"Rendered {i}/{len(pages)} cards", flush=True)
    if args.home_only:
        update_home_manifest(root, all_pages, home)
    elif not args.sample:
        (root / "docs/launch-card-manifest.json").write_text(json.dumps({
            "kind": MANIFEST_KIND,
            "fonts": "Noto CJK, SIL Open Font License 1.1",
            "cards": manifest,
        }, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"cards": len(manifest), "total_bytes": sum(x["bytes"] for x in manifest),
                      "max_bytes": max(x["bytes"] for x in manifest)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
