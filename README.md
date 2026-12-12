# 縄文・弥生の教科書 MINA

[公開サイト](https://djnaoyaman.github.io/jomon-yayoi/) · [全記事検索](https://djnaoyaman.github.io/jomon-yayoi/library.html) · [使い方](https://djnaoyaman.github.io/jomon-yayoi/about/use.html)

縄文・弥生の570記事を公開する編集プロジェクト。史実、定説、学説、仮説、編集者の考察を分けて読み進めます。全件の原報告照合が完了した専門事典としての合格判定とは区別しています。

## 現在の公開仕様

- 白地、黒、ピンクの組版。縦2対3の表紙5種類を切り替え。
- 570記事と図鑑・通史の索引を、独立した固定URLで公開。
- ページごとの検索情報、構造化データ、固有の横長共有カード。
- ホーム画面アイコン、共有・URLコピー、検索・復帰導線。
- フッターは `Since 1989 ©️ MINA`。

ローンチパックの実施状況と未確認事項は [公開チェック記録](docs/LAUNCH_PACKAGE.md)、制作状態は [STATE.json](docs/STATE.json)、引き継ぎは [NEXT.md](docs/NEXT.md) を参照してください。自動制作・追加挿絵は停止中です。

## 更新時の手順

Python 3、Pillow、日本語Noto CJKフォントを使用します。既存記事URLを維持し、本文の変更と公開メタデータの変更を区別します。

```sh
python3 tools/prepare_launch.py
python3 tools/build_social_cards.py
python3 tools/finalize_launch.py
python3 tools/check_launch.py
```

`prepare_launch.py` はHTMLのheadとURL台帳を整えます。共有カードは同じ台帳から生成します。`finalize_launch.py` は既存画像のバイトを変えずに外出しし、寸法、CSP、sitemap、llms.txtを整えます。本文の史実やルビは変更しません。公開後に次を実行し、配信結果を保存します。

```sh
python3 tools/check_launch.py --live
```

本番巡回の並列数は標準6です。必要に応じて `--workers 12` まで指定できます。HTTPの失敗は1回だけ再試行します。

ホーム画面用アイコンの再生成は `python3 tools/build_icons.py`。元マークの来歴は [アイコン仕様](assets/icons/README.md) を参照してください。

## 検索・計測の扱い

トップの正規URLは `/jomon-yayoi/`。記事は既存の `.html` URLを維持し、旧ハッシュURLの移行導線も残しています。検索画面、旧版一覧、使い方案内、404は検索対象から外します。

GitHub Pagesのプロジェクト配下の `robots.txt` は、ホスト直下の設定を置き換えません。各ページのrobotsメタと、正規URLのみを掲載するsitemapを併用します。専用GA4測定IDとSearch Consoleの確認結果は公開チェック記録に明記し、未確認の受信・登録を完了扱いにしません。

Since 1989 ©️ MINA
