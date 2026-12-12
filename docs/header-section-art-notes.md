# 章扉イラスト制作記録

このファイルは生成担当が制作した4点の記録。いずれも分野を表す象徴画であり、特定の実物・遺跡・人物・博物館を再現した資料図ではありません。

- 制作方法は built-in image_gen。
- 各1回の生成。再生成0回。全点1536×1024px、PNG、横3対2。
- 白地、黒い木版・ペン描線、ピンクの差し色。文字・落款・ロゴは生成画像に含めない。
- 原画は元の生成ファイルを残してプロジェクトへコピー。WebP・レスポンシブ画像・正式落款の組み込みは統合担当が行う。
- 下記の秒数は生成呼出しの実測値。以後の所要時間や並列能力を保証しない。
- 目視はAI担当による確認。専門家の実物照合や児童テストの完了を意味しない。

## 遺跡案内

- 原画 `assets/headers/sites-v1.png`
- 元出力 `/workspace/scratch/d6a427667dc9/generated_images/exec-74cc7577-56ac-4b63-90b6-21ecd897934c.png`
- 生成時間 24.349秒
- 説明文案 地形の中に残る遺構と発掘調査を表したイラスト。
- 代替テキスト案 丘陵地の中に設けられた発掘区と、地面に見える穴の跡。
- 目視所見 特定遺跡の復元・実測図ではない象徴画。巨大建築、文字、ロゴなし。発掘区と地形の関係が判別できる。

### 使用プロンプト

```text
Use case: illustration-story. Asset type: chapter-header illustration for the Sites / Archaeological Atlas section of a Japanese archaeology textbook.
Create one original horizontal 3:2 illustration, preferably 1536x1024 pixels.
Subject: a modest present-day archaeological excavation area situated in an undulating rural Japanese landscape, seen from a low oblique aerial viewpoint. Clearly show a few carefully excavated rectangular trenches, exposed ground surfaces, and several subtle posthole or pit outlines. Include a gentle hillside, a curved footpath, and a few trees to make the relationship between terrain and archaeological traces visible. No reconstruction buildings, no temples or towers. This is an editorial symbolic landscape and must not resemble a named archaeological site, exact survey, or factual excavation plan.
Style: refined black woodcut and pen-and-ink illustration with bold readable contours and controlled fine hatching, serious but inviting Japanese book illustration. Substantial pure white #ffffff negative space surrounding a contained composition. Keep key land features and the excavation comfortably inside the frame, roughly 15 percent white margin; do not crop trenches at the edges.
Palette: white, black ink, and exactly one small vivid pink #ff49c6 accent such as a modest survey flag; no other colors, no sepia or gray background.
Make the subject clear at small website-header size. No text, labels, numerals, maps with invented coordinates, signature, seal, logo, border, or watermark. No imaginary monumental architecture or dramatic disaster scene.
```

## テーマ別解説

- 原画 `assets/headers/themes-v1.png`
- 元出力 `/workspace/scratch/d6a427667dc9/generated_images/exec-505ec52f-5613-42db-b792-ec7970e0ba55.png`
- 生成時間 21.079秒
- 説明文案 植物の素材を編んで道具を作る手仕事を表したイラスト。
- 代替テキスト案 植物の細い素材を交互に通し、編みかごを作る両手。
- 目視所見 特定時代・遺物・編組技法を再現したものではない象徴画。左右の手首は画面端に接するが、かごと編む動作は画面内。ピンクの面積は他章より大きい。

### 使用プロンプト

```text
Use case: illustration-story. Asset type: chapter-header illustration for the Themes section of a Japanese archaeology textbook.
Create one original 3:2 horizontal illustration, preferably 1536x1024 pixels.
Subject: a close but spacious view of the practical process of making a small woven container from plant fibers. Two adult hands carefully interlace a few flat natural strips at the unfinished upper edge of a low basket; show the completed woven lower body and several loose strips clearly, so the action of weaving is immediately understandable. Keep fingers anatomically natural and their relationship with the fibers coherent. No face or whole person. This is a symbolic illustration of human craft and material knowledge, not a reconstruction of a specific archaeological find, era, or named weaving technique.
Style: Japanese editorial woodcut and finely controlled pen-and-ink linework, tactile woven texture, clear bold silhouettes, clean detailed hatching rather than photographic shading. Serious, graceful, approachable. Match a white-black-pink archaeology publication.
Composition: the basket is the main visual mass with hands on opposite sides and fiber strips leading toward it. Contain all important weaving action in the middle with generous pure white margins; avoid a loupe, recording paper, or research-desk composition. Keep it legible as a small website header.
Palette: pure white #ffffff, near-black ink, one small vivid pink #ff49c6 flat geometric accent in the white background behind the basket. Do not recolor the actual fibers pink.
No text, numerals, labels, signature, logo, seal, watermark, border, extra tools, unrelated objects, anime, or photorealism.
```

