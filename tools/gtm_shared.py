"""One consent-first MINA analytics contract shared by generation and release checks."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

CONFIG = "tools/launch-config.json"
BASE = "https://djnaoyaman.github.io/jomon-yayoi/"
SCRIPT_PATH = "/jomon-yayoi/assets/analytics.js"
GTM_VERSION = "mina20261228"
GTM_ORIGIN = "https://www.googletagmanager.com"
MINA_GTM = "GTM-5C8NB8QH"
BODY = re.compile(r"<body\b[^>]*>", re.I)
FALLBACK = re.compile(r"<noscript\b(?=[^>]*\bdata-mina-gtm-noscript\b)[^>]*>.*?</noscript\s*>", re.I | re.S)
PUBLIC_PATH = re.compile(r"/jomon-yayoi/(?:|(?:[a-z0-9-]+/)?[A-Za-z0-9-]+\.html)\Z")
EXCLUDED = {"404.html", "about/use.html", "library.html", "search-v06.html"}


def config(root: Path) -> tuple[str | None, str | None]:
    obj = json.loads((root / CONFIG).read_text(encoding="utf-8"))
    if (not isinstance(obj, dict) or set(obj) != {"schema_version", "ga4_measurement_id", "gtm_container_id"}
            or type(obj["schema_version"]) is not int or obj["schema_version"] != 1):
        raise ValueError("Invalid launch-config.json schema")
    ga, gtm = obj["ga4_measurement_id"], obj["gtm_container_id"]
    if ga is not None or gtm not in (None, MINA_GTM):
        raise ValueError("Use the existing common MINA GTM or disable analytics; never direct GA")
    return ga, gtm


def public_path(url: str) -> str:
    u = urlsplit(url)
    if (u.scheme != "https" or u.netloc != "djnaoyaman.github.io" or u.query or u.fragment
            or not PUBLIC_PATH.fullmatch(u.path) or u.path.removeprefix("/jomon-yayoi/") in EXCLUDED):
        raise ValueError("Invalid approved MINA page")
    return u.path


def loader_tag(ga: str | None, gtm: str | None, page_url: str | None = None) -> str:
    if ga is not None:
        raise ValueError("Direct GA is not permitted")
    if not gtm or not page_url:
        return ""
    if gtm != MINA_GTM:
        raise ValueError("Not the common MINA GTM")
    p = html.escape(public_path(page_url), quote=True)
    return (f'<script src="{SCRIPT_PATH}?v={GTM_VERSION}" data-gtm-container-id="{gtm}" '
            f'data-mina-page="{p}" defer></script>')


def with_fallback(text: str, gtm: str | None) -> str:
    # Do not load remote frames when JavaScript or consent is unavailable.
    return FALLBACK.sub("", text)


def csp_sources(ga: str | None, gtm: str | None) -> dict[str, list[str]]:
    src = {"script-src": [], "img-src": [], "connect-src": [], "frame-src": []}
    if ga is not None:
        raise ValueError("Direct GA is not permitted")
    if gtm:
        src.update({
            "script-src": [GTM_ORIGIN],
            "img-src": [GTM_ORIGIN, "https://*.google-analytics.com"],
            "connect-src": [GTM_ORIGIN, "https://*.google-analytics.com", "https://*.analytics.google.com"],
        })
    return src
