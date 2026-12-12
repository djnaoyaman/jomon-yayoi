import csv,json,re
from pathlib import Path
root=Path.cwd()
rows=list(csv.DictReader(open(root/'docs/production-ledger.csv',encoding='utf-8-sig')))
idx=json.loads((root/'data/search-index.json').read_text())
paths={r['公開URL相対パス'] for r in rows}
assert len(rows)==len(paths)==len({r['ID'] for r in rows})==570
assert {x['url'] for x in idx}==paths|{'atlas.html'}
assert all((root/p).is_file() for p in paths)
changed=[]
for p in sorted(root.rglob('*.html')):
    if '.git' in p.parts or p.name=='search-v06.html':continue
    old=p.read_text(); s=old
    s=re.sub(r'制作プレビュー v0\.\d+', '公開版・継続更新', s)
    s=re.sub(r'v0\.\d+ 制作プレビュー', '公開版・継続更新', s)
    s=s.replace('MINA EDITORIAL PROJECT / VOL. 0.38','MINA EDITORIAL PROJECT / 2026')
    s=s.replace('正式挿絵・最終校正は後工程','本文・出典は継続更新').replace('正式刊行前','継続更新')
    s=s.replace('正式挿絵は後工程で追加します。','掲載図版には説明用の模式図を含みます。')
    s=s.replace('・正式挿絵・','・').replace('正式挿絵・全ルビ','全ルビ').replace('全ルビ、正式挿絵、','全ルビ、')
    s=s.replace('個別研究・挿絵の考証・正式校正は未完了です。','個別研究・正式校正は継続して行います。')
    s=s.replace('現在は公開仕上げ中です。','公開版として、日々内容を見直していきます。')
    rel=p.relative_to(root).as_posix()
    if rel in paths or rel=='index.html':s=s.replace('<meta name="robots" content="noindex,follow">','<meta name="robots" content="index,follow">')
    if s!=old:
        assert re.findall(r'(?:href|src)="[^"]*"',s)==re.findall(r'(?:href|src)="[^"]*"',old),rel
        p.write_text(s);changed.append(rel)
ledger=root/'docs/production-ledger.csv'
fields=list(rows[0]); fields.append('実用公開判定') if '実用公開判定' not in fields else None
for r in rows:
    r['版']='0.94'; r['実用公開判定']='公開可（継続更新・厳密合格別）'
with ledger.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields,quoting=csv.QUOTE_ALL,lineterminator='\n'); w.writeheader(); w.writerows(rows)
state_path=root/'docs/STATE.json'; state=json.loads(state_path.read_text()); state.update(version='0.94',date='2026-12-12',base_commit='7b5b6c02d2c76c828024e2eb184218dae5cdc331',launch_status='実用公開版・日次改善へ移行準備',launch_practical_passed=570,launch_major_remaining=None,launch_practical_scope='既存570件レビュー・オフライン検査を再利用、全570件のID・索引・見出し・三層・出典と内部参照7430件のローカル検査。個別史実・外部リンク・本番HTTPの厳密検査は未完。',formal_passed=0,illustration_launch_required=False,reader_status_pages_updated=len(changed),deployment='v0.94 デプロイ結果は実行後に確認');state_path.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n')
(root/'docs/NEXT.md').write_text('# v0.94 次の制作\n- 実用公開版として570記事を継続改善する。追加挿絵・アイコンの再作業は不要。\n- 本番Pages確認、重大な問題の優先修正、一次資料・ルビ・学説の精査は日次改善へ。\n- 厳密な全件合格は未達。実施済みの検査を再利用し、未検査項目は合格扱いしない。\n')
(root/'docs/QA-v94.md').write_text('# v0.94 実用公開判定 2026-12-12\n- 既存のレビュー570件・オフラインブラウザ検査570件を再利用。\n- v0.93保存版で570件の固有ID・個別URL・索引（別途位置索引1件）・h1・三層・出典・外部出典リンクの存在を確認。ローカル内部参照7430件、欠損0、フラグメント欠損0。\n- 公開案内と検索エンジン設定を一括更新。記事・トップのみindex,follow。本文の史料留保・既存図版・リンクは維持。\n- 実用公開可570件は構造と既存レビューに基づく運用上の判定であり、厳密な史実検証・外部リンク生存・実機・本番URLを保証しない。厳密合格0、重大な史実残件は未集計。\n- 軽微な改善は日次継続更新へ。\n')
p=root/'docs/DEFERRED_TODO.md';s=p.read_text();s+='\n## v0.94 継続改善\n- 個別の原報告・原論文照合、ルビ・文体、出典URLの生存確認を日次更新として進める。重大な誤りや機能支障は発見時に優先修正。追加挿絵は再開指示まで不要。\n';p.write_text(s)
assert len(changed)==581
print('CHANGED',len(changed),'ARTICLES',sum(x in paths for x in changed))
