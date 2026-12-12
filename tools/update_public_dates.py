#!/usr/bin/env python3
"""Keep production notes out of reader-facing pages and stamp the pages edited."""
import argparse
from datetime import date
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DATE = r'(?:20\d{2}[-.]\d{1,2}[-.]\d{1,2}|20\d{2}年\d{1,2}月\d{1,2}日)'
SPACE = r'[ \t\u3000]*'
STAMP = re.compile(r'<span class="page-updated">更新日 <time datetime="([0-9-]+)">[^<]+</time></span>')
STATUS = re.compile(r'[ \t\u3000]*(?:[｜・][ \t\u3000]*公開版・継続更新|[（(]公開版・継続更新[）)])')
WORK = re.compile(r'初稿|制作中の導入|後工程|最終校正|次工程|資料再点検|再点検資料|資料再照合|制作日|資料再点検・追補')
TAGS = re.compile(r'<[^>]*>')
RT = re.compile(r'<rt\b[^>]*>.*?</rt>',re.S)

def plain(s):
    return TAGS.sub('', RT.sub('', s)).strip()

def clean(body):
    body = STATUS.sub('', body)
    body = re.sub(r'<small>編集 MINA'+SPACE+r'｜'+SPACE+r'制作初稿'+SPACE+DATE+r'(?:'+SPACE+r'｜'+SPACE+r'(?:本文・出典は)?継続更新)?</small>', '<small>編集 MINA</small>', body)
    body = re.sub(r'<small>'+SPACE+r'(?:制作)?初稿'+SPACE+r'</small>', '', body)
    # Retain interpretive qualifications in the source and text; drop generic production boilerplate.
    def note(m):
        t = plain(m[2])
        if not t.startswith('制作初稿。'):
            return m[0]
        retained = {
          '史料の抜粋・試訳は底本画像未照合。': '史料の抜粋と試訳は公開翻刻に基づきます。底本画像とは照合していません。',
        }
        return ''.join(m[1]+v+'</p>' for k,v in retained.items() if k in t)
    body = re.sub(r'(<p class="note">)((?:(?!</p>).)*)</p>', note, body, flags=re.S)

    def small(m):
        t = plain(m[2])
        if '後工程' in t:
            if t.startswith(('展示替え・休館等は施設の最新案内をご確認ください。','発表・更新・会期開始日は発掘日と区別。','確認範囲は公開解説・抄録・書誌。')):
                return m[1] + m[2].split('。', 1)[0] + '。</small>'
            if '初稿' in t or t.startswith(('全ルビ','原論文全文','原報告書')):
                return ''
        if re.fullmatch(r'(?:資料再点検(?:・追補)?|再点検資料|(?:公式|施設公式|指定)資料再照合|(?:福岡|春日|糸島)市資料の再照合|原論文の確認)[（(]'+DATE+r'[）)]', t):
            return ''
        if re.fullmatch(r'(?:復元品の寸法|寸法表記差の比較)'+SPACE+r'[（(]?'+DATE+r'[）)]?',t):
            return m[1]+re.sub(SPACE+r'[（(]?'+DATE+r'[）)]?$', '', m[2])+'</small>'
        if '書誌のみ。本文確認のための次工程資料。' in t:
            return m[1]+m[2].replace('書誌のみ。本文確認のための次工程資料。','書誌のみを参照。')+'</small>'
        if '論文本文の精査は別工程。' in t:
            return m[1]+m[2].replace('論文本文の精査は別工程。','論文本文は参照していません。')+'</small>'
        return m[0]
    body = re.sub(r'(<small\b[^>]*>)((?:(?!</small>).)*)</small>', small, body, flags=re.S)
    body = re.sub(r'(<h2\b[^>]*>)資料再点検[（(]'+DATE+r'[）)]</h2>',r'\1資料から分かること</h2>',body)
    body = re.sub(r'<(?:span|strong)\b[^>]*>資料再点検(?:[（(]'+DATE+r'[）)])?</(?:span|strong)>'+SPACE, '', body)
    body = body.replace('資料再点検 — 公的機関の解説','公的機関の解説')
    body = re.sub(r'(?:確認資料|再点検資料)[（(]'+DATE+r'[）)]','出典',body)
    # Consultation timestamps describe our process. Publication dates, exhibit dates, the editions of the sources, and source links stay.
    body = re.sub(r'[（(]'+DATE+r'(?:参照|確認)[）)]','',body)
    body = re.sub(r'([、,])'+DATE+r'(?:参照|確認)(?=[。 ）)])','',body)
    body = re.sub(r'[ \u3000]*／[ \u3000]*参照'+SPACE+DATE,'',body)
    body = re.sub(r'(?:操作案内の)?(?:参照日|確認日)'+SPACE+DATE+r'[。]?', '', body)
    body = re.sub(r'(参照)'+SPACE+DATE+r'(?=。|[ \u3000]*[）<])',r'\1',body)
    body = re.sub(r'<small>\s*(?:参照)?\s*</small>', '', body)
    body = re.sub(r'<br\s*/?>(?=\s*</li>)', '', body)
    body = re.sub(r'[ \u3000]+（原典未閲覧と明記したものは探索資料）','（原典未閲覧と明記したものは探索資料）',body)
    body = body.replace('制作中の導入章です。出典の照合は実施済みですが、個別研究・正式校正は継続して行います。','出典と研究上の留意点は、各章の末尾に掲載しています。')
    body = body.replace('この章は比較方法の初稿であり、全学説の<ruby>評価<rt>ひょうか</rt></ruby>を終えたものではありません。今後、提唱者の<ruby>原著<rt>げんちょ</rt></ruby>と反論を<ruby>確認<rt>かくにん</rt></ruby>し、比較表を増補します。','この章は比較の方法を示すもので、すべての学説を評価するものではありません。')
    body = body.replace('ここでは抄録を確認し、集計表は次工程に残します。','ここでは論文の抄録に基づいています。')
    body = body.replace('の直接照合は次工程です。','とは直接照合していません。')
    body = body.replace('ここでは<ruby>抄録<rt>しょうろく</rt></ruby>を<ruby>確認<rt>かくにん</rt></ruby>し、集計表は次工程に残します。','ここでは論文の<ruby>抄録<rt>しょうろく</rt></ruby>に基づいています。')
    body = re.sub(r'<ruby>原文<rt>げんぶん</rt></ruby>・訓読・<ruby>現代語訳<rt>げんだいごやく</rt></ruby>は<ruby>底本<rt>ていほん</rt></ruby>を固定してから制作します。','',body)
    body = re.sub(r'<p>次の<ruby>研究<rt>けんきゅう</rt></ruby>では、(?:(?!</p>).)*?個別に登録します。</p>','',body,flags=re.S)
    body = re.sub(r'<br\s*/?>(?=\s*</li>)', '', body)
    body = body.replace('（調査予定の影印）','（影印）')
    body = body.replace('公開版として、日々内容を見直していきます。','')
    body = re.sub(r'(全570記事) · '+DATE, r'\1',body)
    return body

