# script.json のフィールド

`script.json` は `episodes/<slug>/` にあります。新しい動画では、まず `./vf new <slug> --title "标题"` を実行し、それから台本を編集します。出力は縦型 1080×1920 だけで、画面はコードで生成します。以下のフィールドは公開版の定義どおりに書きます。`base`、`cover`、`voice_pick`、`voice_report` の四つのフィールドは、後の手順がファイルから直接読みます。それぞれがどこで使われるかは「トップレベル」の表の後に挙げます。

## 最小の例

```json
{
  "slug": "moon-tidal-lock",
  "title": "月球为什么总用同一面对着地球？",
  "base": "B",
  "cover": {"kind": "word", "lines": ["月球在转", "却不换脸"]},
  "format": {"width": 1080, "height": 1920, "fps": 30},
  "music": {"mode": "score", "bpm": 100},
  "sources": [{"id": "S1", "url": "https://science.nasa.gov/moon/tidal-locking/", "title": "Tidal Locking", "org": "NASA"}],
  "claims": [{"id": "C1", "text": "月球自转一圈的时间与绕地球公转一圈相同", "kind": "fact", "status": "verified", "sources": ["S1"]}],
  "lines": [{"id": "L01", "text": "月球会自转，却总用同一面对着地球。", "visual_prompt": "用两种运动的同步关系开场", "claims": ["C1"], "visual": {"type": "Say", "say": "月球也在转", "ask": "新闻"}}]
}
```

この例はフィールドの形を示すものです。解析と参照のチェックは通りますが、それはフィールドと参照が正しいという意味にすぎません。公開できる動画には、ニュース、分析、持ち帰り、ニュースに戻る、の各部分がそろっている必要があり、出典は作者が確認しなければなりません。この一行だけの例から動画を最初からレンダリングしたことはありません。全自動ルートでは別の完全な題材を使い、新しく clone した環境で動画を一本最後まで作りました。Linux と Windows では実行していません。

## トップレベル

