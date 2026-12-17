#!/usr/bin/env python3
"""Compare actual HTML and discovery surfaces for every article in the ledger."""
import argparse
import csv
import hashlib
import html
import io
import json
import re
import subprocess
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from html.parser import HTMLParser

PARENT = "2742ae56162f1b34918ad5469ab9f52d6f8bc2d0"
BASELINE = "40072050b45c909dc8108862555cad0d201462cd"
BASE = "https://djnaoyaman.github.io/jomon-yayoi/"
BRAND = " | 縄文・弥生の教科書 MINA"

def norm(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s)).strip()

def plain(s):
    s = re.sub(r'<(rt|rp|script|style)\b[^>]*>[\s\S]*?</\1>', '', s, flags=re.I)
    return norm(html.unescape(re.sub(r'<[^>]*>', '', s)))

def body(s):
    return re.split(r'</head\s*>', s, maxsplit=1, flags=re.I)[1]

def evidence(s):
    # Exclude sources, navigation and scripts as an evidence source.
    b = body(s)
    b = re.sub(r'<(nav|aside|footer|script|style)\b[^>]*>[\s\S]*?</\1>', '', b, flags=re.I)
    b = re.sub(r'<ol\b[^>]*class="[^"]*sources[^"]*"[^>]*>[\s\S]*?</ol>', '', b, flags=re.I)
    return plain(b)

class Tags(HTMLParser):
    def __init__(self, s):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.canonical = ""
        self.feed(s)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta':
            key = a.get('name') or a.get('property')
            if key: self.meta.setdefault(key, []).append(a.get('content',''))
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonical = a.get('href','')