## 研究者図鑑

- 原画 `assets/headers/researchers-v1.png`
- 元出力 `/workspace/scratch/d6a427667dc9/generated_images/exec-95222823-2702-44e3-a06a-949b5c6f864b.png`
- 生成時間 22.598秒
- 説明文案 遺構を観察し、記録を取る研究者の姿を表したイラスト。
- 代替テキスト案 発掘区のそばにしゃがみ、地面を観察しながらノートに記録する研究者の後ろ姿。
- 目視所見 現代の匿名研究者。特定実在人物の肖像ではない。成人の写実的な後ろ姿、自然な姿勢と手。ノートは無文字。

### 使用プロンプト

```text
Use case: illustration-story. Asset type: chapter-header illustration for the Researchers section of a Japanese archaeology textbook.
Create a single original 3:2 landscape illustration, preferably 1536x1024 pixels.
Subject: a present-day adult archaeological researcher at a modest excavation trench, shown in a three-quarter rear view with the face mostly turned away. The researcher is crouching comfortably at the trench edge, thoughtfully observing the exposed ground and writing in an open field notebook supported on one knee. Plain practical shirt, trousers, simple shoes, and a modest sun hat. The person is anonymous, not a real historical figure or identifiable individual. Anatomically believable hands and posture, natural adult proportions. Show the entire main figure, notebook, and trench edge, all comfortably contained inside a wide pure-white margin. A very limited suggestion of earth and short grass gives context without filling the background.
Style: mature Japanese editorial illustration, refined black woodcut contours and detailed pen hatching, white-black-pink book aesthetic, not anime or cartoon. The figure and notebook must remain legible at small website size.
Palette: pure white #ffffff background, black ink, a single small vivid pink #ff49c6 accent on the notebook cover. No other colors or paper tint. This is a symbolic illustration of observation and research, not a factual excavation record or reconstruction.
No letters, words, numbers, scales, labels, signature, logo, seal, watermark, border, famous-person likeness, cinematic adventurer costume, extra people, or monumental ruins.
```

## 博物館図鑑

- 原画 `assets/headers/museums-v1.png`
- 元出力 `/workspace/scratch/d6a427667dc9/generated_images/exec-8d3fede5-469d-464b-b767-0d9b3282a848.png`
- 生成時間 23.694秒
- 説明文案 出土品の展示を見て学ぶ博物館の空間を表したイラスト。
- 代替テキスト案 ガラスケースに入った土器と土偶を眺める博物館の来館者。
- 目視所見 特定館・所蔵品・展示配置の再現ではない象徴画。土器・人形土製品はいずれも一般化した創作モチーフ。展示札は無文字。

### 使用プロンプト

```text
Use case: illustration-story. Asset type: chapter-header illustration for the Museums section of a Japanese archaeology textbook.
Create one original horizontal 3:2 illustration, preferably 1536x1024 pixels.
Subject: a quiet contemporary archaeology museum gallery in Japan, showing a simple modern exhibition room with two restrained glass display cases on pale plinths. Display a modest earthenware vessel and a small human-shaped clay figurine, drawn as generic archaeological examples rather than identifiable reproductions of specific famous objects. Include one small adult visitor seen from the side or back, calmly looking at the displays, to convey the experience of visiting a museum. Clear spatial perspective, restrained architecture, no grand palace or historic monument. This is an editorial symbol of museum learning, not a reconstruction or record of any particular institution or collection.
Style: refined black woodcut contours with delicate pen-and-ink hatching, elegant Japanese book illustration, mature and inviting, not photorealistic or cartoon. White museum surfaces, enough detail to suggest glass but no confusing reflections.
Framing: the two displays and visitor form one contained vignette surrounded by generous pure white #ffffff negative space. Keep the visitor small so objects and exhibition space are primary. Essential artifacts and figure fully inside the frame. Readable when reduced to a small website-header image.
Palette: pure white and black ink, exactly one small vivid pink #ff49c6 accent, such as a narrow exhibition-panel strip. No other colors, gray or sepia background.
No readable text, lettering, numerals, signs, logos, seals, signatures, watermark, border, exact museum likeness, souvenir shop, or extra crowd. Display caption cards, if present, must be blank.
```