def transform(source, day):
    head, body = re.split(r'(?=<body\b)',source,maxsplit=1,flags=re.I)
    body = clean(body)
    y,m,d = day.year,day.month,day.day
    token = f'<span class="page-updated">更新日 <time datetime="{day.isoformat()}">{y}年{m}月{d}日</time></span>'
    if STAMP.search(body):
        body,n=STAMP.subn(token,body)
    else:
        sep='　｜　'
        body,n=re.subn(r'(?=</footer>)',sep+token,body)
    if n != 1:
        raise ValueError(f'expected exactly one update stamp, got {n}')
    return head+body

def paths():
    return sorted(p for p in ROOT.rglob('*.html') if not any(x.startswith('.') for x in p.relative_to(ROOT).parts))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--all',action='store_true',help='sitewide editorial change only')
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--date',type=date.fromisoformat,help='actual local update date; required for edits')
    ap.add_argument('files',nargs='*')
    a=ap.parse_args()
    if a.check:
        bad=[]
        for p in paths():
            s=p.read_text(encoding='utf8')
            dates=STAMP.findall(s)
            match=WORK.search(s)
            if len(dates)!=1 or match:
                bad.append((str(p.relative_to(ROOT)),dates,match.group() if match else None));continue
            if transform(s,date.fromisoformat(dates[0]))!=s:
                bad.append((str(p.relative_to(ROOT)),dates,'cleanup is not idempotent'))
        for row in bad:print(*row,sep=' | ')
        print(f'{len(paths())} pages checked; {len(bad)} differences')
        return int(bool(bad))
    if not a.date or (not a.all and not a.files) or (a.all and a.files):
        ap.error('use --date with specific HTML paths, or with --all for a sitewide change')
    tracked=paths()
    targeted=tracked if a.all else [(ROOT/p).resolve() for p in a.files]
    if set(targeted)-set(tracked):
        ap.error('only existing public HTML paths can be edited')
    changed=0
    for p in targeted:
        s=p.read_text(encoding='utf8')
        new=transform(s,a.date)
        if s!=new:
            p.write_text(new,encoding='utf8')
            changed+=1
    print(f'{changed} pages updated')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
