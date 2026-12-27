#!/usr/bin/env python3
"""Check third-feature continuity, references and schema in the published HTML."""
from base64 import b64encode
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin

from prepare_launch import enhance_sources
from seo_history_audit import library_entries

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://djnaoyaman.github.io/jomon-yayoi/'
CHAPTERS = ['features/thought.html'] + [f'chapters/03-{n:02}.html' for n in range(2, 21)]


class Chapter(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.text = (ROOT / path).read_text(encoding='utf-8')
        self.ids, self.links, self.images, self.refs = [], [], [], []
        self.inside_figure = self.in_sources = False
        self.feed(self.text)
        self.close()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if 'id' in data:
            self.ids.append(data['id'])
        if tag == 'a':
            self.links.append(urljoin(BASE + self.path, data.get('href', '')))
        if tag == 'figure':
            self.inside_figure = True
        if tag == 'img' and self.inside_figure:
            self.images.append(urljoin(BASE + self.path, data['src']))
        if tag == 'ol' and 'sources' in data.get('class', '').split():
            self.in_sources = True
        if tag == 'li' and self.in_sources:
            self.refs.append(data.get('id'))
        if tag == 'meta' and data.get('http-equiv') == 'Content-Security-Policy':
            self.policy = data['content']

    def handle_endtag(self, tag):
        if tag == 'figure':
            self.inside_figure = False
        if tag == 'ol':
            self.in_sources = False


def main():
    pages = {BASE + name: Chapter(name) for name in CHAPTERS}
    count = 0
    for i, (url, page) in enumerate(pages.items()):
        name = page.path
        assert len(page.ids) == len(set(page.ids)), (name, 'duplicate id')
        assert page.images and page.refs, (name, 'illustrations or sources missing')
        assert all(page.text.count('/assets/thought-plates.' + ext + '"') == 1
                   for ext in ['js', 'css']), (name, 'viewer or stylesheet')
        for target in ['thought-first', 'paper', 'references']:
            assert target in page.ids, (name, target)
        for target in ['paper', 'references']:
            assert url + '#' + target in page.links, (name, target)
        for link in page.links:
            dest, _, anchor = link.partition('#')
            if dest in pages and anchor:
                assert anchor in pages[dest].ids, (name, link)
                count += 1
        for target, num in re.findall(r'<a class="ref" href="#([^"]+)">\[(\d+)\]</a>', page.text):
            assert page.refs[int(num) - 1] == target, (name, num, target)
        if i + 1 < len(CHAPTERS):
            assert BASE + CHAPTERS[i+1] + '#thought-first' in page.links, name
        payload = re.search(r'<script type="application/ld\+json">(.*?)</script>', page.text, re.S)[1]
        hashed = b64encode(sha256(payload.encode()).digest()).decode()
        assert "'sha256-" + hashed + "'" in page.policy, (name, 'CSP')
        article = next(x for x in json.loads(payload)['@graph'] if x['@type'] == 'Article')
        _, refs = enhance_sources(page.text.split('</head>')[1], add_jump=False)
        assert refs and refs == article.get('citation'), (name, 'schema citations')
    index = json.loads((ROOT / 'data/search-index.json').read_text(encoding='utf-8'))
    library = library_entries((ROOT / 'library.html').read_text(encoding='utf-8'))
    assert [row['url'] for row in index if row['url'] in CHAPTERS] == CHAPTERS
    assert [path for path in library if path in CHAPTERS] == CHAPTERS
    for n, name in enumerate(CHAPTERS, 1):
        assert f'第三特集第{n}章' in library[name]['data_title'], name
    first, *_, last = pages.values()
    assert first.images[0] in last.images, 'Opening and closing impressions must use the same image'
    print(f'{len(pages)} chapters, {count} linked fragments, '
          f'{sum(len(p.images) for p in pages.values())} picture placements checked.')


if __name__ == '__main__':
    main()