def read_page(s):
    h = s.split('</head>',1)[0]
    tags = Tags(h)
    matches = re.findall(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>([\s\S]*?)</script>', h, re.I)
    schema = [json.loads(x) for x in matches]
    return {
        'title': html.unescape(re.search(r'<title>([\s\S]*?)</title>',h,re.I)[1]),
        'description': tags.meta.get('description',[''])[0],
        'og': {k:v for k,v in tags.meta.items() if k.startswith(('og:', 'twitter:'))},
        'schema': schema,
        'canonical': tags.canonical,
        'h1': plain(re.search(r'<h1\b[^>]*>([\s\S]*?)</h1>',body(s),re.I)[1]),
        'body_sha256': hashlib.sha256(body(s).encode()).hexdigest(),
    }

def git_files(root, ref, paths):
    """Read exact blobs in one cat-file batch; raise on missing/truncated objects."""
    keys = [ref+':'+p for p in paths]
    raw = subprocess.check_output(['git','cat-file','--batch'],input=('\n'.join(keys)+'\n').encode(),cwd=root)
    result = {}
    f = io.BytesIO(raw)
    for p in paths:
        header = f.readline().decode().split()
        if len(header)!=3 or header[1]!='blob': raise ValueError((p,header))
        n = int(header[2]); data=f.read(n)
        if len(data)!=n or f.read(1)!=b'\n': raise ValueError(p)
        result[p]=data.decode('utf-8')
    return result

def ledger(s):
    rows = list(csv.DictReader(io.StringIO(s.lstrip('\ufeff'))))
    d = {x['公開URL相対パス']:x for x in rows}
    if len(rows)!=len(d): raise ValueError("duplicate ledger URL")
    return d

def dictionary(rows):
    words = set("陳寿 三国志 魏志倭人伝 魏書 倭人条 後漢書 邪馬台国 卑弥呼 帯方郡 対馬国 一大国 末廬国 伊都国 投馬国 親魏倭王 白鳥庫吉 内藤湖南 九州説 畿内説 東遷説 ヤマト王権 三角縁神獣鏡 銅鏡 箸墓古墳 平原遺跡 纒向遺跡 吉野ヶ里遺跡 水田稲作 環壕集落 縄文時代 弥生時代 旧石器時代 炭素14 年輪年代法 古環境 続縄文文化 貝塚文化 交易 生産技術 原文 現代語訳 異文 底本 里数 方角 水行 陸行 航路 葬送 外交 墓制 盛土 土器 石器 稲作 漁労 狩猟 採集 放射性炭素年代測定".split())
    for p,r in rows.items():
        if p.startswith(('terms/','sites/','researchers/','museums/')):
            word = re.split(r'[（(]',r['章・項目'])[0].strip()
            if 2<=len(word)<=40: words.add(word)
    return sorted(map(norm,words),key=lambda x:(-len(x),x))

def llms_entries(s):
    out={}
    for m in re.finditer(r'^- \[(.*?)\]\('+re.escape(BASE)+r'([^)]*)\)(?:: (.*))?$',s,re.M):
        out.setdefault(m[2],[]).append({'label':m[1],'description':m[3] or ''})
    return out

def library_entries(s):
    return {m[2]:{'data_title':html.unescape(m[1]),'label':plain(m[3])} for m in re.finditer(r'<li data-(?:title|search)="([^"]*)"><a href="([^"]*)">([\s\S]*?)</a>',s)}

def sm_entries(s):
    return {n.findtext('{*}loc'): {'lastmod':n.findtext('{*}lastmod'),'images':[e.text for e in n.findall('{*}image/{*}loc')]} for n in ET.fromstring(s)}

def extras(files):
    return ({x['url']:x for x in json.loads(files['data/search-index.json'])},
            library_entries(files['library.html']),llms_entries(files['llms.txt']),sm_entries(files['sitemap.xml']))

def audit(root, old, new, destination):
    fix=['docs/production-ledger.csv','data/search-index.json','library.html','llms.txt','sitemap.xml']
    a=git_files(root,old,fix); b=git_files(root,new,fix)
    la,lb=ledger(a[fix[0]]),ledger(b[fix[0]])
    if la.keys()!=lb.keys(): raise ValueError('ledger membership changed')
    paths=list(lb)
    # Compare category-page link labels as well as central search indexes.
    index_paths=sorted({p.split('/')[0]+'/index.html' for p in paths if p.split('/')[0] not in ('chapters','features')} | {'features/yamatai.html','features/transition.html','features/thought.html','index.html'})
    a.update(git_files(root,old,sorted(set(paths+index_paths))))
    b.update(git_files(root,new,sorted(set(paths+index_paths))))
    ax,bx=extras(a),extras(b); vocab=dictionary(lb)
    records=[]; counts=Counter()
    for p in paths:
        x,y=read_page(a[p]),read_page(b[p])
        for key, v in zip(('search_index','library_index','llms','sitemap'), range(4)):
            q=BASE+p if v==3 else p
            x[key]=ax[v].get(q); y[key]=bx[v].get(q)
        def category_links(files):
            result={}
            for src in index_paths:
                labels=[]
                for m in re.finditer(r'<a\b[^>]*href="([^"]+)"[^>]*>([\s\S]*?)</a>',files[src],re.I):
                    import posixpath
                    href=m[1].split('#')[0]
                    target=(href.removeprefix(BASE) if href.startswith(BASE) else href.removeprefix('/jomon-yayoi/') if href.startswith('/jomon-yayoi/') else posixpath.normpath(posixpath.join(posixpath.dirname(src),href)))
                    if target==p: labels.append(plain(m[2]))
                if labels: result[src]=labels
            return result
        x['category_links']=category_links(a); y['category_links']=category_links(b)
        changed=[k for k in x if x[k]!=y[k]]
        counts.update(changed)
        before=norm(x['title'].removesuffix(BRAND)+' '+x['description'])
        after=norm(y['title'].removesuffix(BRAND)+' '+y['description'])
        backed=evidence(b[p])
        candidates=[w for w in vocab if w in before and w not in after]
        supported=[w for w in candidates if w in backed]
        # Avoid reporting subwords twice, e.g. 遺跡 within 三内丸山遺跡.
        supported=[w for w in supported if not any(w!=v and w in v for v in supported)]
        unsupported=[w for w in candidates if w not in backed]
        records.append({'path':p,'ledger_title':lb[p]['章・項目'],'changed':changed,'lost_supported_candidates':supported,'lost_unverified_candidates':unsupported,'before':x,'after':y})
    summary={'from':old,'to':new,'article_count':len(records),'changed_fields':dict(counts),
             'supported_candidate_pages':sum(bool(r['lost_supported_candidates']) for r in records),
             'supported_candidate_occurrences':sum(len(r['lost_supported_candidates']) for r in records),
             'unverified_candidate_pages':sum(bool(r['lost_unverified_candidates']) for r in records),
             'global_index_file_changed':{p:a[p]!=b[p] for p in fix},
             'sitemap_url_count_before':len(ax[3]),'sitemap_url_count_after':len(bx[3]),
             'sitemap_added':sorted(bx[3].keys()-ax[3].keys()),'sitemap_removed':sorted(ax[3].keys()-bx[3].keys())}
    destination.mkdir(parents=True,exist_ok=True)
    (destination/'comparison.json').write_text(json.dumps({'summary':summary,'articles':records},ensure_ascii=False,indent=2)+'\n')
    with (destination/'comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f); w.writerow(['path','changed','lost_supported_candidates','lost_unverified_candidates','old_title','new_title','old_description','new_description','old_h1','new_h1'])
        for r in records:
            x,y=r['before'],r['after']; w.writerow([r['path'],';'.join(r['changed']),';'.join(r['lost_supported_candidates']),';'.join(r['lost_unverified_candidates']),x['title'],y['title'],x['description'],y['description'],x['h1'],y['h1']])
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--before',default=PARENT);p.add_argument('--after',default=BASELINE)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();audit(args.root,args.before,args.after,args.out)
