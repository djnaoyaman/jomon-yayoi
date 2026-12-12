#!/usr/bin/env python3
"""Create responsive WebP copies of approved PNG artwork; never edit originals.

By default, reads versioned assets/headers/*-vN.png (v1, v2, ...) and writes
-480/-960/-1440.webp alongside them. An original outside the repository can be supplied with
--source /path/to/original.png --slug history-v1.

The build ledger records the source hash, encoder settings, and output hashes.
Unchanged sources and intact derivatives are skipped. Existing files without a
ledger entry are encoded once for comparison and rewritten only if necessary.
Native SVG diagrams and the MINA logo are not inputs to this tool.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from PIL import Image, __version__ as PILLOW_VERSION


ROOT = Path(__file__).resolve().parents[1]
BUILD_VERSION = 1


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def write_changed(path: Path, value: bytes) -> bool:
    if path.is_file() and path.read_bytes() == value:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix="." + path.name + ".", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(value)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return True


def display_path(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.name


def load_ledger(path: Path) -> dict:
    if not path.exists():
        return {"version": BUILD_VERSION, "assets": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != BUILD_VERSION or not isinstance(data.get("assets"), dict):
        raise ValueError("Unexpected asset ledger format")
    return data


def build(source: Path, slug: str, output: Path, root: Path, options: dict, previous: dict | None) -> tuple[dict, list[str], bool]:
    original = source.read_bytes()
    source_hash = digest(original)
    widths = options["widths"]
    expected_paths = [display_path(output / f"{slug}-{width}.webp", root) for width in widths]
    if previous and previous.get("source_sha256") == source_hash and previous.get("options") == options:
        variants = previous.get("variants", [])
        if [variant.get("src") for variant in variants] == expected_paths:
            intact = True
            for variant, width in zip(variants, widths):
                path = output / f"{slug}-{width}.webp"
                if not path.is_file() or digest(path.read_bytes()) != variant.get("sha256"):
                    intact = False
                    break
            if intact:
                record = dict(previous, source_name=source.name)
                return record, [], True
    with Image.open(io.BytesIO(original)) as opened:
        if opened.format != "PNG" or getattr(opened, "n_frames", 1) != 1:
            raise ValueError(f"Expected a single-frame PNG: {source.name}")
        opened.load()
        profile = opened.info.get("icc_profile")
        alpha = "A" in opened.getbands() or "transparency" in opened.info
        picture = opened.convert("RGBA" if alpha else "RGB")
    source_width, source_height = picture.size
    variants, changed = [], []
    for width in widths:
        height = max(1, round(source_height * width / source_width))
        resized = picture.resize((width, height), Image.Resampling.LANCZOS)
        encoded = io.BytesIO()
        save_options = {"format": "WEBP", "quality": options["quality"], "method": options["method"]}
        if profile:
            save_options["icc_profile"] = profile
        resized.save(encoded, **save_options)
        value = encoded.getvalue()
        path = output / f"{slug}-{width}.webp"
        relative = display_path(path, root)
        if write_changed(path, value):
            changed.append(relative)
        variants.append({"src": relative, "width": width, "height": height,
                         "bytes": len(value), "sha256": digest(value),
                         "upscaled": width > source_width})
    record = {"source_name": source.name, "source_sha256": source_hash,
              "source_width": source_width, "source_height": source_height,
              "options": options, "variants": variants}
    return record, changed, False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--source", type=Path, help="One original PNG; defaults to versioned assets/headers/*-vN.png")
    parser.add_argument("--slug", help="Output name stem for --source, for example history-v1")
    parser.add_argument("--output-dir", type=Path, default=Path("assets/headers"))
    parser.add_argument("--ledger", type=Path, default=Path("docs/header-asset-build.json"))
    parser.add_argument("--widths", type=int, nargs="+", default=[480, 960, 1440])
    parser.add_argument("--quality", type=int, default=86)
    parser.add_argument("--method", type=int, choices=range(7), default=6)
    args = parser.parse_args()
    root = args.root.resolve()
    resolve = lambda path: path.resolve() if path.is_absolute() else (root / path).resolve()
    output, ledger_path = resolve(args.output_dir), resolve(args.ledger)
    try:
        if args.slug and not args.source:
            raise ValueError("--slug requires --source")
        if not 1 <= args.quality <= 100 or any(width < 1 for width in args.widths):
            raise ValueError("Quality must be 1–100 and widths must be positive")
        sources = ([resolve(args.source)] if args.source else
                   sorted(path for path in (root / "assets/headers").glob("*.png")
                          if re.fullmatch(r".+-v\d+", path.stem)))
        if not sources:
            raise ValueError("No PNG originals found; provide --source for an external original")
        jobs = [(source, args.slug or source.stem) for source in sources]
        for source, slug in jobs:
            if not source.is_file() or source.suffix.lower() != ".png":
                raise ValueError(f"Missing PNG original: {source}")
            if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", slug):
                raise ValueError("Use an ASCII filename stem with --slug")
            # Validate every input before any derivative is written.
            with Image.open(source) as image:
                if image.format != "PNG" or getattr(image, "n_frames", 1) != 1:
                    raise ValueError(f"Expected a single-frame PNG: {source.name}")
                image.verify()
        if len({slug for _, slug in jobs}) != len(jobs):
            raise ValueError("Output slugs must be unique")
        ledger = load_ledger(ledger_path)
        options = {"widths": sorted(set(args.widths)), "quality": args.quality,
                   "method": args.method, "resampling": "LANCZOS", "pillow": PILLOW_VERSION}
        changed, hits, assets = [], 0, []
        for source, slug in jobs:
            record, updated, cached = build(source, slug, output, root, options, ledger["assets"].get(slug))
            ledger["assets"][slug] = record
            changed.extend(updated)
            hits += int(cached)
            assets.append({"slug": slug, "variants": record["variants"]})
        encoded = (json.dumps(ledger, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        ledger_changed = write_changed(ledger_path, encoded)
        print(json.dumps({"sources": len(jobs), "cache_hits": hits, "changed_files": changed,
                          "ledger": display_path(ledger_path, root), "ledger_changed": ledger_changed,
                          "assets": assets}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Header assets: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