| フィールド | 必須 | 用途 |
|---|---|---|
| `slug` | はい | エピソードのフォルダ名。英小文字、数字、ハイフンを使います。 |
| `title` | はい | 公開タイトル。誰が何をしたかを書き、幅にしておよそ 30 文字以内に収めます。 |
| `lines` | はい | ナレーションの行の配列で、空にはできません。下の表を参照してください。 |
| `lang` | いいえ | この動画の言語：`zh-CN`（既定）、`en`、`ja`。音声をどの言語で読むか、聞き取り照合にどの言語を使うか、一行の最大長、字幕を画面ごとにどう分けるか、日本語でどのフォント一式を使うかを決めます（規則は `vidfactory/lang.py`）。ナレーション、画面上の文字、カバーの文字はこの言語で書きます。`structure`、`beat`、`ask`、`bed` のように決まった選択肢を取る欄は、引き続き中国語で書きます。 |
| `theme` | いいえ | 既定は `ink`。古いテーマは `paper` と `neon` です。`base` を設定すると、時事ネタのショットはそのベースで描かれます。 |
| `format` | いいえ | 既定は `width:1080`、`height:1920`、`fps:30`。公開版はこの縦型だけに対応しています。 |
| `base` | いいえ | ベースは `A`、`B`、`C`、`D`、`E` の五つ。台本の段階では空にしておき、ショットを並べるときに選びます。省略すると古い画面スタイルになります。 |
| `cover` | いいえ | 公開用のカバー。`kind` は `face`、`versus`、`number`、`post`、`word` のいずれか。`lines` は 1〜2 行の大きな文字です。任意：`kicker`、`img`、`img2`、`shot`、`big`、`sign`、`bed`、`fy`、`fy2`。`bed` は `bars`、`people`、`grid` のいずれか。画像のパスはエピソードの `assets/` からの相対パスです。足りない項目はプログラムが埋めますが、結果は自分で確認します。`./vf cover <slug>` はカバーとプロフィール用サムネイルだけをレンダリングし、プログラムが見つけた問題を一覧にします。 |
| `voice` | いいえ | 音声の設定オブジェクト。既定値はこのマシンで使える音声から決まります。`provider`、`speaker` などは提供元によって異なります。 |
| `voice_pick` | いいえ | この動画用に選んだ音声の名前。ローカルの既定より優先されます。設定されていても使えない場合、自動レンダリングは公開版の音声の順に従って代わりの音声に戻り、その理由を記録します。 |
| `voice_report` | プログラムが書く | 実際の音声の記録：`选的`（選んだもの）、`实际`（実際）、`退回原因`（戻した理由）。引き渡しメモはこの記録をもとに書きます。 |
| `caption_style`、`narration_pace`、`voice_speed` | いいえ | この動画だけ、全自動の流れの既定を変えます（SKILL.ja.md の「既定」を参照）。`caption_style`：`plain`（既定。すべての文を `cap: "plain"` にし、英語の副字幕なし）または `keep`（各文の `cap` と `en` をそのまま残す）。`narration_pace`：`fast`（既定。文の間を短くし、音楽のセクションを早口ナレーションに合わせ、セルフレビューで話速の下限を確かめる）または `keep`（ここに書いた間と速さを残す。下限なし）。`voice_speed`：0.5〜2.0、声をどれだけ速く読ませるか（既定は `fast` で 1.15、`keep` で 1.0）。どれもマシンの設定 `VF_CAPTION_STYLE`、`VF_NARRATION_PACE`、`VF_VOICE_SPEED` より優先です。 |
| `music` | いいえ | 次の節を参照してください。 |
| `description`、`tags` | いいえ | 公開用の説明文とタグ。`tags` は文字列の配列です。 |
| `stop_reason`、`structure`、`hero` | いいえ | 視聴者が手を止める理由の一文、構成の名前（millen-plotreel で選んだ骨組みは `plotreel:<番号> <名前>` と書きます）、画面全体を通る具体的な主役。 |
| `column` | いいえ | `假如你是X`（もしあなたが X なら）、`为什么会这样`（なぜこうなるのか）、`同题比赛`（同じ問いで競う）、または空文字列。 |
| `mechanisms` | いいえ | メカニズム ID の配列（例：`M001`）。ID は `M` の後に数字三桁です。 |
| `main_claim`、`takeaway` | いいえ | 中心となる主張と、視聴者が持ち帰る判断のしかた。 |
| `sources` | いいえ | 出典の配列。各項目には重複しない、空でない `id` が必要です。プログラムが強制するのはこれだけです。`url`、`title`、`org`、`published`、`retrieved`、`locator` は自分で書きます。事実の主張は実在する出典を指さなければなりません。下の「出典はどこまで必要か」を参照してください。 |
| `claims` | いいえ | 主張の配列。各項目には重複しない `id`、`text`、`kind`、`status` が必要です。`sources` には宣言済みの出典の ID を入れます。`kind` は `fact`、`inference`、`analogy`、`hypothesis`、`simulation` のいずれか。`status` は `verified`、`unverified`、`disputed` のいずれかです。事実は `fact` とし、推論、たとえ、仮説、シミュレーションはそれぞれそのとおりに付け、混ぜません。任意：`excerpt`、`scope`、`counter`、`formula`。 |
| `assets` | いいえ | 素材の配列。各項目には重複しない `id` と `path` が必要です。任意：`origin`、`author`、`license`、`commercial`（真偽値）、`credit`、`sha256`、`retrieved`。`./vf facts` を通すにはライセンスも必要です。下の「出典はどこまで必要か」を参照してください。 |

現在 `schema.py` が厳密にチェックしているのは、表のフィールドの一部だけです。`base`、`cover`、`voice_pick`、`voice_report`、`caption_style`、`narration_pace`、`voice_speed` は `Script` オブジェクトに入りません。後の手順が `script.json` を直接読み、どれも使われます。

- `base`：タイムラインを組むときに読まれ、画面に渡されます（`vidfactory/timeline.py`）。
- `cover`：公開パックと `./vf cover <slug>` が読み、`base` と合わせてカバーをレンダリングします（`vidfactory/cover.py`、`vidfactory/publish.py`）。
- `voice_pick`：音声の前に読まれ、使う音声を決めます（`vidfactory/cli.py` の `pick_voice` と `vidfactory/hot/produce.py`）。
- `caption_style`、`narration_pace`、`voice_speed`：自動レンダリングが台本の段階の終わりに読みます（`vidfactory/hot/produce.py` の `caption_style`、`narration_pace`、`voice_speed`）。単独のコマンドはこれらを適用しません。
- `voice_report`：自動レンダリングでは台本の段階で書かれます。手動の音声では、台本が音声を指定しておらず、ローカルの既定音声も選ばれておらず、プログラムが自分で選んだときだけ書かれます。

