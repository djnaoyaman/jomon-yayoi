# 出土品イラスト制作記録 002〜010

## 共通条件

- 対象本文を読んだうえで、公式公開画像を参照し built-in image_gen により各1回生成した。再生成は全点0回。
- すべて1536×1024px、PNG、横3対2。原画をプロジェクトへコピーし、元出力は保持。
- 黒い木版・ペン描線、純白地、図像とは別のピンクの円。文字・落款・ロゴを焼き込まない。
- 画風参照は `assets/headers/venus-v1.png`。この別個体の身体形状を借用しないよう生成指示へ明記。
- 取得参考写真・図のファイルそのものはサイトへ転載しない。
- 出力は参照に基づくイラスト。007は2011年の復元品の外観を描く。全点とも実測図や写真ではなく、細部の線数・寸法・当時の製法の根拠には用いない。
- 目視判定はAI担当による資料との照合。専門家確認や実児童テストの完了を意味しない。
- 元資料の保管先は `/workspace/scratch/d6a427667dc9/header-references/`。
- 誤バナー `gassho-korekawa-official.jpg` は参照していない。

## object-002 仮面の女神

- 対象記事 `objects/object-002.html`
- 原画 `assets/headers/object-002-v1.png`
- 参照資料 [公式公開ページ](https://www.city.chino.lg.jp/site/togariishi/1754.html)
- 参照ファイル `masked-goddess-chino-official.jpg`
- 元生成ファイル `/workspace/scratch/d6a427667dc9/generated_images/exec-11fd30de-2599-488e-bfbe-7105ee38ac2a.png`
- 生成実測 22.308秒
- 生成回数 1
- 説明文案 茅野市尖石縄文考古館の公開写真を参照した「仮面の女神」のイラスト。
- 代替テキスト案 逆三角形の仮面、横に短く伸びる腕、渦巻きの文様と太い二本の脚を持つ仮面の女神。
- 判定 公式4方向写真の左から2番目の正面を主参照。逆三角形の顔、短い横腕、腹部の同心円状文様、独立した太い二脚、輪郭を照合。形の取り違えなど明確なエラーは見られない。細線は表現上強調しているため実測資料には用いない。

### 使用プロンプト

```text
Use case: style-transfer. Asset type: a faithful illustrated portrait of the actual "Masked Goddess" Jomon dogu, for an archaeology textbook article.
Transform the artifact shown in reference image 1 into a new black-ink editorial illustration. Image 1 is the object identity reference, a four-view official photograph sheet. Use ONLY its SECOND panel from the left, the straight-on front view, for the final object's pose; the other panels clarify its real shape. Image 2 is STYLE ONLY (another artifact): borrow its black woodcut/pen hatching, pure white background, and single flat pink backdrop, but do NOT borrow that different artifact's body or head.
Render exactly one full-length Masked Goddess, no replicas or multiple views, centered in a horizontal 3:2 canvas, preferably 1536x1024. Preserve the actual inverted triangular mask, its visible small openings, the short projecting horizontal arms, the incised chest bands and visible concentric spirals, the torso shape, the two very thick separated legs with rounded bell-like profiles and flat bases. Retain the actual surface irregularities and apparent joined surfaces. Do not give it ordinary human eyes, hands, feet, or invented ornament. Do not turn it into the rotund Venus in the style reference.
Use mature precise black woodcut and fine pen lines. Near-black ink only on the artifact. Add ONE simple flat #ff49c6 circle behind the mid-body, clearly independent of the clay object. Pure #ffffff ground. Plenty of white space on both sides, clear white margin above the mask and below both feet. The entire figure must be visible and uncut.
This is a source-referenced interpretation, not a measured drawing. No scales, numerical measurements, lettering, text, logos, signatures, stamps, border, museum background, gray backdrop, or source-photo watermarks.
```

## object-003 縄文の女神

- 対象記事 `objects/object-003.html`
- 原画 `assets/headers/object-003-v1.png`
- 参照資料 [公式公開ページ](https://www.yamagata-museum.jp/treasures/jomon-no-megami)
- 参照ファイル `jomon-goddess-yamagata-front.jpg`、`jomon-goddess-yamagata-side.jpg`
- 元生成ファイル `/workspace/scratch/d6a427667dc9/generated_images/exec-d90b37a5-4802-424d-9913-ca8da33d9167.png`
- 生成実測 18.658秒
- 生成回数 1
- 説明文案 山形県立博物館の公開写真を参照した「縄文の女神」のイラスト。
- 代替テキスト案 細くくびれた胴と張り出した腰、横線の文様がある長い二本の脚を持つ縄文の女神。
- 判定 正面写真を主参照、側面で後方へ張り出す臀部を確認。細い胴、短い肩、長い二脚、横刻線、余計な人間の顔・手足を加えていないことを照合。元の姿勢と細長い比率を維持。厳密な寸法・文様線数を保証する実測図ではない。

### 使用プロンプト

```text
Use case: style-transfer. Asset type: source-referenced editorial illustration of the actual "Jomon Goddess" dogu from Nishinomae, Yamagata.
Transform the actual artifact in the references into one finished black-ink illustration. Image 1 is the main official photograph and fixes the final near-front three-quarter viewpoint. Image 2 is the same object's side view, provided only to clarify its very thin waist and strongly projecting buttocks; do not place a second view in the final image. Image 3 is STYLE ONLY (a different Venus artifact): use its black pen/woodcut hatching, pure-white ground and one pink backdrop but NEVER its round hips, legs, face or bodily proportions.
Identity-critical constraints: preserve the original very tall, narrow, angular silhouette; small curved crest-like head with the sparse face details actually visible in the photo; broad short pointed shoulders without invented complete arms or hands; extremely slender concave waist; the distinctive rearward-projecting hips/buttocks; two long straight separate legs, close together with a deep long central gap, flared bases and their dense horizontal incised bands. Preserve the visible asymmetric contour and surface joins. Do NOT turn it into a plump female figure, short-legged Venus, realistic human face, goddess character or doll. Copy the actual visible form, not an imagined ideal.
Composition: exactly one full object centered on a horizontal 3:2 canvas, preferably 1536x1024. Keep clear white margin above the head and below the feet, and broad white sides. Do not widen the artifact to fill the landscape canvas. All extremities remain uncut.
Style: fine mature black pen engraving and woodcut linework, textured archaeological clay rendered only in black and white. One flat vivid #ff49c6 circular backdrop behind the middle, separate from the object. Pure #ffffff background.
This is an interpretive illustration based on the supplied photos, not an archaeological measured drawing. No source-photo background, captions, scales, measurements, letters, labels, signature, seal, logo, border or watermark.
```

## object-004 中空土偶（カックウ）

- 対象記事 `objects/object-004.html`
- 原画 `assets/headers/object-004-v1.png`
- 参照資料 [公式公開ページ](https://hokkaido-digital-museum.jp/hokkaido/jomon/j-06/)
- 参照ファイル `kakku-hokkaido-official.jpg`
- 元生成ファイル `/workspace/scratch/d6a427667dc9/generated_images/exec-369339fa-ba8c-455f-a5b1-b7f39712894e.png`
- 生成実測 25.824秒
- 生成回数 1
- 説明文案 北海道デジタルミュージアムの公開写真を参照した中空土偶「カックウ」のイラスト。
- 代替テキスト案 丸い頭と細い胴、文様のある二本の脚を持ち、両前腕が失われている中空土偶カックウ。
- 判定 両前腕欠損を維持し、手・前腕を追加していない。丸い頭、狭い腰、主要な胸部文様、膝、二脚、下肢間の開口部を写真と照合。内部の断面や空洞は創作していない。文様はイラストとして線を明瞭化している。

### 使用プロンプト

```text
Use case: style-transfer. Asset type: source-referenced editorial illustration of the actual hollow Jomon dogu "Kakku" from Hokkaido.
Transform the artifact in reference image 1 into a new black-ink illustration. Image 1 is the official object photograph and fixes the object's shape, details and near-frontal pose. Image 2 is STYLE ONLY, a different artifact: use its black woodcut and fine pen hatching, white ground and one pink backdrop. Do not borrow the Venus's head, hips or arms.
Identity-critical: preserve Kakku's round sculpted head, narrow incised eyes and protruding mouth, short thick neck, broad upper chest, hollow object's narrow waist, long two legs and all the visible main incised bands, chest spirals and knee motifs. BOTH FOREARMS ARE MISSING IN THE REAL ARTIFACT: faithfully retain the broken-ended upper arms / truncated side projections exactly as visible in image 1. Do not restore any forearms, elbows, palms or hands. Preserve the small round visible opening between the lower legs, both separate small feet, and the surface irregularities. Do not invent a cross-section or cutaway to explain the hollow interior.
Composition: exactly one complete existing artifact centered in a landscape 3:2 canvas, preferably 1536x1024, full head and both feet visible with clear white margins. Keep its true proportions from the photograph, not a chunky or idealized human.
Style: mature precise black ink engraving and woodcut texture on pure #ffffff. All clay rendered in black-and-white; one flat vivid #ff49c6 circle behind the middle of the figure, separate from the artifact. No other colors.
This is an interpretive image based on a reference photograph, not a measured archaeological drawing. No lettering, labels, numerals, scales, measurements, gray photographic background, logo, signature, seal, watermark, border or extra objects.
```

## object-005 合掌土偶

- 対象記事 `objects/object-005.html`
- 原画 `assets/headers/object-005-v1.png`
- 参照資料 [公式公開ページ](https://www.korekawa-jomon.jp/parmanent_dogu/)
- 参照ファイル `gassho-korekawa-drawing.png`
- 元生成ファイル `/workspace/scratch/d6a427667dc9/generated_images/exec-cbbb2bcc-8d36-452a-9644-e4e721648b2e.png`
- 生成実測 35.333秒
- 生成回数 1
- 説明文案 是川縄文館の公開図を参照した「合掌土偶」のイラスト。
- 代替テキスト案 両膝を立てて座り、胸の前で両手を合わせた姿の合掌土偶。
- 判定 公式4方向図の左上正面を主参照し、側面で座位と手足位置を確認。膝を立てた座位、接地する両足、胸前で接する手、頭頂の突起を維持。胡坐・蓮華座・立像に変更していない。赤色の補修表示や実測図の目盛りは転載せず、色は図像外のピンク背景のみ。

### 使用プロンプト

```text
Use case: style-transfer. Asset type: source-referenced editorial illustration of the actual seated "Gassho Dogu" from Kazahari 1, Hachinohe.
Transform the artifact in reference image 1 into one finished black-ink illustration. Image 1 is an official four-view archaeological drawing: use the UPPER-LEFT FRONT VIEW to fix the final pose. The side and back views are shape references only; do not reproduce the four-view sheet. Image 2 is STYLE ONLY, a different standing Venus: borrow only its fine black woodcut/pen texture, pure white field and single pink background shape, never its anatomy or standing pose.
Identity-critical constraints: exactly one seated clay dogu with BOTH KNEES RAISED IN FRONT OF THE BODY and BOTH FEET RESTING AT THE BASE. Preserve the relative positions of the actual knees, shins, elbows, forearms and palms as in the official front drawing. The arms curve inward and the two hands meet in front of the upper torso above the knees; copy the exact sculpture's contact, not an imagined human praying gesture. The buttocks remain low in the seated pose. It is NOT standing, not cross-legged, not lotus-position, not a Buddha. Preserve the distinctive broad face with geometric incised features, small topknot projection, shoulder forms, body incisions and visible joins/repair boundaries. Render repaired boundaries as subtle black lines, NOT red or pink, and do not invent intact parts. No chair or support.
Composition: a single full artifact, front view, centered inside a horizontal 3:2 canvas preferably 1536x1024. Clear white space around the whole object; no cropped topknot, feet, knees or elbows. No scale bars.
Style: refined mature black pen engraving with controlled woodcut hatching. Clay is entirely black-and-white. One flat vivid #ff49c6 circular background accent behind the object, separate from it, on pure #ffffff white.
This is an interpretive illustration based on reference drawings, NOT a measured archaeological drawing or photographic record. No text, lettering, labels, measurement marks, numerals, source credits burned into the image, red repair highlighting, logo, seal, signature, watermark, border or additional figures.
```


## object-006 笹山遺跡出土深鉢形土器（指定番号1）

- 対象記事 `objects/object-006.html`
- 原画 `assets/headers/object-006-v1.png`
- 参照資料 [公式公開ページ](https://www.city.tokamachi.lg.jp/soshiki/kyoikuiinkai_bunkasportsbu/bunkazaika/2/gyomu/1450421056650.html)
- 参照ファイル `firepot-sasayama-no1-tokamachi.jpg`
- 元生成ファイル `/workspace/scratch/d6a427667dc9/generated_images/exec-567397b6-d254-462e-b2ca-832439776d85.png`
- 生成実測 22.604秒
- 生成回数 1
- 説明文案 十日町市の公開写真を参照した、笹山遺跡出土の火焔型土器（指定番号1）のイラスト。
- 代替テキスト案 大きな鶏冠状の突起と鋸歯状の口縁、細い底を持つ笹山遺跡出土の火焔型土器。
- 判定 指定番号1の公式写真と同じ斜め正面を採用。主要な口縁突起の向き・位置、鋸歯状縁、上半部の曲線装飾、細い底部を目視確認。火・煙を追加していない。低解像の写真に基づくため厳密な全周文様・線数や寸法は保証対象外。独立担当の照合でもヘッダー用として採用可能との回答あり。

### 使用プロンプト

```text
Use case: style-transfer. Asset type: source-referenced editorial illustration of the actual Sasayama flame-style pottery vessel, designated object No. 1.
Transform the pottery in reference image 1 into one new black-ink illustration. Reference 1 is the official Tokamachi photograph of the specific No. 1 artifact, and is the ONLY source for its shape and ornament. Keep the same oblique frontal viewpoint. Reference 2 is STYLE ONLY: borrow the black woodcut / fine pen shading, pure white ground and a single pink background shape, but do not borrow any figurine anatomy or decorative motifs.
Identity-critical: copy the photographed vessel's exact overall silhouette, the arrangement of the tall cockscomb-like rim projections, the smaller jagged rim teeth, the visible curved applied ornament on the upper body, and the narrowing lower body with vertical surface lines and a flat small base. Treat the prominent visible projections as actual clay, NOT literal flames. No smoke or fire. Do not combine decorations from other flame pots, invent a symmetrical crown, reconstruct the back, or add unfamiliar animal, human, spiral or writing motifs. Where the small photograph does not resolve fine detail, use restrained surface texture rather than inventing new ornament.
Composition: one entire vessel centered on a horizontal 3:2 canvas, preferably 1536x1024. Keep every rim projection and the base uncut with white space around them.
Style: precise mature black woodcut and pen hatching. Clay in black-and-white only, pure #ffffff background, ONE flat #ff49c6 circle behind the vessel as a separate editorial accent.
This is an illustration based on the supplied photograph, not a measured drawing. Remove the source photo's red museum background. No words, numbers, scale, dimension arrows, labels, seals, logos, signatures, watermarks, border or extra artifacts.
```

## object-007 東名遺跡出土資料に基づく2011年の復元編みかご

- 対象記事 `objects/object-007.html`
- 原画 `assets/headers/object-007-v1.png`
- 参照資料 [公式公開ページ](https://www.city.saga.lg.jp/bunka-sports/rekishi-bunkazai/4/4/1/1511.html)
- 参照ファイル `higashimyo-basket-original-reconstruction.jpg`、`higashimyo-basket-reconstructions.jpg`
- 元生成ファイル `/workspace/scratch/d6a427667dc9/generated_images/exec-5a7abb16-a812-41a4-9e6a-9800ac614961.png`
- 生成実測 21.589秒
- 生成回数 1
- 説明文案 東名遺跡の出土資料をもとに2011年に制作された復元編みかご「イヌビー」の参照イラスト。
- 代替テキスト案 上部が細く下部が丸く広がり、口の周りから素材が垂れ下がる復元編みかごイヌビー。
- 判定 比較写真右と復元品2点写真右のイヌビーのみを参照。左の平たく出土した現状、別個体ムクローと区別。丸い下部、細くなる上部、上端から垂れる材、上中部の帯と編み領域差を確認。現代の浅い竹かごや取手を追加していない。高さ77cm等は描かない。独立担当も採用可能と確認し、現代復元品の説明を付す条件を記録。

### 使用プロンプト

```text
Use case: style-transfer. Asset type: source-referenced illustration of the 2011 reconstructed woven basket "Inubii", made from the excavated Higashimyo basket SK2160(2).
Read the reference roles carefully. Image 1 shows TWO DIFFERENT STATES: LEFT is the flattened archaeological original; RIGHT is the 2011 three-dimensional reconstruction. Draw ONLY the RIGHT-hand reconstructed basket. Image 2 shows two modern reconstructions; draw ONLY the RIGHT-hand one, which is the same Inubii. Image 3 is STYLE ONLY (a clay figure): borrow black pen/woodcut hatching, white ground and one pink background shape, but none of its anatomy or patterns.
Produce exactly one full upright reconstructed basket, faithful to the right-hand object in the supplied photos. Preserve its tall bottle/pear-shaped silhouette with a broadly rounded lower belly and bottom, a long tapering upper section, a small open top, exposed dangling vertical plant strips around the upper end, the varied open-weave structure, and the distinct horizontal darker binding bands in the upper-middle part. Do not turn it into a shallow modern bamboo shopping basket, add handles, a lid, a braided thick rim, or a generic uniform checker weave. Preserve the visible differences between woven zones. No human hands or explanatory diagrams.
Composition: one object centered on a horizontal 3:2 canvas, preferably 1536x1024, with the entire top, dangling strips and rounded base visible and generous white space. Show the same near-frontal slight top view as the right-hand reference basket.
Style: refined black pen engraving and woodcut textures. Plant material entirely black-and-white. Pure white #ffffff ground. One flat vivid pink #ff49c6 circle behind the basket, separate from it.
This depicts a MODERN RECONSTRUCTION based on excavated remains, not the intact archaeological find and not a measured drawing. The explanation will be supplied in HTML, so burn no words, numbers, captions, scales, dimensions, labels, logo, seal, signature, watermark or border into the image. Remove all source-photo floor, blue crate and other background objects.
```

## object-008 チカモリ遺跡出土柱根

- 対象記事 `objects/object-008.html`
- 原画 `assets/headers/object-008-v1.png`
- 参照資料 [公式公開ページ](https://www.pref.ishikawa.lg.jp/kyoiku/bunkazai/kouko/k-2.html)
- 参照ファイル `chikamori-root-ishikawa.jpg`
- 元生成ファイル `/workspace/scratch/d6a427667dc9/generated_images/exec-ed86958d-179a-4057-abb1-a81b5681cbc4.png`
- 生成実測 22.025秒
- 生成回数 1
- 説明文案 石川県の公開写真を参照した、チカモリ遺跡出土柱根のイラスト。
- 代替テキスト案 朽ちた上端、縦の木目や加工の跡が残る、保存された木柱の下部。
- 判定 公式写真の保存木材群と同じ配置を参照。幅広い木材、割られた面、朽ちた上端、縦木目、前景下端付近の加工部を保持。枝根・屋根・元の全高・柱列配置は創作していない。独立担当も採用可能と照合済み。

### 使用プロンプト

```text
Use case: style-transfer. Asset type: source-referenced illustration of surviving wooden post bases from the Chikamori archaeological site, Ishikawa.
Transform ONLY the preserved wooden objects shown in reference image 1 into a new black-ink editorial illustration. Keep the same group arrangement and oblique front viewpoint, including the broad foreground post-base piece and the partially visible preserved pieces behind it. Reference 2 is STYLE ONLY: use its black woodcut/pen texture, pure white ground and one pink backdrop. Do not borrow any of the figurine's anatomy, symmetry or ornament.
Identity-critical: these are surviving lower sections of worked wooden posts, not living tree stumps. Preserve the broad split/flattened faces, strong vertical grain, weathered irregular broken upper edges, differing heights, and the horizontal worked recess visible near the lower front of the prominent foreground piece. Reproduce only the extant wood that is visible in the source photograph. Do not add roots radiating outward, branches, foliage, rings on a clean chainsaw-cut top, restored full-height columns, a building, roof, stone foundation or invented tools. Do not invent unseen backs or label the group with a count.
Composition: the group of existing wood pieces forms one contained horizontal vignette centered on a 3:2 canvas, preferably 1536x1024, with white margin around the entire silhouette. Show the preserved condition, not a reconstruction.
Style: mature black woodcut and detailed pen hatching that follows the grain and decayed texture. Black-and-white objects, pure #ffffff background. ONE simple flat vivid pink #ff49c6 circle behind the group, separate from the wood.
No red source-photo floor, windows or museum background. No text, numbers, dimensions, scales, labels, logo, seal, signature, watermark or frame. This is a source-referenced illustration, not a measured drawing.
```

## object-009 金印「漢委奴国王」

- 対象記事 `objects/object-009.html`
- 原画 `assets/headers/object-009-v1.png`
- 参照資料 [公式公開ページ](https://museum.city.fukuoka.jp/sp/gold/)
- 参照ファイル `gold-seal-fukuoka-a01a.jpg`
- 元生成ファイル `/workspace/scratch/d6a427667dc9/generated_images/exec-10b0ba90-c43d-4a7b-934f-3980417fa866.png`
- 生成実測 21.144秒
- 生成回数 1
- 説明文案 福岡市博物館の公開写真を参照した、蛇鈕側から見た金印のイラスト。
- 代替テキスト案 正方形の台の上に、丸い刻みと穴を持つ蛇形のつまみが付いた金印。
- 判定 公式解説図の中央写真だけを形態参照。正方形の台、蛇鈕の隆起・刻み・下の穴を保持。印面は見せず、五文字や篆書風の文字を創作していない。解説図の色面・数値・矢印は転載しない。独立担当も外観の参照挿絵として採用可能と確認。

### 使用プロンプト

```text
Use case: style-transfer. Asset type: source-referenced editorial illustration of the actual gold seal "Kan no Wa no Na no Kokuo" held by Fukuoka City Museum.
Reference image 1 is an official explanatory page. Use ONLY the photograph of the actual seal in its CENTER as the object reference. Ignore all typography, colored blocks, numbers, arrows and diagrams around it. Reference image 2 is STYLE ONLY, another artifact: borrow its fine black pen/woodcut shading, pure white field and one pink backdrop but not its clay texture or figurine shape.
Render exactly one seal from the SAME oblique upper viewpoint as the source photo: a thick square stamp base with its top and two plain side faces visible, and the distinctive low coiled-snake knob rising from the top. Faithfully preserve the irregular rounded lobes of the actual knob, the visible round incised pits, the hole/tunnel beneath the knob, the slightly worn square edges, and the source proportions. Do not replace the ancient abstract snake knob with a modern recognizable snake head, cobra, dragon, cartoon animal, handle ring or a generic loop.
The engraved stamping face is UNDERNEATH and MUST NOT BE SHOWN. Put no writing of any kind on the top or side surfaces. Do not generate imitation seal script, Chinese characters or a separate stamp impression.
Composition: one full object centered on a landscape 3:2 canvas, preferably 1536x1024, all corners and the entire knob visible inside ample white margin.
Style: mature black pen engraving and woodcut illustration with controlled hatching and restrained smooth metal highlights. Render metal in black-and-white only; one flat vivid #ff49c6 circle behind the object, separate from it; pure #ffffff background. No other colors.
This is a photograph-referenced interpretation, not a measured drawing. No museum setting, scales, dimensions, lettering, labels, captions, arrows, logo, seal graphic, signature, watermark, border or extra objects.
```

## object-010 遮光器土偶（亀ヶ岡出土・J-38392）

- 対象記事 `objects/object-010.html`
- 原画 `assets/headers/object-010-v1.png`
- 参照資料 [公式公開ページ](https://www.tnm.jp/modules/r_collection/?colid=J38392&controller=dtl&lang=ja)
- 参照ファイル `shakoki-tnm-j38392.jpg`
- 元生成ファイル `/workspace/scratch/d6a427667dc9/generated_images/exec-27f4b0b9-2274-4e02-8b44-5ca5e25c22c8.png`
- 生成実測 26.052秒
- 生成回数 1
- 説明文案 東京国立博物館の公開写真を参照した、亀ヶ岡出土の遮光器土偶（J-38392）のイラスト。
- 代替テキスト案 大きな横長の目を持ち、本人の左脚にあたる画面右側の脚が失われている遮光器土偶。
- 判定 正面の画面左に残る一本の脚と、画面右の欠損を維持。二脚立ちへ復元していない。横長の目と中央の線、頭頂部、広い肩、短い腕、胴の主文様を写真と目視照合。実際のゴーグルや宇宙服に読み替えていない。寸法の数値は描かない。

### 使用プロンプト

```text
Use case: style-transfer. Asset type: source-referenced editorial illustration of the specific Shakoki Dogu from Kamegaoka, Tokyo National Museum collection J-38392.
Transform the EXACT artifact in reference image 1 into a black-ink illustration. Image 1 is the official photograph and is the sole reference for identity, form, ornament and preservation state. Image 2 is STYLE ONLY, a different COMPLETE Venus: borrow only the black woodcut / pen linework, white field and a single pink accent. NEVER borrow the complete Venus's two legs.
CRITICAL PRESERVATION RULE: the real Shakoki Dogu's LEFT LEG IS MISSING. In this FRONTAL VIEW, that means the LEG ON THE RIGHT SIDE OF THE IMAGE IS ABSENT. Draw ONLY THE ONE SURVIVING LEG ON THE LEFT SIDE OF THE IMAGE. Keep the broken/absent area under the right side of the torso visible as empty space. Do not mirror, restore, complete, conceal, or replace the missing leg. Do not add a pedestal, support, shadow shaped like another leg, or balancing object.
Faithfully preserve the very broad oval eyes with the horizontal central slit, the actual elaborate top projection, short thick neck, wide shoulders, short curved arms with small surviving ends, curved incised torso patterns, flaring lower torso, and the one surviving right leg with its actual small end. Do not turn the eyes into real goggles, a helmet, robot, astronaut, cartoon or a human face. Use the original near-frontal pose and the visible irregular/restored surface patches.
Composition: exactly one full surviving artifact centered on a 3:2 landscape canvas preferably 1536x1024, with white margins above the crest and below the only surviving foot. All extremities uncut.
Style: mature black fine pen engraving and woodcut hatching, all clay in black-and-white. Pure #ffffff background and ONE flat vivid pink #ff49c6 circle behind the artifact, independent from it.
No lettering, labels, numerals, scales, dimensions, signature, seal, logo, watermark, border, photographic background, extra artifacts or invented body parts. This is an interpretive photograph-referenced illustration, not a measured drawing or reconstruction.
```
