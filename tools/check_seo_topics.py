#!/usr/bin/env python3
"""Verify SEO metadata, structured data and indexes for every ledger article."""
import argparse
import json
import sys
import subprocess
from collections import Counter
from pathlib import Path
from seo_history_audit import BASE, BASELINE, BRAND, read_page, ledger, extras, dictionary, git_files, evidence, norm, body
from seo_topic_overrides import load_topics, validate_topic, llms_line

def schema_nodes(page):
    return {n['@type']:n for graph in page['schema'] for n in graph.get('@graph',[]) if n['@type'] in ('Article','WebPage','BreadcrumbList')}

def check(root, baseline=None, compare_ref=None):
    topics=load_topics(root)
    rows=ledger((root/'docs/production-ledger.csv').read_text(encoding='utf-8-sig'))
    inv=json.loads((root/'docs/launch-url-inventory.json').read_text(encoding='utf-8'))
    entries={x['path']:x for x in inv['pages']}
    errors=[]
    def require(condition,p,msg):
        if not condition: errors.append(f'{p}: {msg}')
    require(set(topics)<=set(rows),'registry','not in ledger')
    keys=['data/search-index.json','library.html','llms.txt','sitemap.xml']
    files={p:(root/p).read_text(encoding='utf-8') for p in keys}
    index,library,llms,sitemap=extras(files)
    require(set(rows)<=set(index),'data/search-index.json','missing ledger article')
    require(set(rows)<=set(library),'library.html','missing ledger article')
    require(set(rows)<=set(llms),'llms.txt','missing ledger article')
    require({BASE+p for p in rows}<=set(sitemap),'sitemap.xml','missing ledger article')
    raw_index=json.loads(files[keys[0]])
    require(len(raw_index)==len(index),'data/search-index.json','duplicate URL')
    require(len(library)==(files['library.html'].count('<li data-title=')+files['library.html'].count('<li data-search=')),'library.html','duplicate/unparsed index entry')
    vocab=dictionary(rows)
    original=git_files(root,baseline,list(rows)+keys) if baseline else {}
    previous={}
    if compare_ref:
        old_paths=set(subprocess.check_output(["git","ls-tree","-r","--name-only",compare_ref],cwd=root,text=True).splitlines())
        previous=git_files(root,compare_ref,[p for p in rows if p in old_paths])
    titles=[];descs=[];counts=Counter()
    for p in rows:
        src=(root/p).read_text(encoding='utf-8')
        item=entries[p]
        x=read_page(src)
        counts['articles']+=1
        titles.append(x['title']);descs.append(x['description'])
        require(x['title']==item['title'] and bool(x['title']),p,'title/inventory')
        require(x['description']==item['description'] and bool(x['description']),p,'description/inventory')
        for key,v in [('og:title',x['title']),('twitter:title',x['title']),('og:description',x['description']),('twitter:description',x['description']),('og:url',BASE+p)]:
            require(x['og'].get(key)==[v],p,key)
        require(x['canonical']==BASE+p,p,'canonical')
        n=schema_nodes(x); article=n.get('Article',{}); web=n.get('WebPage',{})
        require(article.get('headline')==item['heading'] and norm(item['heading'])==norm(x['h1']),p,'Article headline/H1')
        require(article.get('description')==web.get('description')==x['description'],p,'JSON-LD description')
        require(web.get('name')==x['title'] and article.get('url')==web.get('url')==BASE+p,p,'JSON-LD name/URL')
        require(article.get('dateModified')==web.get('dateModified')==sitemap.get(BASE+p,{}).get('lastmod'),p,'dates')
        entry=topics.get(p,{})
        if entry:
            validate_topic(p,entry,src);counts['topic_pages']+=1
            for key in ('title','description'):
                if key in entry: require(x[key]==entry[key],p,'override '+key)
            if 'title' in entry: require(article.get('alternativeHeadline')==entry['title'].removesuffix(BRAND),p,'alternativeHeadline')
            for key in ('keywords','about','mentions'):
                if key in entry: require(article.get(key)==entry[key],p,'schema '+key)
            require(index.get(p,{}).get('keywords')==entry.get('keywords'),p,'index keywords')
            if 'title' in entry: require(index.get(p,{}).get('searchTitle')==entry['title'].removesuffix(BRAND),p,'index searchTitle')
            for word in entry.get('keywords',[]):
                counts['keyword_occurrences']+=1
                require(word in library.get(p,{}).get('data_title',''),p,'library missing '+word)
                require(all(word in e['description'] for e in llms.get(p,[])),p,'llms missing '+word)
        expected=llms_line(item)
        require(expected in files['llms.txt'].splitlines(),p,'llms entry stale')
        if baseline:
            orig=read_page(original[p]);counts['body_compared']+=1
            require(body(src)==body(original[p]),p,'body changed since baseline')
            require(orig['h1']==x['h1'],p,'H1 changed since baseline')
            require(orig['canonical']==x['canonical'],p,'canonical changed since baseline')
            ox=schema_nodes(orig)
            for key in ('citation','dateModified','image','author','publisher'):
                require(ox['Article'].get(key)==article.get(key),p,'baseline schema '+key)
            # Image and actual image-alt are outside the scope of this task.
            for key in orig['og']:
                if key not in ('og:title','twitter:title','og:description','twitter:description'):
                    require(x['og'].get(key)==orig['og'][key],p,'baseline OGP '+key)
        if p in previous:
            old=read_page(previous[p])
            before=norm(old['title']+' '+old['description'])
            now=norm(x['title']+' '+x['description']+' '+' '.join(article.get('keywords',[])))
            visible=evidence(src)
            lost=[w for w in vocab if w in before and w not in now and w in visible]
            require(not lost,p,'historical terms lost: '+', '.join(lost))
    for label,values in [('titles',titles),('descriptions',descs)]:
        require(len(set(values))==len(values),label,'duplicates')
    if baseline:
        require(files['sitemap.xml']==original['sitemap.xml'],'sitemap.xml','unexpected modification')
        origind,origlib,_,_=extras(original)
        require(set(index)==set(origind) and set(library)==set(origlib),'indexes','URL set changed')
        for p in rows:
            require(index.get(p,{}).get('title')==origind.get(p,{}).get('title') and library.get(p,{}).get('label')==origlib.get(p,{}).get('label'),p,'original index title changed')
    print(json.dumps({'counts':dict(counts),'errors':errors},ensure_ascii=False,indent=2))
    return bool(errors)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--baseline',nargs='?',const=BASELINE,help='one-off: require byte-identical article bodies and image/date/source data')
    p.add_argument('--compare-ref',help='reject lost dictionary terms relative to a Git revision')
    args=p.parse_args();sys.exit(check(args.root,args.baseline,args.compare_ref))