## 出典はどこまで必要か

二つの層があります。一つ目はプログラムがチェックします。二つ目は作者にしかチェックできません。

**プログラムがチェックすること**（`./vf validate <slug>`、`./vf facts <slug>`。`vidfactory/schema.py` と `vidfactory/facts.py` が正です）：

- ID：`sources`、`claims`、`assets` の `id` は重複してはいけません。
- 参照：主張が引く出典、行が引く主張と素材は、すべてトップレベルで宣言された ID でなければなりません。
- 登録の状態：`kind` が `fact` の主張は、`status` が `verified` で、`sources` に出典が一つ以上必要です。そうでなければエラーです。
- ナレーションの行にアラビア数字があるのに `claims` がない：警告だけで、止めません。
- 素材：各項目に空でない `license` が必要です。通常の素材は `commercial: true` も必要です。`usage: "新闻引用"`（ニュース引用）と付けた画像には `origin`（出典ページ）と `credit`（クレジット表記）が必要です。通っても、公開前にライセンスを自分で判断するよう注意が出ます。

**プログラムがチェックしないこと**：出典に URL があるか、ページが開くか、原文が本当にその行を裏付けているか。`verified` は作者が書くもので、プログラムは書かれたとおりに受け取ります。つまり、チェックを通っても登録がそろったという意味にすぎません。出典が本当に行を裏付けているかは、作者が出典を一つずつ開いて確認します。

付け方：

- 事実の記述：`kind: "fact"` とし、出典を登録します。
- たとえ、推論、仮説、シミュレーション：それぞれ `analogy`、`inference`、`hypothesis`、`simulation` と付けます。出典はなくてもかまいませんが、行の中でもたとえや推論であることが分かるようにします。
- 問いかけやつなぎの行：主張はなくてもかまいません（`claims: []`）。

つまり、すべてのナレーションの行が URL までたどれるわけではありません。URL までたどれるのは、すべての事実の記述です。

## `music.mode`

| 値 | 意味 |
|---|---|
| `gen` | このマシンで生成した音楽を使います。ローカルの音楽モデルと生成済みの曲が必要です。 |
| `score` | プログラムが合成する代わりの下敷き音楽で、追加のモデルは要りません。公開版の安全な既定です。 |
| `platform` | 完成動画に音楽を混ぜません。アップロード時にプラットフォーム側で付けます。 |
| `pick` | 音楽のスキル millen-tunereel が入っているとき：まず音楽なしで作り、tunereel が既存の音楽から 1 曲選んで敷きます。キューシートは `music/cue_sheet.json` にあり、作り直しで動画をもう一度作るときは自動で敷き直します。公開版の自動レンダリングは、このスキルが入っていれば最初にこの道を使います。 |
| 省略または空文字列 | 古いモード：エピソードの `audio/bgm.*` を優先し、なければプログラムが簡素な下敷きを合成します。公開版の自動レンダリングは、仕様どおりローカルで生成した曲を優先し、次に同梱の音楽を確認し、最後に `score` を使います。 |

よく使う音楽のフィールド：`bpm`（既定 100）、`seed`（既定 0）、`bed_db`（既定 -16）、`duck_db`（既定 -10）、`pause_lift_db`（既定 3）。`gen` には `gen.caption`（英語のスタイル説明）、`gen.tail`、`gen.pick` を付けられます。`natural`、`pace`、`voice_db` などは上級設定で、書かなくてもかまいません。

## 各行 `lines[]`

