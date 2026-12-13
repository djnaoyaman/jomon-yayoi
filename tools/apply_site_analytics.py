#!/usr/bin/env python3
"""Apply and verify the common analytics shell without rewriting any page content."""
from __future__ import annotations

import argparse
import html
from html.parser import HTMLParser
import re
from pathlib import Path
from urllib.parse import urlsplit
from gtm_shared import (BODY, FALLBACK, SCRIPT_PATH, GTM_ORIGIN, config, csp_sources,
                        fallback_tag, loader_tag, with_fallback)

HEAD = re.compile(r"(<head\b[^>]*>)(.*?)(</head\s*>)", re.I | re.S)
SCRIPT = re.compile(r"<script\b[^>]*\bsrc\s*=\s*([\'\"\x22])([^\'\"\x22]+)\1[^>]*>\s*</script\s*>", re.I)
CSP = re.compile(r'(<meta\b(?=[^>]*\bhttp-equiv\s*=\s*["\']Content-Security-Policy["\'])[^>]*\bcontent\s*=\s*")([^"]*)(")', re.I)
SIMPLE_POLICIES = ("script-src", "img-src", "connect-src", "frame-src")


class Tags(HTMLParser):
    def __init__(self, text: str):
        super().__init__(convert_charrefs=True)
        self.head = False
        self.scripts: list[tuple[bool, dict]] = []
        self.noscripts: list[dict] = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "head":
            self.head = True
        if tag == "script":
            self.scripts.append((self.head, a))
        if tag == "noscript" and "data-mina-gtm-noscript" in a:
            self.noscripts.append(a)

    def handle_endtag(self, tag):
        if tag == "head":
            self.head = False


def parse_policy(s: str) -> dict[str, list[str]]:
    result = {}
    for phrase in html.unescape(s).split(";"):
        parts = phrase.strip().split()
        if parts:
            if parts[0] in result:
                raise ValueError("Duplicate CSP directive: " + parts[0])
            result[parts[0]] = parts[1:]
    return result


def patch(text: str, ga: str | None, gtm: str | None) -> str:
    m = HEAD.search(text)
    if not m:
        raise ValueError("HTML missing head")
    body = text[m.end():]
    head = m[2]
    runtimes = [s for s in SCRIPT.finditer(head) if urlsplit(s[2]).path == SCRIPT_PATH]
    tag = loader_tag(ga, gtm)
    if runtimes:
        a = runtimes[0]
        if len(runtimes) != 1:
            raise ValueError("More than one shared analytics loader")
        head = head[:a.start()] + tag + head[a.end():]
    else:
        launch = next((s for s in SCRIPT.finditer(head) if urlsplit(s[2]).path.endswith("/assets/launch.js")), None)
        at = launch.start() if launch else len(head)
        head = head[:at] + tag + "\n" + head[at:]
    allowed = csp_sources(ga, gtm)
    policies = list(CSP.finditer(head))
    if len(policies) != 1:
        raise ValueError("Expected exactly one existing CSP meta. Generate the standard site head first.")
    a = policies[0]
    policy = parse_policy(a[2])
    known_google = {s for mode in (csp_sources("G-0000000001", None), csp_sources(None, "GTM-AAAAAA"))
                    for values in mode.values() for s in values}
    for k in SIMPLE_POLICIES:
        old = [s for s in policy.get(k, []) if s not in known_google]
        if allowed[k]:
            # Do not loosen other existing restrictions by a blanket permissive prefix.
            if k not in policy and k != "frame-src":
                old = list(policy.get("default-src", ["'self'"]))
            if "'none'" in old:
                old.remove("'none'")
            policy[k] = list(dict.fromkeys(old + allowed[k]))
        elif k in policy:
            if old:
                policy[k] = old
            else:
                del policy[k]
    content = html.escape("; ".join(" ".join([key] + values) for key, values in policy.items()), quote=True)
    head = head[:a.start(2)] + content + head[a.end(2):]
    return with_fallback(text[:m.start(2)] + head + m[3] + body, gtm)


def validate(text: str, ga: str | None, gtm: str | None) -> None:
    t = Tags(text)
    s = [(in_head, a) for in_head, a in t.scripts if urlsplit(a.get("src", "")).path == SCRIPT_PATH]
    if len(s) != 1 or not s[0][0] or loader_tag(ga, gtm) not in text:
        raise ValueError("Shared analytics loader missing, duplicated, or incorrectly configured")
    if any(urlsplit(a.get("src", "")).hostname in {"www.googletagmanager.com", "www.google-analytics.com"}
           for _, a in t.scripts):
        raise ValueError("Duplicate standalone Google tag")
    if gtm:
        b = BODY.search(text)
        f = fallback_tag(gtm)
        if not b or topology(text, f, b.end()) is False or len(t.noscripts) != 1:
            raise ValueError("Missing or duplicated body fallback")
        p = CSP.search(text)
        if not p:
            raise ValueError("Missing CSP")
        policy = parse_policy(p[2])
        for directive, origins in csp_sources(None, gtm).items():
            if not set(origins).issubset(policy.get(directive, [])):
                raise ValueError("CSP does not allow " + directive)
    elif t.noscripts:
        raise ValueError("Inactive GTM has a fallback")


def topology(text: str, expected: str, start: int) -> bool:
    return text.startswith(expected, start) and text.count(expected) == 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--check", action="store_true", help="Fail if any current or new HTML page is missing the expected integration")
    args = ap.parse_args()
    root = args.root.resolve()
    ga, gtm = config(root)
    files = [p for p in sorted(root.rglob("*.html")) if not any(part.startswith(".") for part in p.relative_to(root).parts)]
    errors = []
    changed = 0
    for p in files:
        try:
            old = p.read_text(encoding="utf-8")
            if args.check:
                validate(old, ga, gtm)
            else:
                new = patch(old, ga, gtm)
                validate(new, ga, gtm)
                if old != new:
                    p.write_text(new, encoding="utf-8")
                    changed += 1
        except (ValueError, OSError) as err:
            errors.append((str(p.relative_to(root)), str(err)))
    print(f"{len(files)} HTML pages; {changed} updated; {len(errors)} errors; container {gtm or 'disabled'}")
    for err in errors[:30]:
        print(*err, sep=": ")
    return bool(errors or not files)


if __name__ == "__main__":
    raise SystemExit(main())
