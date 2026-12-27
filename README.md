# 縄文・弥生の教科書 MINA

[公開サイト](https://djnaoyaman.github.io/jomon-yayoi/) · [全記事検索](https://djnaoyaman.github.io/jomon-yayoi/library.html) · [使い方](https://djnaoyaman.github.io/jomon-yayoi/about/use.html)

縄文・弥生の570記事を公開する編集プロジェクト。史実、定説、学説、仮説、編集者の考察を分けて読み進めます。全件の原報告照合が完了した専門事典としての合格判定とは区別しています。

## 現在の公開仕様

- 白地、黒、ピンクの組版。五枚の横長の表紙をめくると、問いと二つの読み先が一緒に切り替わります。縦版は「縦の表紙を見る」から開けます。
- トップの検索と総目次は `library.html` の記事索引につながります。読みの別名は同ページの `readings` で管理します。
- しおりは第一・第二特集がブラウザ内、第三特集がタブ内で有効です。章の順番や題名を変更した際は `assets/home-covers.js` の章番号と題名も点検します。三章コースの `#via-*` は連載のしおりを変更しないために残します。
- 画像・図の公開前に [MINAのビジュアル基準](docs/VISUAL_BRAND.md) と `python3 tools/check_visual_brand.py` を確認する。
- 570記事と図鑑・通史の索引を、独立した固定URLで公開。
- ページごとの検索情報、構造化データ、固有の横長共有カード。本文のみの変更では共有カードの再描画は不要です。見出しやURLを変えた場合は共有カードも点検します。

トップの共有画像は表紙02「遮光器土偶」。
- ホーム画面アイコン、共有・URLコピー、検索・復帰導線。
- 記事共通ヘッダーは既存の土偶マークとサイト名。ロゴから教科書トップ、MINAから[編集元のサイト](https://djnaoyaman.github.io/)へ移動できます。
- フッターは `Since 1989 ©️ MINA`。全ページからMINAへリンクします。

ローンチパックの実施状況と未確認事項は [公開チェック記録](docs/LAUNCH_PACKAGE.md)、制作状態は [STATE.json](docs/STATE.json)、引き継ぎは [NEXT.md](docs/NEXT.md) を参照してください。追加挿絵は2026年12月12日の指示で制作・公開を再開しました。仕様と更新手順は [ヘッダー画像の制作記録](docs/HEADER_IMAGES.md) にまとめています。以前の自動制作タスクは停止を維持しています。

## 編集の方針

新規執筆と既刊の推敲では、[文章編集指針](docs/EDITORIAL.md) を使用します。各分野の書き方、史料の扱い、本文の例と最終校正の手順を収録しています。記事を直すときは、対象記事とその前後を続けて読みます。

文字を残さなかった人々に近づく入口として、物の形、手ざわり、場面を想像できる問いを置く。編者や読者が感じたことは、その人の見方として書く。記録に残すときは、好きな説に都合のよい資料だけを選ばない。観察できる痕跡、研究者の解釈、編者の想像を区別し、わからないことはそのままにする。後から読む人が出典に戻り、別の見方を試せるようにする。詳しくは[編者MINA「感じること、残すこと」](about/editor.html#mina-history)。

## 更新時の手順

Python 3、Pillow、日本語Noto CJKフォントを使用します。既存記事URLを維持し、本文の変更と公開メタデータの変更を区別します。

初稿・制作日・進捗メモは公開ページに記載しません。出典、資料の刊行日・会期、確認範囲など、読者が根拠を判断するための情報は残します。変更したページだけを指定して、実際の日本時間の更新日をフッターへ反映します。

```sh
python3 tools/update_public_dates.py --date YYYY-MM-DD path/to/changed-page.html
python3 tools/update_public_dates.py --check
python3 tools/review_prose.py --show
python3 tools/check_ruby_duplicates.py
```

`--all` は全ページを編集したリリースに限ります。画像や別ページを更新しただけで、対象外のページの日付は進めません。

```sh
python3 tools/prepare_brand_links.py
python3 tools/prepare_launch.py
python3 tools/build_social_cards.py
python3 tools/finalize_launch.py
python3 tools/prepare_launch.py --check
python3 tools/check_image_seo.py
python3 tools/check_launch.py
```

`prepare_launch.py` はHTMLのheadとURL台帳を整えます。共有カードは同じ台帳から生成します。`finalize_launch.py` は既存画像のバイトを変えずに外出しし、寸法、CSP、sitemap、llms.txtを整えます。本文の史実やルビは変更しません。公開後に次を実行し、配信結果を保存します。

```sh
python3 tools/check_launch.py --live
```

本番巡回の並列数は標準6です。必要に応じて `--workers 12` まで指定できます。HTTPの失敗は1回だけ再試行します。

本文のみの変更では共有カードの再描画は不要です。見出しやURLを変えた場合は共有カードも点検します。

トップの共有画像 `assets/social/home-cover-02.png` は完成画像として保持し、通常のカード生成では上書きしません。画像を更新した際は `python3 tools/build_social_cards.py --home-only` でトップの台帳だけを更新できます。

ホーム画面用アイコンの再生成は `python3 tools/build_icons.py`。元マークの来歴は [アイコン仕様](assets/icons/README.md) を参照してください。

## 検索・計測の扱い

トップの正規URLは `/jomon-yayoi/`。記事は既存の `.html` URLを維持し、旧ハッシュURLの移行導線も残しています。検索画面、旧版一覧、使い方案内、404は検索対象から外します。

GitHub Pagesのプロジェクト配下の `robots.txt` は、ホスト直下の設定を置き換えません。各ページのrobotsメタと、正規URLのみを掲載するsitemapを併用します。専用GA4測定IDとSearch Consoleの確認結果は公開チェック記録に明記し、未確認の受信・登録を完了扱いにしません。

公開日を推定せず、本文に表示した更新日を `dateModified` とサイトマップの `lastmod` に再利用します。記事の導入にある「出典・調査資料へ」リンクはJavaScriptなしでも利用でき、表示中の出典リンクは構造化データにも反映します。確認範囲が書誌・探索だけのリンクは本文の出典欄に残し、citationには含めません。`llms.txt` は分野別の補助索引です。検索エンジンへの登録や生成AIでの掲載を保証するものではありません。

### GA4の有効化

既存のGitHub用GA4プロパティに、本サイトのウェブストリームを追加します。ストリーム名は「縄文・弥生の教科書 MINA」、URLは `https://djnaoyaman.github.io/jomon-yayoi/`。新しいプロパティは作成しません。

設定元は `tools/launch-config.json` の `ga4_measurement_id` です。現在は `null` のため計測は無効で、Googleタグを読み込みません。ストリームで実際に発行された測定IDを設定し、次の順に再生成します。共通の計測scriptを各HTMLへ1回だけ設定し、CSPも設定値に合わせます。

```sh
python3 tools/prepare_launch.py
python3 tools/finalize_launch.py
python3 tools/prepare_launch.py --check
python3 tools/check_launch.py
```

有効時のイベントは初回の `page_view`、共有完了の `share`、コピー成功の `copy_link`、検索場所と結果件数だけの `site_search` です。検索語は送信しません。共有キャンセルや手動コピー欄の表示は成功に含めません。広告パーソナライズとGoogle Signalsはタグ側で無効にします。

有効化時には利用案内へアクセス解析の説明を追加し、公開HTMLの測定ID・重複・CSPを確認したうえで、本サイトのストリームに絞ったGA4のリアルタイム受信を確認します。既存プロパティ内の別サイトの受信を、本サイトの確認結果に数えません。静的検査やイベントの送信キューへの追加だけでは、受信確認は完了しません。

Since 1989 ©️ MINA

### 歴史用語と検索メタデータ

読者向けのH1と本文を自然に保つ一方、検索用タイトル・説明文・構造化データ・索引を別に管理します。
`data/seo-topic-overrides.json` は現行本文に根拠のある歴史用語と個別メタデータの台帳です。
人名・地名・史料名・用語の削除や追加の際は台帳も校閲し、無関係な語・根拠のない別名や断定を加えないでください。
`tools/prepare_launch.py` と `tools/finalize_launch.py` に組み込んでいるため、通常の公開前生成で引き継がれます。

既存HTMLのメタデータだけを更新する場合は以下を使用します。記事の本文、H1、引用、画像、更新日は変更しません。

```sh
python3 tools/apply_seo_topics.py
python3 tools/prepare_launch.py --check
python3 tools/apply_seo_topics.py --check
python3 tools/check_seo_topics.py --compare-ref HEAD
```

全570記事の推敲前後の比較を再現するには
`python3 tools/seo_history_audit.py --out /tmp/mina-seo-audit` を実行してください（対象2コミットを取得済みであること）。
用語抽出は既存用語集・人物・遺跡・博物館等の辞書に基づく候補抽出で、史実や用語の網羅性を自動で保証するものではありません。
GitHub Actions は台帳の用語と現行本文の対応、検索メタデータと索引の一貫性を検査します。
