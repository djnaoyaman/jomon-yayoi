"""Keep CSP inline-script hashes synchronized with the exact generated HTML.
Only the hash tokens in an existing script-src directive are replaced.
Unrelated directives, analytics origins, and all body bytes are left intact.
"""
import base64
import hashlib
import html
import re

_META = re.compile(r'(<meta\s+http-equiv="Content-Security-Policy"\s+content=")([^"]+)(")', re.I)
_SCRIPT = re.compile(r'<script\b([^>]*)>(.*?)</script\s*>', re.I | re.S)
_HASH = re.compile(r"'sha256-[A-Za-z0-9+/=]+'")

def refresh_inline_hashes(source: str) -> str:
    matches = list(_META.finditer(source))
    # A newly authored page can have no policy until finalize_launch.py runs.
    if not matches:
        return source
    if len(matches) != 1:
        raise ValueError("Expected exactly one generated CSP meta")
    expected = sorted({"'sha256-" + base64.b64encode(hashlib.sha256(m[2].encode()).digest()).decode() + "'"
                       for m in _SCRIPT.finditer(source) if not re.search(r'\bsrc\s*=', m[1], re.I)})
    old = html.unescape(matches[0][2])
    directives = old.split('; ')
    chosen = [i for i,d in enumerate(directives) if d.startswith('script-src ')]
    if len(chosen)!=1: raise ValueError("Expected one script-src directive")
    i=chosen[0]; tokens=directives[i].split()
    if "'unsafe-inline'" in tokens or "'unsafe-eval'" in tokens:
        raise ValueError("Refusing to retain unsafe executable script sources")
    non_hash=[t for t in tokens[1:] if not _HASH.fullmatch(t)]
    # Existing policy is self + sorted script hashes + permitted host origins.
    if "'self'" not in non_hash:raise ValueError("Expected self in script-src")
    non_hash.remove("'self'")
    directives[i]=' '.join(['script-src',"'self'",*expected,*non_hash])
    new='; '.join(directives)
    if old==new:return source
    m=matches[0]
    return source[:m.start(2)]+html.escape(new,quote=True)+source[m.end(2):]