| フィールド | 用途 |
|---|---|
| `id` | 任意。`L01` などが自動で付きます。英字、数字、アンダースコア、ハイフンだけを使った重複しない ID を自分で書くほうがよいです。 |
| `text` | 必須、空にはできず、最大 **40 文字**。古い文書の「最大 24 文字」は推奨であり、検証の上限ではありません。ナレーションの文がそのまま字幕にもなります。 |
| `tts_text` | 任意。音声が読む版です。数字や記号を読み上げ用の中国語に書き換えられます。 |
| `on_screen`、`visual_prompt` | 任意。画面上の大きな文字と、画面の意図。`visual_prompt` がないと警告が出ます。 |
| `broll_keywords`、`data` | 任意。検索語の配列と、コンポーネントのデータオブジェクト。 |
| `pause_after` | 任意。行の終わりの間（秒）。既定 0.35。 |
| `en`、`emph` | 任意。英語の副字幕と、強調する一語。`emph` は `text` の中になければなりません。 |
| `sfx` | 任意。効果音の配列。各項目には少なくとも `at`（この行の始まりからの秒数）と `name` が必要です。 |
| `beat` | 任意：`hook`、`build`、`drop`、`breath`、`payoff`。`score` の音楽が使います。 |
| `silent` | 任意の真偽値。ナレーションのないカードの長さは `pause_after` で決まります。 |
| `cap` | 任意：`full`（既定）、`quiet`、`hidden`、`pop`、`plain`。古い文書には最後の二つが抜けていました。 |
| `claims`、`assets` | 任意。トップレベルで宣言した ID の配列で、重複は不可。 |
| `visual` | 任意のオブジェクト。書く場合は文字列の `type` が必要です。台本の段階ではまず `{"type":"Say","say":"大字","ask":"新闻"}` を使い、ショットを並べるときに `tpl` とそのショットのフィールドを埋めます。 |

`visual` の共通フィールド：`type` は台本のチェックに使います。`tpl` はレンダラーが認識するショット名で、たいてい `type` と同じです。`ask` はこの行が答える問いです。`heat` は `cold` / `hot` にできます。`bed` は地の画像パス、または `people`、`grid`、`bars`、`none` です。`band` は帯を敷くかどうかです。`say`、`sayHl`、`sayAt` は結論の見出し文字、強調する部分、出てくる時刻（秒）です。`at` などショットの時刻のフィールドは、行の始まりからの秒数で数えます。省略するとリズムは自動で決まります。画像のパスはエピソードの `assets/` からの相対パスで、実在しなければなりません。出典ページの画像：`./vf asset page <slug> <网页网址>` でページ内の画像を一覧にし、`./vf asset grab <slug> <图片网址> --name <英文名>` で一枚をエピソードの `assets/素材/` にダウンロードします。出典とクレジットは、トップレベルの `assets` に自分で登録します。出典ページや投稿のスクリーンショット：`./vf shot <slug>` は台本の `sources` にある URL を撮影します。`--url 网址…` を付けると指定したものだけを撮影します（playwright が必要）。画像は `assets/shots/` に保存されます。

## 23 種のショットのフィールド

表には各コンポーネント固有のフィールドを挙げます。`type`、`tpl` と上の共通フィールドも書けます。疑問符は任意を表します。オブジェクトの配列の中のフィールドは波かっこで書きます。`NewsPhoto` は独立した冒頭用の入口で、23 種には含まれません。`component: "newsphoto.NewsPhoto"` または `tpl: "Opener"` と書き、`src`、`headline`、`kicker?`、`credit` を付けます。

