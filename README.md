# サクッと英和（仮称）
広告の少ない英和辞書サイトのプロトタイプ。静的HTML（ビルド不要で配信可）。

## ビルド
語義・試験リスト・語源・書き下ろし例文はリポジトリの中にある（`big/e/`、`tools/content/`）。大きい例文データだけを用意する。
1. `tools/data/` に `cmudict.txt`（cmusphinx/cmudict）を置く。Tatoeba の `per_language` から `eng_sentences.tsv` `jpn_sentences.tsv` `eng-jpn_links.tsv` を落とす
2. `python3 tools/tag_tatoeba.py`（データのフォルダで実行。spaCy の en_core_web_sm を `m/` に展開しておく）→ `tagged.jsonl`
3. `python3 tools/tag_wordnet.py wn-data-jpn.tab <モデル> wn_tagged.jsonl`
4. `DATA_DIR=<データのフォルダ> python3 tools/build.py` … `w/` `list/` などを生成（約3分）
5. `python3 tools/build_ja.py` … 日本語から引く索引 `big/ja/`（`build_big.py` は `big/` を消すので、その後に必ず実行）
- 語義の修正は `tools/content/senses_fix.json`（語 → EJDict記法の訳の配列。元の語義を置き換える）
- 語義を指定した例文は `tools/content/examples_sense.tsv`。`DEBUG_GAPS=出力先` を付けてビルドすると、例文の無い主要語義の一覧が出る
- 確認: `node tools/test-search.cjs`、`node tools/test-big.cjs`

## 大辞典の層（約25万項目）
`python3 tools/build_big.py <データのフォルダ>` で `big/` を作る（必要なデータはファイルの先頭に記載）。`word.html#語` が表示し、`assets/search.js` が検索と、`w/*.html` への追記（日本語での言い方・その語を含む表現）を行う。`build.py` とは独立。

## ライセンス表記（about.html に記載済み）
JMdict=CC BY-SA 4.0 / 日本語WordNet=NICT / WordNet=Princeton / EJDict=CC0 / Tatoeba=CC BY 2.0 FR / Wiktionary=CC BY-SA 4.0 / CMUdict=BSD系
