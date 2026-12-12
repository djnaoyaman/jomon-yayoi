# ローンチパック v2 公開チェック記録

2026年12月12日。対象は [縄文・弥生の教科書 MINA](https://djnaoyaman.github.io/jomon-yayoi/)。
基準は2026年12月4日版「Launch Package v2」の30項目です。

## 初回公開の範囲

既存570記事の本文とルビ、記事URL、縦2対3の表紙5種類、フッターを維持し、公開設定と操作導線を整備しました。既存584HTMLの本文テキストは変更0件です。追加挿絵と自動制作は停止中です。

- HTML 586ページ。記事570、カテゴリ一覧10、遺跡位置索引1、トップ1、検索1、旧版一覧1、使い方案内1、404ページ1。
- インデックス対象582ページ。検索、旧版一覧、使い方案内、404の4ページはnoindex。
- 個別共有カード586枚。1200×630px、PNG。タイトルとカテゴリに対応した組版で、記事の新規挿絵ではありません。
- 既存の埋め込み画像44件は元のバイト列を保持して外出し。寸法と可変高さを設定しました。
- 初回公開後の15時50分の静的検査で内部参照11,547件、ページ内参照2,211件、固有アセット650件を確認。エラー0・注意0、重複title・description・canonical・og:url・og:imageは0件。後続の変更・検査は別記録に分けます。

## 公開・検証の記録

初回公開コミット `83f5c7c90e7dfe4187fecafb67af9b9669ec83ac` のGitHub Pages配信が成功しました（[run 48941961561](https://github.com/djnaoyaman/jomon-yayoi/actions/runs/48941961561)）。以下の全件HTTP監査はこの公開版に対する履歴です。

2026年12月12日15時38分22秒〜15時47分51秒（日本時間）の主監査は、正規HTML586、アセット646、存在しないURL1の計1,233URLが成功し、エラー0・注意0でした。HTTP 200が1,232件、期待どおりのHTTP 404が1件で、全応答のバイト列がローカルの検査対象と一致しました。

同日15時46分42秒〜15時46分53秒（日本時間）に表紙5枚を別途確認し、5件すべてでHTTPS 200、image/webp、1024×1536px、画像のデコード、バイト列一致を確認しました。01は主監査と重複するため、新たに確認したURLは02〜05の4件です。主監査と補完を合わせた確認済みURLは、重複を除いて1,237件です。

JS内の表紙パスも検査対象に加えた静的検査は、同日15時50分36秒（日本時間）に完了しました。全586HTML、固有アセット650件が対象で、エラー0・注意0です。主監査の記録は1,233件のまま保持し、表紙の補完記録と区別しています。

PC Chrome（1363×936）でトップ、記事検索、遺跡記事、旧URLからの特集記事、404からの復帰を確認しました。トップのヘッダー内ロゴ画像は0、表紙は1024×1536から440×660で表示し、切り替えも動作。検索「三内丸山」は5件を返し、記事へ移動できました。各確認ページで横方向のはみ出しはありません。

初回のリンクコピー検査では成功通知まで確認しました。今回の追加検査では、公開検索ページでコピー後にブラウザの貼り付け操作を行い、正規URLが入力欄へ貼り付けられることまで確認しました。これはPC Chrome内の確認で、ネイティブのWeb Shareとスマホ実機は未確認です。

### UI修正の公開と追加確認

UI修正コミット `0900c062c87a28c30d6aaa44935c101f5859cbdc`、tree `12bbcce0b50775b8fadcbd6fbfffacb0477b0ccf` のPages配信が成功しました（[run 48951029049](https://github.com/djnaoyaman/jomon-yayoi/actions/runs/48951029049)）。詳しい観測と未確認範囲は [launch-followup-audit.json](launch-followup-audit.json) に記録しています。

- 遺跡位置索引で北海道を選ぶと17件中6行・6ピンになり、垣ノ島の選択で黒い半径8のピンと `aria-pressed="true"` を確認。青森県へ変えると8件になって選択が解除され、クリアで17件に戻りました。Enterキーによる大平山元の選択も確認しました。1363×936のPCブラウザで横方向のはみ出しはありません。
- 画像なしの見出し領域は、子要素が1つのときだけ既存グリッドの全列に広げました。静的な適用対象は512ページで、画像あり44ページは対象外です。`sites/1632-001.html` は閲覧時749×252のブラウザ領域で、heroと本文が同じ686px幅、子要素1つ、横方向のはみ出しなしでした。遺跡位置索引の子要素2つのheroは既存の2列を維持し、画像の自然寸法は337×330pxでした。
- ブラウザの拡大ショートカットではCSS viewportが変わらなかったため、狭幅検査には算入していません。上記はPCブラウザでの観測で、スマホ・タブレット実機の縦横検査は未完です。

### 計測コードの準備

`tools/launch-config.json` の `ga4_measurement_id` は `null` のままです。全586HTMLに同一オリジンの `assets/analytics.js` を1回ずつ読み込む準備を行い、無効設定ではGoogleタグを生成せず、Googleへの通信も行わない構成にしました。この準備をGoogle側の設定完了・計測開始・受信確認とは扱いません。

実際の専用測定IDを設定した場合だけ初期 `page_view` を1回送る構成です。`share` と `copy_link` は操作成功時のみ、`site_search` は検索場所と表示件数のみを記録します。検索語は送信せず、400msの待機、IMEの未確定入力と同じ条件の重複除外を行います。キャンセル、失敗、手動コピー欄の表示は成功イベントに含めません。Google Signalsと広告パーソナライズは無効です。

ネットワークを使わない意味検証では、初期化の重複防止、無効時の無通信、成功イベントの条件、検索結果件数と入力除外を確認しました。実リポジトリで生成・CSP更新後の再生成確認は差分0でした。17時17分40秒〜42秒（日本時間）の静的検査は586HTML、570記事、index対象582URL、内部参照12,134件、ページ内参照2,211件、共有カード586枚、固有アセット652件で、エラー0・注意0です。UI修正版からのHTML変更586件はhead内だけで、本文変更0件でした。

計測準備コミット `55e4b2240c721fb527ee5935fcc1c91b479aa3d7` の[Pages run 48951794130](https://github.com/djnaoyaman/jomon-yayoi/actions/runs/48951794130) は成功しました。17時22分52秒〜17時23分07秒（日本時間）の[追加HTTP確認](launch-followup-http-audit.json)で、代表ページ・変更資源・sitemap・独自404の13URLすべてが期待するHTTP応答を返し、ローカルのバイト列と一致しました。全URLの再巡回ではありません。実際のGA4受信は未確認です。

公開後のPC Chrome（1363×936）では「三内丸山」の検索結果5件、リンクコピー後の貼り付け、表紙5種類の切り替えを確認しました。表紙は5枚とも440×660px、元画像1024×1536px、ヘッダーロゴ画像0、横はみ出しなし。計測scriptは1件でID属性なし、Googleの外部scriptは0件でした。

| 項目 | 証拠 |
|---|---|
| 変更前の公開コミット | `868f09d566d8d5359a66fda4a9e5bf5ad4e6ea17` |
| URLと検索掲載方針 | [launch-url-inventory.json](launch-url-inventory.json) |
| 静的検査 | [launch-static-audit.json](launch-static-audit.json) / [読みやすい版](launch-static-audit.md) |
| 本番の主監査・1,233URL | [launch-live-audit.json](launch-live-audit.json) / [読みやすい版](launch-live-audit.md) |
| 表紙5枚の補完・追加4URL | [launch-cover-http-audit.json](launch-cover-http-audit.json) |
| Google側の設定・取得・登録の確認 | [launch-google-audit.json](launch-google-audit.json) |
| 実ブラウザの観測 | [launch-browser-audit.json](launch-browser-audit.json) |
| UI修正・計測準備・追加確認 | [launch-followup-audit.json](launch-followup-audit.json) |
| 共有カード実寸・ハッシュ | [launch-card-manifest.json](launch-card-manifest.json) |
| 既存画像の同一性 | [launch-image-extraction.json](launch-image-extraction.json) |
| アイコン仕様・来歴 | [assets/icons/README.md](../assets/icons/README.md) |

## 30項目の実施状況

「実装・静的確認」と「本番・実機・外部サービスでの確認」を分けます。未実施の検査を合格扱いにしません。

| No. | 項目 | 実施内容と判定範囲 |
|---|---|---|
| 1 | URL台帳・固有メタデータ | 全586ページを台帳化。title、description、canonical、H1が一致。各指定1件、重複0。生HTMLに設定。 |
| 2 | 検索対象・旧URL | 582ページをindex、4ページをnoindex。旧ハッシュ転送101件を維持し、Object継承プロパティへの誤転送を修正。 |
| 3 | sitemap | 正規・index対象582URLのみ。台帳と集合一致、noindex・ハッシュ・404・重複0。未確認のlastmodを追加しない。本番HTTPS 200、application/xml、ローカルとのバイト列一致を確認済み。Search Consoleへの送信は受理されたが、Google側は読み込みエラー・検出0件で、取得成功は未確認。 |
| 4 | JSON-LD | トップ、Article、CollectionPage、SearchResultsPage、案内ページを分け、本文の見出し・URL・画像と一致。架空の日付や専門家情報は追加しない。 |
| 5 | LLMO | llms.txtに正規URL群、出典確認の方針、公開範囲、編集上の留意点を記載。全文複製のllms-full.txtは不要と判断。 |
| 6 | SEM準備 | 3特集の着地先URL、ページ固有の説明、共有情報を整備。広告出稿・有料契約は行わない。コンバージョン計測はGA4設定後。 |
| 7 | OGP・Xカード | 生HTMLに1組。タイトル、説明、URL、画像、alt、実寸を一致。 |
| 8 | 固有の共有カード | 586枚のファイルハッシュがすべて異なる。各本文の題を示す組版。別記事でトップカードを流用しない。 |
| 9 | 画像配信・権利 | カード586枚すべてで本番HTTPS 200、image/png、1200×630px、ローカルとのバイト列一致を確認。カードはサイトの題・カテゴリの自作組版。Noto CJK利用。表紙5枚のWebP配信も別記録で確認済み。 |
| 10 | 小さいカードでの判読 | 白地・黒文字・ピンクの見出し、最大3行。余白内の描画を機械確認し、代表カードを目視。SNSアプリ内の切り抜きは未確認。 |
| 11 | 共有・コピー・旧リンク | PC Chromeでコピー後の正規URL貼り付けまで確認。正規URLからqueryとhashを除いて共有。Clipboard拒否時は手動コピー欄。101旧リンクの転送先は実在。LinkedIn Post Inspectorへ公開トップURLを入力してInspectしたところログイン画面へ遷移。代表SNS実プレビュー・再取得は未確認、外部投稿なし。 |
| 12 | favicon | SVG、ICO16/32/48、PNG16/32を整備。 |
| 13 | Apple Touch Icon | 不透明RGB180×180、角丸を画像に焼き込まず設定。 |
| 14 | Android・maskable | 192/512、maskable512。絵柄の最大半径182.55pxで安全領域204.8px以内。 |
| 15 | Safari固定タブ | 単色のベクターマスクを設定。 |
| 16 | manifest | 表示名、説明、言語、standalone、色、scope/start_url/idをプロジェクト配下に統一。オフライン対応は実装していない。 |
| 17 | ホーム画面案内 | [使い方](../about/use.html)を追加。Apple/Google公式案内へのリンク付き。 |
| 18 | 画面幅・縦横 | 表紙の2対3比率と画像の自動高さを維持。画像なしheroの1子要素だけ全列に広げ、512ページに適用。PC実ブラウザで位置索引の絞り込み・選択と画像なし記事の同幅表示も確認。スマホ・タブレット実機の縦横操作は未確認。 |
| 19 | セーフエリア・操作 | viewport-fit、safe-area、44pxの主要操作領域、本文スキップとフォーカス表示を整備。 |
| 20 | 読み上げ・色・動き | ボタンの読み上げ名、通知用status、選択可能なURL、フォーカス復帰、reduced-motionを実装。全画面の実支援技術検査は未実施。 |
| 21 | ページ上部へ | フッター付近のリンク。既存の上部リンクがあるページでは追加せず重複回避。 |
| 22 | 操作バーの余白 | 共有操作はフッター前の小型列。固定バーを増やさず、空通知欄は非表示。 |
| 23 | 本物の404 | 実在しないURLで本番HTTP 404を確認。独自404.htmlとのバイト列一致、noindex、トップ・記事検索への復帰リンクも確認済み。 |
| 24 | 速度・画像 | 表紙WebPを維持。カード全586枚で約9.8MB、1枚最大約30KB。既存44画像をバイト同一で外出し、寸法属性で領域確保。実ユーザーのCore Web Vitalsは未測定。 |
| 25 | 日本語・内容・統一感 | 既存本文テキストは変更0。新規案内とメタデータを日本語で整備。厳密な原報告・史実の全件照合は別の継続課題。 |
| 26 | YouTube Premium | 音楽サイトではないため対象外。 |
| 27 | GA4 | 既存のGitHub共通プロパティを読取専用接続で確認済み。ユーザー指定に従い、そこへ本サイトのWebストリームを追加する。新規プロパティは作らない。対象の管理画面でも設定カードが表示されず、`property/usersettings` はstatus 0 / Unknown Error。既存対象ストリームの有無、新ストリーム・測定ID、タグの有効化、実受信は未確認。計測コードはnull設定で準備。 |
| 28 | 安全性 | 最終HTMLに対応するscript SHA256付きCSP、same-origin資源、object/base制限、referrer設定を追加。計測IDがnullの現在はGoogleタグ0・Googleへの通信なし。実ID設定時のみ必要なCSPを生成する準備を追加。新規タブリンクなし。 |
| 29 | 本番巡回・外部確認 | 初回公開版は主監査と表紙補完によるユニーク1,237URLを確認。UI修正版のPages配信と代表画面の操作を別途確認。Search Consoleは所有権・送信・登録リクエスト受理済みだが、今回の再読込でもsitemap取得エラー・検出0、トップ未登録。SNS実プレビュー・スマホ実機も未確認。 |
| 30 | 根拠・継続検査 | 日時、件数、重複、例外、未確認をJSON/Markdownに保存。生成・検査コマンドをREADMEに記載。 |

## 検索・ホストの設定

GitHub Pagesのプロジェクト配下は `/jomon-yayoi/` です。プロジェクト内のrobots.txtはホスト直下のrobots.txtを置き換えないため、検索除外は各HTMLのrobotsメタで指定します。ホスト直下の現行robots.txtは `/MINERALion/` のみをクロール除外しており、本サイトのクロールは禁止していません。

ホスト直下のrobots.txtに本サイトのsitemap案内1行を追加し、公開HTTP 200と配信内容を確認しました（[設定コミット d3bfd61](https://github.com/djnaoyaman/djnaoyaman.github.io/commit/d3bfd61b9c19c32acf85bd1015e0c51a41c71e51)）。他サイトの行とクロール制限は保持しています。Search Consoleでの取得成功と実際のインデックス登録は、ファイル配信の成功だけでは確認できません。

静的ホスティングのためCSPはmeta形式です。HTTPヘッダー限定のframe-ancestors、レポート専用CSP等の実装済みとは扱いません。JavaScriptを変更したら、必ず `finalize_launch.py` でハッシュを再計算します。

## Google側の設定と確認結果

初回の2026年12月12日16時29分52秒（日本時間）の記録と同日の再確認は [launch-google-audit.json](launch-google-audit.json) を参照。Googleへのログインは成功しました。所有権、送信受付、Googleによる取得、実際の検索登録は、それぞれ別の段階として記録します。

| 段階 | 確認結果 |
|---|---|
| 専用Search Consoleプロパティ | `https://djnaoyaman.github.io/jomon-yayoi/` のURLプレフィックスを新規作成済み。 |
| 所有権 | 親プロパティにより自動確認。「所有権を自動確認しました」を確認済み。 |
| サイトマップ送信 | `sitemap.xml` を1回送信し、「サイトマップを送信しました」と受理された。 |
| Googleによるサイトマップ取得 | 今回の再確認でページを1回再読込しても「サイトマップを読み込めませんでした」。最終読込表示は2026/12/12、検出ページ0件。取得成功は未確認で、原因は未特定。サイトマップの再送はしていない。 |
| トップのURL検査 | 今回も「URL が Google に登録されていません」「URL が Google に認識されていません」と表示された。 |
| トップの公開URLテスト | 開始後にサマリー画面へ移り、テスト結果を取得できなかった。成功・失敗のいずれとも判定しない。 |
| トップの登録リクエスト | 1回だけ送信。「インデックス登録をリクエスト済み」「URL を優先クロール キューに追加しました。」を確認し、受付は完了。 |
| 実際のインデックス登録 | 先のリクエスト1回の受理を保持し、追加リクエストは行っていない。最新のトップ検査は未登録。サイト全体の検出・登録状況も引き続き確認が必要。 |

公開側は同日16時25分21秒（日本時間）の通常HTTP取得で再確認しました。sitemapは200、application/xml、正規582URL、重複0で、前回監査と同じバイト列でした。ホストrobotsにも本サイトの拒否規則はなく、具体的な公開側の欠陥は確認されていません。この通常HTTPの結果と、Googleによる取得結果は別々に扱います。Google側の読み込みエラーの原因は未特定です。

### GA4の状態

ユーザーの指示は、既存プロパティへのWebストリーム追加です。Windsorの読取専用GA4接続で既存のGitHub共通プロパティを確認しました。新しいGA4プロパティは作成しません。

初回は正規起点を新しいタブで1回開いても内部エラーでした。今回、確認した既存プロパティの正しい管理画面を開きましたが、管理カードが表示されず、`property/usersettings` の取得はstatus 0 / Unknown Errorでした。原因は未特定で、権限不足やGoogle側の障害と断定しません。読取専用接続では設定を作成できません。

管理画面を読み取れないため、本サイト用の既存ストリームの有無は未確認です。新しいストリームと測定IDは作成できておらず、Googleタグの有効化とイベント受信も未完了です。管理画面を利用できる状態で対象ストリームを確認し、未作成の場合だけ追加します。

| 設定対象 | 用意した内容 |
|---|---|
| GA4プロパティ | 既存のGitHub共通プロパティを使用。新規作成しない。 |
| サイト名・ストリーム名 | 縄文・弥生の教科書 MINA |
| ウェブストリームURL | https://djnaoyaman.github.io/jomon-yayoi/ |
| 既存プロパティのタイムゾーン・通貨 | 今回のストリーム追加で変更しない。 |
| 作成済みSearch Consoleプロパティ | URLプレフィックス https://djnaoyaman.github.io/jomon-yayoi/ |
| 送信済みサイトマップ | https://djnaoyaman.github.io/jomon-yayoi/sitemap.xml |

GA4は実際に発行された本サイト用測定IDを設定ファイルへ入れ、生成器でタグ設定とCSPを更新したうえで、タグの配信とイベント受信を別々に確認します。現時点ではnullを維持します。Search Consoleは作成済みの専用プロパティで、サイトマップの取得状態とトップの登録結果を確認します。アカウントメール、GA4のアカウント・プロパティの数値ID、他サイトの測定ID、認証情報は公開記録へ含めません。

## 維持する方針

記事数570と位置索引17件を混同しないこと。公開の実用性と、全史実・全出典の厳密な合格を区別すること。追加挿絵・自動制作・自動報告を再開しないこと。

参考資料

- [Google — robots.txtの設置場所](https://developers.google.com/crawling/docs/robots-txt/create-robots-txt)
- [MDN — Content Security Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP)
- [Apple — iPhoneのSafariでホーム画面に追加](https://support.apple.com/ja-jp/guide/iphone/iph42ab2f3a7/ios)
- [Google — Chromeでウェブサイトのショートカットを作成](https://support.google.com/chrome/answer/15085120?co=GENIE.Platform%3DAndroid&hl=ja)

- [Google — GA4のプロパティとデータストリーム](https://support.google.com/analytics/answer/9304153?hl=ja)
- [Google — Search Consoleのプロパティ追加](https://support.google.com/webmasters/answer/34592?hl=ja)
