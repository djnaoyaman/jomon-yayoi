#!/usr/bin/env python3
"""Build MINA app icons from the existing approved dogu mark.

The source is the site's original 180 px Apple Touch Icon, preserved verbatim.
Potrace traces its existing silhouette into real Bezier paths, not an embedded
bitmap. Pillow and Inkscape rasterize those paths for device-specific sizes.
Run from any directory with Python 3, Pillow, libpotrace, and Inkscape installed.
Potrace API: https://potrace.sourceforge.net/potracelib.pdf
"""

from __future__ import annotations

import ctypes as C
import ctypes.util
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ICON_DIR = ROOT / "assets" / "icons"
SOURCE = ICON_DIR / "mina-dogu-source.png"
PINK = "#FF49C6"
WHITE = "#FFFFFF"


class Point(C.Structure):
    _fields_ = [("x", C.c_double), ("y", C.c_double)]


class Curve(C.Structure):
    _fields_ = [
        ("n", C.c_int),
        ("tag", C.POINTER(C.c_int)),
        ("c", C.POINTER(Point * 3)),
    ]


class TracePath(C.Structure):
    pass


TracePath._fields_ = [
    ("area", C.c_int),
    ("sign", C.c_int),
    ("curve", Curve),
    ("next", C.POINTER(TracePath)),
    ("childlist", C.POINTER(TracePath)),
    ("sibling", C.POINTER(TracePath)),
    ("priv", C.c_void_p),
]


class TraceState(C.Structure):
    _fields_ = [
        ("status", C.c_int),
        ("plist", C.POINTER(TracePath)),
        ("priv", C.c_void_p),
    ]


class Bitmap(C.Structure):
    _fields_ = [
        ("w", C.c_int),
        ("h", C.c_int),
        ("dy", C.c_int),
        ("map", C.POINTER(C.c_ulong)),
    ]


def number(value):
    return format(value, ".3f").rstrip("0").rstrip(".")


def point(value):
    return f"{number(value.x)} {number(value.y)}"


def trace_mark():
    image = Image.open(SOURCE).convert("RGB")
    width, height = image.size
    if (width, height) != (180, 180):
        raise ValueError("Expected the preserved 180 x 180 source icon")
    library = ctypes.util.find_library("potrace")
    if not library:
        raise RuntimeError("Install libpotrace before rebuilding icons")
    tracer = C.CDLL(library)
    tracer.potrace_param_default.restype = C.c_void_p
    tracer.potrace_trace.argtypes = [C.c_void_p, C.POINTER(Bitmap)]
    tracer.potrace_trace.restype = C.POINTER(TraceState)
    tracer.potrace_state_free.argtypes = [C.POINTER(TraceState)]
    tracer.potrace_param_free.argtypes = [C.c_void_p]
    bits = C.sizeof(C.c_ulong) * 8
    stride = (width + bits - 1) // bits
    pixels = (C.c_ulong * (stride * height))()
    max_radius = 0
    for y in range(height):
        for x in range(width):
            _, green, _ = image.getpixel((x, y))
            if green < 180:
                pixels[y * stride + x // bits] |= 1 << (bits - 1 - x % bits)
                max_radius = max(
                    max_radius,
                    math.hypot(x + 0.5 - width / 2, y + 0.5 - height / 2),
                )
    bitmap = Bitmap(width, height, stride, pixels)
    parameters = tracer.potrace_param_default()
    state = tracer.potrace_trace(parameters, C.byref(bitmap))
    if not state or state.contents.status != 0:
        raise RuntimeError("The source icon could not be vectorized")
    commands = []
    path_count = 0
    segment_count = 0
    try:
        current = state.contents.plist
        while current:
            curve = current.contents.curve
            commands.append("M" + point(curve.c[curve.n - 1][2]))
            for i in range(curve.n):
                if curve.tag[i] == 2:  # POTRACE_CORNER; control point 0 is unused
                    commands.append("L" + point(curve.c[i][1]) + " " + point(curve.c[i][2]))
                else:  # POTRACE_CURVETO
                    commands.append("C" + " ".join(point(p) for p in curve.c[i]))
            commands.append("Z")
            path_count += 1
            segment_count += curve.n
            current = current.contents.next
    finally:
        tracer.potrace_state_free(state)
        tracer.potrace_param_free(parameters)
    return "".join(commands), max_radius, path_count, segment_count


def svg(path_data, *, color=PINK, opaque=True, maskable=False):
    background = '<rect width="180" height="180" fill="#FFFFFF"/>' if opaque else ""
    # Keep every visible pixel inside the 40%-radius maskable safe circle.
    # 36% leaves room for antialiasing and small path-fitting differences.
    transform = ' transform="translate(90 90) scale(0.72) translate(-90 -90)"' if maskable else ""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 180" role="img" aria-labelledby="title">\n'
        '<title id="title">MINAの土偶マーク</title>\n'
        + background
        + f'<path fill="{color}" fill-rule="evenodd"{transform} d="{path_data}"/>\n</svg>\n'
    )


