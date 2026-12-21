#!/usr/bin/env python3
"""Apply the topic registry to existing generated HTML heads and discovery files.
No article HTML outside head is modified. No publication or network operations.
"""
import argparse
import html
import json
import re
from pathlib import Path
from seo_history_audit import BRAND, body, read_page
from seo_topic_overrides import load_topics, validate_topic, apply_page_topic, enrich_article, sync_indexes, llms_line

def apply(root,check=False):
    topics=load_topics(root)
    inv_path=root/'docs/launch-url-inventory.json'
    inv=json.loads(inv_path.read_text(encoding='utf-8'))
    inventory={x['path']:x for x in inv['pages']}
    changed=[]
    def write(path,value):
        if path.read_text(encoding='utf-8')!=value:
            changed.append(path.relative_to(root).as_posix())
            if not check:path.write_text(value,encoding='utf-8')
    for p,entry in topics.items():
        path=root/p
        page=inventory[p]
        if page['kind']!='article': raise ValueError(f'Not an article: {p}')
        old=path.read_text(encoding='utf-8')
        validate_topic(p,entry,old)
        apply_page_topic(page,entry)
        head,tail=old.split('</head>',1)
        head=re.sub(r'<title>[^<]*</title>',lambda m:'<title>'+html.escape(page['title'])+'</title>',head,count=1)
        def meta(m):
            return m[1]+html.escape(page['title'] if m[2] in ('og:title','twitter:title') else page['description'],quote=True)+m[3]
        head=re.sub(r'(<meta (?:name|property)="(description|og:title|og:description|twitter:title|twitter:description)" content=")[^"]*(">)(?=\s|<|$)',meta,head)
        def schema(m):
            obj=json.loads(m[2])
            for node in obj.get('@graph',[]):
                if node.get('@type')=='Article':
                    node['description']=page['description']; enrich_article(node,entry)
                elif node.get('@type')=='WebPage':
                    node['name']=page['title'];node['description']=page['description']
            return m[1]+json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+m[3]
        head=re.sub(r'(<script type="application/ld\+json">)([\s\S]*?)(</script>)',schema,head)
        result=head+'</head>'+tail
        from site_security import refresh_inline_hashes
        result=refresh_inline_hashes(result)
        assert body(result)==body(old)
        parsed=read_page(result)
        assert parsed['title']==page['title'] and parsed['description']==page['description'],p
        write(path,result)
    write(inv_path,json.dumps(inv,ensure_ascii=False,indent=2)+'\n')
    changed.extend(sync_indexes(root,topics,check))
    llms=root/'llms.txt'; source=llms.read_text(encoding='utf-8')
    by_url={inventory[p]['url']:inventory[p] for p in topics}
    updated=re.sub(r'^- \[.*?\]\((https://[^)]+)\): .*$',lambda m:llms_line(by_url[m[1]]) if m[1] in by_url else m[0],source,flags=re.M)
    write(llms,updated)
    print(json.dumps({'topic_pages':len(topics),'changed_files':len(changed),'check':check},ensure_ascii=False))
    if check and changed:
        print('Stale files:',', '.join(changed[:15]))
        raise SystemExit(1)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--check',action='store_true')
    args=p.parse_args();apply(args.root,args.check)