| ショット `tpl` | 必須フィールド | 任意フィールド |
|---|---|---|
| `Closeup` | `img` | `source`、`note`、`noteAt`、`fy`、`context`、`mark`、`markAt`、`say`、`sayHl`、`sayAt` |
| `Compare` | `top{title,value,img?}`、`bottom{title,value,img?}` | `sign`、`at` |
| `Slam` | `value` | `unit`、`sub`、`img`、`at`、`stamp`、`context` |
| `Quote` | `name`、`meta`、`quote` | `hl`、`hlAt`、`img`、`note`、`noteAt`、`say`、`sayHl`、`sayAt` |
| `Steps` | `steps[{label,big?,img?}]`（最大 3 項目） | `gap` |
| `Mosaic` | `imgs[]`（最大 4 枚）、`text` | `at` |
| `Timeline` | `events[{date,label,hot?}]`（最大 5 項目） | `title`、`at`、`gap` |
| `Line` | `points[{x,y}]` | `show`、`from`、`title`、`big`、`bigAt`、`dur`、`at`、`stamp`、`stampAt`、`img`、`unit` |
| `Balance` | `left`、`right` | `tilt`（`none`/`left`/`right`）、`at`、`say`、`sayHl`、`sayAt` |
| `Dots` | `a{n,label}`、`b{n,label}` | `at` |
| `Bars` | `bars[{label,value}]` | `show`、`from`、`hi`、`line`、`lineLabel`、`title`、`stamp`、`at`、`fmt`（`wanyi`/`raw`、既定 `wanyi`。表の後の注を参照） |
| `People` | `people[{name,hot?,pose?}]`（最大 3） | `act`（`stand`/`meet`/`handshake`/`argue`/`leave`/`push`/`win`）、`say`、`sayHl`、`sayAt`、`at`、`note`、`noteAt` |
| `Map` | `places[{name,lon,lat,hot?}]` | `route`、`title`、`say`、`sayHl`、`at`、`gap`、`pad`、`sayAt` |
| `Icon` | `icon` | `say`、`sayHl`、`sayAt`、`sub`、`at` |
| `Flow` | `nodes[]`（最大 5 つ） | `cut`、`title`、`say`、`sayHl`、`at`、`gap`、`sayAt` |
| `Sat` | `places[{name,lon,lat,hot?}]` | `route`、`night`、`say`、`sayHl`、`title`、`at`、`gap`、`pad`、`sayAt` |
| `Crowd` | `count`（描く人影は最大 16000） | `hi`、`label`、`unit`、`say`、`sayHl`、`note`、`at`、`sayAt` |
| `BigWord` | `word` | `sub`、`at`、`hl` |
| `Chapter` | `title` | `n`、`sub`、`at` |
| `Sankey` | `total`、`parts[{label,value}]`（最大 5 項目。表の後の注を参照） | `hi`、`unit`、`title`、`say`、`sayHl`、`at`、`sayAt` |
| `Share` | `parts[{label,value}]`（最大 5 項目。表の後の注を参照） | `hi`、`center`、`title`、`say`、`sayHl`、`at`、`unit`、`sayAt` |
| `Rank` | `items[{label,value?}]`（最大 6 行）、`hi` | `from`、`title`、`say`、`sayHl`、`at`、`sayAt` |
| `Chat` | `msgs[{who,text,me?}]`（最大 5） | `title`、`say`、`sayHl`、`at`、`gap` |

### 表示の上限：上限を超えた分は描かれません

表に「最大 N」とある箇所では、プログラムは最初の N 項目だけを取り、残りを捨てます。`./vf validate` はエラーも警告も出しません。上限についてはソースコードが正です：`vidfactory/visual/remotion/src/shots/` の `shots.tsx`、`routes.tsx`、`routes2.tsx`。

- `Sankey`、`Share`：`parts` は最初の 5 項目だけが描かれ、比率もその 5 項目の合計だけから計算されます。等しい 6 分類を渡すと、`Share` の中央には 20% と出ますが、実際には各分類は全体の約 16.7% です。ですから、最初の 5 項目の合計が見せたい全体にならなければなりません。5 項目を超える場合は、先に後ろの項目を一つの「其他」（その他）にまとめるか、別のショットを使います。
- `Share` の中央の数字：`center` を設定しないと、プログラムは最初の 5 項目の合計から割合を計算し直します。凡例には各項目の `value` と `unit`（既定 `%`）が書いたとおりに出ます。`value` が合計 100 になる割合の組でなければ、二つは一致しません。`center` と `unit` を自分で書きます。
- `Sankey` の `total` は書いたとおりの文字として表示されます。プログラムは `parts` と突き合わせません。
- `Bars`：`fmt` を設定しないと `wanyi` になります。各棒の上の数字は 10000 で割られ、小数点以下二桁にされ、後ろに「万亿」（兆）が付きます。つまり `value` を 亿（1 億）単位として扱います。普通の件数や金額なら `"fmt": "raw"` と書き、数字をそのまま表示します。
- `Crowd`：描く人影は最大 16000 です。大きな文字には元の `count`（丸めたもの）がそのまま出ます。
- `Line` と `Bars` の `show` は、意図的に最初のいくつかだけを描くものです。データが切られているわけではありません。

例：`{"type":"Slam","tpl":"Slam","value":"384,400","unit":"公里","sub":"月地平均距离"}`（384,400 km、地球と月の平均距離）。数字は `claims` と `sources` で裏付けなければなりません。台本を書いたら `./vf scriptlint <slug>` を実行します（エラーがあれば 0 以外を返します）。ショットを並べたら `./vf validate <slug>` と `./vf facts <slug>` を実行し、それから実際の画面を見ます。
