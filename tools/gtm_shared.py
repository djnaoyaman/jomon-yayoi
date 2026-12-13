"""One public analytics-loader contract shared by generation and release checks."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

CONFIG = "tools/launch-config.json"
SCRIPT_PATH = "/jomon-yayoi/assets/analytics.js"
GTM_VERSION = "gtm1"
GTM_ORIGIN = "https://www.googletagmanager.com"
GA_MEASUREMENT = re.compile(r"G-[A-Z0-9]{10}\Z")
GTM_CONTAINER = re.compile(r"GTM-[A-Z0-9]{6,10}\Z")
BODY = re.compile(r"<body\b[^>]*>", re.I)
FALLBACK = re.compile(r"<noscript\b(?=[^>]*\bdata-mina-gtm-noscript\b)[^>]*>.*?</noscript\s*>", re.I | re.S)


def config(root: Path) -> tuple[str | None, str | None]:
    obj = json.loads((root / CONFIG).read_text(encoding="utf-8"))
    if (not isinstance(obj, dict) or not {"schema_version", "ga4_measurement_id"}.issubset(obj)
            or set(obj) - {"schema_version", "ga4_measurement_id", "gtm_container_id"}
            or type(obj["schema_version"]) is not int or obj["schema_version"] != 1):
        raise ValueError("Invalid launch-config.json schema")
    ga, gtm = obj["ga4_measurement_id"], obj.get("gtm_container_id")
    if ga is not None and (not isinstance(ga, str) or not GA_MEASUREMENT.fullmatch(ga)
                           or ga in {"G-XXXXXXXXXX", "G-0000000000", "G-YYYYYYYYYY"}):
        raise ValueError("Expected an issued GA4 G-... measurement ID or null")
    if gtm is not None and (not isinstance(gtm, str) or not GTM_CONTAINER.fullmatch(gtm)):
        raise ValueError("Expected a GTM-... container ID or null")
    if ga and gtm:
        raise ValueError("Choose GTM or a direct GA4 tag, not both")
    return ga, gtm


def loader_tag(ga: str | None, gtm: str | None) -> str:
    if gtm:
        return f'<script src="{SCRIPT_PATH}?v={GTM_VERSION}" data-gtm-container-id="{html.escape(gtm)}" defer></script>'
    data = f' data-measurement-id="{html.escape(ga)}"' if ga else ""
    return f'<script src="{SCRIPT_PATH}"{data} defer></script>'


def fallback_tag(gtm: str) -> str:
    return (f'<noscript data-mina-gtm-noscript><iframe src="{GTM_ORIGIN}/ns.html?id={html.escape(gtm)}" '
            'height="0" width="0" hidden aria-hidden="true" title="Google Tag Manager"></iframe></noscript>')


def with_fallback(text: str, gtm: str | None) -> str:
    text = FALLBACK.sub("", text)
    if not gtm:
        return text
    m = BODY.search(text)
    if not m:
        raise ValueError("HTML missing opening body tag")
    return text[:m.end()] + fallback_tag(gtm) + text[m.end():]


def csp_sources(ga: str | None, gtm: str | None) -> dict[str, list[str]]:
    # Google Tag Manager and Google Analytics without Ads. Do not add
    # unsafe-inline, unsafe-eval, broad host wildcards, or ad endpoints.
    src = {"script-src": [], "img-src": [], "connect-src": [], "frame-src": []}
    if gtm:
        src.update({
            "script-src": [GTM_ORIGIN],
            "img-src": [GTM_ORIGIN, "https://*.google-analytics.com"],
            "connect-src": [GTM_ORIGIN, "https://*.google-analytics.com", "https://*.analytics.google.com"],
            "frame-src": [GTM_ORIGIN],
        })
    elif ga:
        src.update({
            "script-src": [GTM_ORIGIN],
            "img-src": [GTM_ORIGIN, "https://*.google-analytics.com"],
            "connect-src": [GTM_ORIGIN, "https://*.google-analytics.com", "https://*.google.com"],
        })
    return src
