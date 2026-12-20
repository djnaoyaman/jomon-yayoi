"""Reviewed topic metadata independent of reader-facing titles and prose."""
import html
import json
import re
from pathlib import Path

from seo_history_audit import BRAND, evidence, norm

OVERRIDES = "data/seo-topic-overrides.json"
YAMATAI_COVER = "features/yamatai.html"

def yamatai_paths(root):
    """Permanent chapter filenames do not follow the published reading order."""
    cover = (root / YAMATAI_COVER).read_text(encoding="utf-8")
    toc = re.findall(r'<a\b(?=[^>]*\bdata-ch="(\d+)")(?=[^>]*\bhref="\.\./(chapters/01-\d{2}\.html)")[^>]*>', cover)
    numbers = list(range(1, 21))
    paths = [path for _, path in toc]
    if ([int(n) for n, _ in toc] != numbers or
            set(paths) != {f"chapters/01-{n:02d}.html" for n in numbers}):
        raise ValueError(f"{YAMATAI_COVER}: expected 20 unique chapters in reading order")
    return [YAMATAI_COVER, *paths]

def yamatai_index(root, rows, source):
    paths = yamatai_paths(root)
    feature = {row["url"]: row for row in rows if row["url"] in paths}
    if len(feature) != len(paths) or sum(row["url"] in paths for row in rows) != len(paths):
        raise ValueError("data/search-index.json: missing or duplicate Yamatai entry")
    items = []
    for n, path in enumerate(paths):
        row = feature[path]
        label = "表紙" if n == 0 else f"第{n}章"
        row["displayLabel"] = label
        terms = ["第一特集", "第1特集", label, row["title"], row["category"], *row.get("aliases", [])]
        search = html.escape(" ".join(dict.fromkeys(terms)), quote=True)
        items.append(f'<li data-title="{search}"><a href="{path}">{label}　{html.escape(row["title"])}</a> <small>第一特集</small></li>')
    start, end = "<!-- yamatai:start -->", "<!-- yamatai:end -->"
    if source.count(start) != 1 or source.count(end) != 1 or source.index(start) > source.index(end):
        raise ValueError("library.html: invalid Yamatai index markers")
    updated = source.split(start)[0] + "\n".join([start, *items, end]) + source.split(end)[1]
    ordered = [feature[path] for path in paths] + [row for row in rows if row["url"] not in feature]
    return ordered, updated

def load_topics(root):
    p = root / OVERRIDES
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

def validate_topic(path, entry, source):
    text = evidence(source)
    for word in entry.get("keywords", []):
        if norm(word) not in text:
            raise ValueError(f"{path}: keyword not found in article: {word}")
    for key in ("about", "mentions"):
        for entity in entry.get(key, []):
            if norm(entity["name"]) not in text:
                raise ValueError(f"{path}: entity not found in article: {entity}")
    if "title" in entry and not entry["title"].endswith(BRAND):
        raise ValueError(f"{path}: title must include brand")
    if "description" in entry and not 20 <= len(entry["description"]) <= 160:
        raise ValueError(f"{path}: description length")

def apply_page_topic(page, entry):
    for key in ("title", "description", "keywords", "about", "mentions"):
        if key in entry:
            page[key] = entry[key]

def enrich_article(article, entry):
    if "title" in entry:
        article["alternativeHeadline"] = entry["title"].removesuffix(BRAND)
    for key in ("keywords", "about", "mentions"):
        if key in entry:
            article[key] = entry[key]

def llms_line(page):
    words = page.get("keywords", [])
    note = " 関連語：" + "、".join(words) + "。" if words else ""
    return f'- [{page["heading"]}]({page["url"]}): {page["description"]}{note}'

def index_outputs(root, topics):
    """Preserve original index labels/readings. Add functional search aliases."""
    index_path = root / "data/search-index.json"
    rows = json.loads(index_path.read_text(encoding="utf-8"))
    for row in rows:
        entry = topics.get(row["url"], {})
        if "keywords" in entry: row["keywords"] = entry["keywords"]
        else: row.pop("keywords",None)
        if "title" in entry: row["searchTitle"] = entry["title"].removesuffix(BRAND)
        else: row.pop("searchTitle",None)
    library = root / "library.html"
    source = library.read_text(encoding="utf-8")
    rows, source = yamatai_index(root, rows, source)
    # The existing inline search handler uses data-title. Preserve its CSP hash.
    def replace(m):
        attr, val, url = m[1],html.unescape(m[2]),m[3]
        entry = topics.get(url,{})
        # Remove our own previous suffix so regeneration is idempotent.
        val = val.split(" ｜関連語 ",1)[0]
        words = entry.get("keywords", [])
        if words: val += " ｜関連語 " + " ".join(words)
        return '<li '+attr+'="'+html.escape(val,quote=True)+'"><a href="'+url+'">'
    updated = re.sub(r'<li (data-title|data-search)="([^"]*)"><a href="([^"]*)">',replace,source)
    return {index_path:json.dumps(rows,ensure_ascii=False,indent=2)+"\n",library:updated}

def sync_indexes(root, topics, check=False):
    changed=[]
    for path,value in index_outputs(root,topics).items():
        if path.read_text(encoding="utf-8") != value:
            changed.append(path.relative_to(root).as_posix())
            if not check: path.write_text(value,encoding="utf-8")
    return changed
