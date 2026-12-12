# ローンチパック v2 公開チェック記録

2026年12月12日。対象は [縄文・弥生の教科書 MINA](https://djnaoyaman.github.io/jomon-yayoi/)。
基準は2026年12月4日版「Launch Package v2」の30項目です。

## 今回の範囲

既存570記事の本文とルビ、記事URL、縦2対3の表紙5種類、フッターを維持し、公開設定と操作導線を整備しました。既存584HTMLの本文テキストは変更0件です。追加挿絵と自動制作は停止中です。

- HTML 586ページ。記事570、カテゴリ一覧10、遺跡位置索引1、トップ1、検索1、旧版一覧1、使い方案内1、404ページ1。
- インデックス対象582ページ。検索、旧版一覧、使い方案内、404の4ページはnoindex。
- 個別共有カード586枚。1200×630px、PNG。タイトルとカテゴリに対応した組版で、記事の新規挿絵ではありません。
- 既存の埋め込み画像44件は元のバイト列を保持して外出し。寸法と可変高さを設定しました。
- ローカル検査で内部参照11,542件、ページ内参照2,211件を確認。エラー0、重複title・description・canonical・og:url・og:imageは0件。

## 公開・検証の記録

公開前の静的検査は完了。本番の配信検査と実ブラウザ確認は公開後に記録します。

| 項目 | 証拠 |
|---|---|
| 変更前の公開コミット | `868f09d566d8d5359a66fda4a9e5bf5ad4e6ea17` |
| URLと検索掲載方針 | [launch-url-inventory.json](launch-url-inventory.json) |
| 静的検査 | [launch-static-audit.json](launch-static-audit.json) / [読みやすい版](launch-static-audit.md) |
| 共有カード実寸・ハッシュ | [launch-card-manifest.json](launch-card-manifest.json) |
| 既存画像の同一性 | [launch-image-extraction.json](launch-image-extraction.json) |
| アイコン仕様・来歴 | [assets/icons/README.md](../assets/icons/README.md) |

## 30項目の実施状況

「実装・静的確認」と「本番・実機・外部サービスでの確認」を分けます。未実施の検査を合格扱いにしません。

| No. | 項目 | 実施内容と判定範囲 |
|---|---|---|
| 1 | URL台帳・固有メタデータ | 全586ページを台帳化。title、description、canonical、H1が一致。各指定1件、重複0。生HTMLに設定。 |
| 2 | 検索対象・旧URL | 582ページをindex、4ページをnoindex。旧ハッシュ転送101件を維持し、Object継承プロパティへの誤転送を修正。 |
| 3 | sitemap | 正規・index対象582URLのみ。台帳と集合一致、noindex・ハッシュ・404・重複0。未確認のlastmodを追加しない。本番HTTP確認は公開後。 |
| 4 | JSON-LD | トップ、Article、CollectionPage、SearchResultsPage、案内ページを分け、本文の見出し・URL・画像と一致。架空の日付や専門家情報は追加しない。 |
| 5 | LLMO | llms.txtに正規URL群、出典確認の方針、公開範囲、編集上の留意点を記載。全文複製のllms-full.txtは不要と判断。 |
| 6 | SEM準備 | 3特集の着地先URL、ページ固有の説明、共有情報を整備。広告出稿・有料契約は行わない。コンバージョン計測はGA4設定後。 |
| 7 | OGP・Xカード | 生HTMLに1組。タイトル、説明、URL、画像、alt、実寸を一致。 |
| 8 | 固有の共有カード | 586枚のファイルハッシュがすべて異なる。各本文の題を示す組版。別記事でトップカードを流用しない。 |
| 9 | 画像配信・権利 | 公開HTTPS URLとPNG1200×630を指定。カードはサイトの題・カテゴリの自作組版。Noto CJK利用。実寸と容量検査済み、本番MIME/200は公開後。 |
| 10 | 小さいカードでの判読 | 白地・黒文字・ピンクの見出し、最大3行。余白内の描画を機械確認し、代表カードを目視。SNSアプリ内の切り抜きは未確認。 |
| 11 | 共有・コピー・旧リンク | 正規URLからqueryとhashを除いて共有。Clipboard拒否時は手動コピー欄。101旧リンクの転送先は実在。代表SNS実プレビュー・再取得は未確認。 |
| 12 | favicon | SVG、ICO16/32/48、PNG16/32を整備。 |
| 13 | Apple Touch Icon | 不透明RGB180×180、角丸を画像に焼き込まず設定。 |
| 14 | Android・maskable | 192/512、maskable512。絵柄の最大半径182.55pxで安全領域204.8px以内。 |
| 15 | Safari固定タブ | 単色のベクターマスクを設定。 |
| 16 | manifest | 表示名、説明、言語、standalone、色、scope/start_url/idをプロジェクト配下に統一。オフライン対応は実装していない。 |
| 17 | ホーム画面案内 | [使い方](../about/use.html)を追加。Apple/Google公式案内へのリンク付き。 |
| 18 | 画面幅・縦横 | 表紙の自然な2対3比率、可変幅、画像の自動高さを維持。スマホ・タブレット実機と縦横操作は未確認。PC実ブラウザは公開後。 |
| 19 | セーフエリア・操作 | viewport-fit、safe-area、44pxの主要操作領域、本文スキップとフォーカス表示を整備。 |
| 20 | 読み上げ・色・動き | ボタンの読み上げ名、通知用status、選択可能なURL、フォーカス復帰、reduced-motionを実装。全画面の実支援技術検査は未実施。 |
| 21 | ページ上部へ | フッター付近のリンク。既存の上部リンクがあるページでは追加せず重複回避。 |
| 22 | 操作バーの余白 | 共有操作はフッター前の小型列。固定バーを増やさず、空通知欄は非表示。 |
| 23 | 本物の404 | GitHub Pages用404.htmlを追加。noindex、アイコン、トップ・記事検索への絶対リンク付き。実在しないURLのHTTP404は公開後確認。 |
| 24 | 速度・画像 | 表紙WebPを維持。カード全586枚で約9.8MB、1枚最大約30KB。既存44画像をバイト同一で外出し、寸法属性で領域確保。実ユーザーのCore Web Vitalsは未測定。 |
| 25 | 日本語・内容・統一感 | 既存本文テキストは変更0。新規案内とメタデータを日本語で整備。厳密な原報告・史実の全件照合は別の継続課題。 |
| 26 | YouTube Premium | 音楽サイトではないため対象外。 |
| 27 | GA4 | ユーザー確認で専用測定IDは未作成。現時点ではタグ未設定、受信未確認。専用ストリーム設定後に別途判定。 |
| 28 | 安全性 | 最終HTMLに対応するscript SHA256付きCSP、same-origin資源、object/base制限、referrer設定を追加。外部への自動送信なし。新規タブリンクなし。 |
| 29 | 本番巡回・外部確認 | 公開後に全URLとアセットを機械巡回する。SNS実プレビュー、Search Consoleの取得、実際の登録はそれぞれ未確認。 |
| 30 | 根拠・継続検査 | 日時、件数、重複、例外、未確認をJSON/Markdownに保存。生成・検査コマンドをREADMEに記載。 |

## 検索・ホストの設定

GitHub Pagesのプロジェクト配下は `/jomon-yayoi/` です。プロジェクト内のrobots.txtはホスト直下のrobots.txtを置き換えないため、検索除外は各HTMLのrobotsメタで指定します。ホスト直下の現行robots.txtは `/MINERALion/` のみをクロール除外しており、本サイトのクロールは禁止していません。

本サイトのsitemapをホスト直下から案内する設定は、本番サイトマップ配信後に記録します。Search Consoleでの取得成功と実際のインデックス登録は、ファイル配信の成功だけでは確認できません。

静的ホスティングのためCSPはmeta形式です。HTTPヘッダー限定のframe-ancestors、レポート専用CSP等の実装済みとは扱いません。JavaScriptを変更したら、必ず `finalize_launch.py` でハッシュを再計算します。

## 維持する方針

記事数570と位置索引17件を混同しないこと。公開の実用性と、全史実・全出典の厳密な合格を区別すること。追加挿絵・自動制作・自動報告を再開しないこと。

参考資料

- [Google — robots.txtの設置場所](https://developers.google.com/crawling/docs/robots-txt/create-robots-txt)
- [MDN — Content Security Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP)
- [Apple — iPhoneのSafariでホーム画面に追加](https://support.apple.com/ja-jp/guide/iphone/iph42ab2f3a7/ios)
- [Google — Chromeでウェブサイトのショートカットを作成](https://support.google.com/chrome/answer/15085120?co=GENIE.Platform%3DAndroid&hl=ja)
