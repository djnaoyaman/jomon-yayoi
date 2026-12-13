# MINAの画像公開基準

画像は、読み手が本文のどこを見ればよいか分かることを優先する。検索のための語の羅列や、画風・実物を犠牲にした最適化はしない。

1. **見える内容を説明する。** 意味のある写真・挿絵に、そのページで着目する主題と形・位置などが伝わる短い日本語の `alt` を書く。写真・復元図・挿絵・書影を混同させない。既定の文や地名の羅列、`title` での重複は不要。すでに文字やリンク名で意味が分かるロゴ・装飾は `alt=""`。本文の意味を持つインラインSVGには `role="img"` と内容の分かる名前を付ける。
2. **画像と説明を近くに置く。** 意味のある絵は検索と代替表示が使える HTML の `img` と `src` で配信する。出典、作者・所蔵・権利表示、図の限界は確認できた内容をキャプションに置く。権利不明の素材を検索のために転載しない。新規ファイルは主題が伝わる名前にし、既存URLをSEOだけの理由で変えない。
3. **先に見える絵を遅らせない。** メイン画像は `loading="eager"`、読み始めを左右する1枚だけ `fetchpriority="high"`。後ろの画像は `loading="lazy"`、本文画像は `decoding="async"`。全画像に実寸比と合う幅・高さを設定。大きい画像は必要に応じて `srcset` と実際の表示幅に合う `sizes` を用意する。原寸や意図した画角は保持し、スマホ・PCで点検する。
4. **検索と共有の役割を分ける。** 正規・公開対象の記事と実際に掲載している画像を既存 `sitemap.xml` の画像欄に出す。ロゴ、装飾、非公開ページ、何種類もの縮小版は登録しない。既存ページ専用のOGP画像・カードの代替文と、本文画像の代替文は別々に校正する。
5. **公開前の検査を通す。** 画風と利用条件を確認し、オリジナル・配信用縮小版を視覚台帳に登録。画像変更時は下記2コマンドを実行する。通常のサイト出力時も画像用のサイトマップを生成し、既存のGitHub検査は別途、代替文・寸法・読み出し指定・画像行の欠落を検出する。自動検査の合格は文章と画像を目視で照合する代わりにはならない。

```sh
python3 tools/check_image_seo.py --sync-sitemap
python3 tools/check_visual_brand.py
```

参考：[Google画像検索の推奨事項](https://developers.google.com/search/docs/appearance/google-images)、[画像サイトマップ](https://developers.google.com/search/docs/crawling-indexing/sitemaps/image-sitemaps)、[W3Cの代替テキストの考え方](https://www.w3.org/WAI/tutorials/images/decision-tree/)、[先に表示する画像の読み込み](https://web.dev/articles/optimize-lcp)。
