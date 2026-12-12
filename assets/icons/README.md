# MINA アイコン

既存サイトの採用済み土偶マークを継承した、ブラウザ・ホーム画面用のアイコンです。

## 元データ

`mina-dogu-source.png` は、作業開始時の `apple-touch-icon.png` をバイト単位で保存した180 × 180pxの原本です。元SVGはリポジトリに存在しなかったため、既存の単色輪郭をPotraceでベジェ曲線へ変換しました。`mina-dogu.svg` とルートのSVGはビットマップ埋め込みを含みません。原本の形を維持する目的の変換で、新しいロゴデザインやイラストではありません。

## 配布用データ

| ファイル | 仕様 |
| --- | --- |
| `/favicon.svg` | 白地・マゼンタのベクターfavicon |
| `/favicon.ico` | 16 / 32 / 48px |
| `/favicon-32x32.png` | 32px・不透明RGB |
| `favicon-16x16.png` | 16px・不透明RGB |
| `/apple-touch-icon.png` | 180px・白背景・不透明RGB |
| `icon-192.png` | Android用192px・不透明RGB |
| `icon-512.png` | Android用512px・不透明RGB |
| `icon-maskable-512.png` | 512px・不透明RGB・外周の切り抜き用余白あり |
| `/safari-pinned-tab.svg` | 黒の単色マスク・背景透明 |

マゼンタは `#FF49C6`、背景は `#FFFFFF` です。maskable版は、重要なマーク全体が中心から半径40%の安全領域に入る大きさで配置しています。Apple Touch Icon自体に角丸加工はしていません。

ルートの `site.webmanifest` は、アプリの識別子・開始URL・スコープをすべて `/jomon-yayoi/` にそろえています。通常の192 / 512px画像とmaskable版をそれぞれの用途で指定しています。

## 再生成

```bash
python3 tools/build_icons.py
```

Python 3、Pillow、libpotrace、Inkscapeを使用します。原本を元にSVGを再生成し、ベクターからPNG・ICOを描画します。ページのHTMLはこのスクリプトでは更新しません。