def render(svg_path, destination, size):
    executable = shutil.which("inkscape")
    if not executable:
        raise RuntimeError("Install Inkscape before rebuilding icons")
    result = subprocess.run(
        [executable, str(svg_path), "--export-type=png", f"--export-filename={destination}",
         f"--export-width={size}", f"--export-height={size}"],
        capture_output=True, text=True,
    )
    if result.returncode:
        raise RuntimeError(result.stderr)
    # App icons are fully opaque, including the rounded-corner clipping area.
    image = Image.open(destination).convert("RGB")
    if image.size != (size, size):
        raise ValueError(f"Unexpected icon size for {destination}")
    image.save(destination, optimize=True)


def main():
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    data, source_radius, path_count, segment_count = trace_mark()
    if source_radius * 0.72 > 72:
        raise ValueError("Maskable source does not fit the 40% safe radius")
    (ROOT / "favicon.svg").write_text(svg(data), encoding="utf-8")
    (ICON_DIR / "mina-dogu.svg").write_text(svg(data, opaque=False), encoding="utf-8")
    (ROOT / "safari-pinned-tab.svg").write_text(svg(data, color="#000000", opaque=False), encoding="utf-8")
    raster_outputs = [
        (ROOT / "favicon-32x32.png", 32),
        (ICON_DIR / "favicon-16x16.png", 16),
        (ROOT / "apple-touch-icon.png", 180),
        (ICON_DIR / "icon-192.png", 192),
        (ICON_DIR / "icon-512.png", 512),
    ]
    for destination, size in raster_outputs:
        render(ROOT / "favicon.svg", destination, size)
    Image.open(ICON_DIR / "icon-512.png").save(
        ROOT / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)],
    )
    with tempfile.TemporaryDirectory(prefix="mina-icons-") as scratch:
        maskable_svg = Path(scratch) / "maskable.svg"
        maskable_svg.write_text(svg(data, maskable=True), encoding="utf-8")
        render(maskable_svg, ICON_DIR / "icon-maskable-512.png", 512)
    manifest = {
        "id": "/jomon-yayoi/",
        "name": "縄文・弥生の教科書 MINA",
        "short_name": "縄文・弥生",
        "description": "史実・学説・考察を区別しながら、縄文・弥生時代を学ぶオンライン教科書。",
        "lang": "ja",
        "dir": "ltr",
        "start_url": "/jomon-yayoi/",
        "scope": "/jomon-yayoi/",
        "display": "standalone",
        "background_color": WHITE,
        "theme_color": WHITE,
        "categories": ["education", "books"],
        "icons": [
            {"src": "/jomon-yayoi/assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "/jomon-yayoi/assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "/jomon-yayoi/assets/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    (ROOT / "site.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"paths": path_count, "segments": segment_count, "source_radius": round(source_radius, 2), "maskable_max_radius": round(source_radius * 0.72 / 180 * 512, 2), "maskable_safe_radius": 204.8, "png_sizes": [16, 32, 180, 192, 512]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
