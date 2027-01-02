# NEXT_SESSION（eigo-tango / サクッと英和）

最終更新: 2027-01-02

## 2027-01-02 語根のまとめページ6本と症例報告の解説
- root-tain・dict・ven・vid・port・ject を足して16本にした。Claude が書き、`etym_en.json` にある語は原文と照らした。Gemini など別の目での点検はまだ。
- case-report-phrases の題名・説明文を「症例報告 英語」「症例 英語」の検索に合わせ、英語での言い方の節を足した。直す前の値は 2026-10-01〜12-31 で表示39・クリック2・8.7位（「症例報告 英語」2回10.5位、「症例 英語」2回12.0位）。1月末以降に同じ画面で比べる。

## 2027-01-01 語根のまとめページ10本
- `tools/content/guide/root-*.txt`（書式は解説記事と同じ）、並びは `build.py` の `ROOT_ORDER`、一覧は `guide/roots.html`。執筆と点検は Gemini、依頼一式は Drive の `00_AI_Handoff/GEMINI_EIGO_GOKON_20270101/`。
- ビルド用データ（cmudict.txt・tagged.jsonl・wn_tagged.jsonl）は一時フォルダの掃除で消えた。今回は全体を組み直さず、`tools/apply_roots.py` で語根ページを作り、単語ページ235枚・トップ・sitemap に増えた分だけ差し込んだ。`build.py` も同じ形に直してあるが、全体のビルドは未実行。
- 語根を足す手順: root-〇.txt を置く → `ROOT_ORDER` に足す → `python3 tools/apply_roots.py`。トップの「すべての語根（○本）」の数は手で直す。tain・dict・ven・vid・port・ject は 2027-01-02 に追加済み。

## 2026-12-24 全面改善
- 語義の元データを `big/e/`（品詞つきEJDict）に変えた。古い `tools/data/ejdict.txt` は誤字と欠け（I に「私は」が無い等）が多く、もう使わない。語義は品詞ごとに分けて表示する。
- 例文は spaCy の品詞解析と和訳の一致で語義に割り当てる（`tools/examples.py`）。足りない語だけ日本語WordNetの例文を使う。書き下ろしは `examples_sense.tsv`（基本語）と `examples_igaku_2.tsv`（医学英語140語）。
- 検索: 日本語→英語、つづり間違いの候補、無い活用形の除去。ほかに音声、最近調べた単語、昼／夜モード、404ページ、発音記号の強勢位置。
- 見出し語と頻度順は `tools/content/site_words.json` に固定した。
- 残り: 例文ゼロのページが約2,600（頻度の低い語）。主要語義で例文が無いものは 1001位以降に多い（`DEBUG_GAPS` で一覧が出る）。
- 続き: 英検・TOEFL・大学受験の語で例文の無かった主要語義に、書き下ろしを約400文追加（`examples_sense.tsv`）。残りは古い用法や、ほかの語義とほぼ同じものが中心。
- 検索対象: 独自の内容（語源解説・書き下ろし例文）がある単語ページと試験リストだけ noindex を外し、sitemap に載せた（`build.py` の `indexable()`）。Search Console で反応を見て増減する。
- 解説記事: `tools/content/guide/*.txt`（書式は `build.py` の `load_guides()`）。追加したら `GUIDE_ORDER` に足す。Search Console に登録済み。
- 医学英語: `igaku_terms.txt`（診療科ごと300語。語|品詞|訳|読み|部品|英文|和訳）を足して440語にした。読みは `igaku_yomi.txt`、CMUdictに無い発音記号は `ipa_extra.txt`。一般の意味を先に出す語は `build.py` の `GENERAL`。
- 単語帳: `tango.html`＋`assets/tango.js`、データは `assets/deck/`（build.py が生成）。記録は localStorage（eigo-tango, eigo-tango-state）だけで、端末間の同期は無い。
- 読み上げの声は `search.js` の `GOOD`。Macの冗談用の声を選ばないように、一覧が届くのを待って選ぶ。テストは `tools/test-voice.cjs`、`tools/test-tango.cjs`。
- 12/25 単語の追加（約1,050語）: 医学348語を `igaku_terms.txt` に、英検準1級200・英検2級150・TOEFL200・大学受験150語を `tools/content/exam_terms.txt`（語|品詞|訳|英文|和訳。`# リストのkey` で区切る）に足した。語の選定・訳・例文・発音記号は Gemini が作り、別の Gemini が点検した。試験の級は公式の表ではなく目安。
- ビルド用データ: `DATA_DIR` には cmudict.txt・tagged.jsonl・wn_tagged.jsonl が要る。macOS では `tag_tatoeba.py` の `n_process=2` が動かないので、分割して1プロセスずつ回す。作り直すと既存ページの例文が約1,000ページ変わるので、変更前コードと変更後コードを `PYTHONHASHSEED=0` で両方ビルドし、差の出たファイルだけ反映する。
- 12/25 語源の追加（260語）: 英検準1級で未記入だった語を頻度順に260語、`tools/content/etym_ja_batch6.json` に足した（indigenous から archaic まで、累計2,835語）。Gemini が書き、別の Gemini が点検し、Claude が部品と補足を読み直した。例文が2つ以上ある188ページは noindex が外れて sitemap に載った。
  - 手順: 依頼一式は Drive の `00_AI_Handoff/GEMINI_EIGO_GOGEN_20261225/`（INSTRUCTIONS、CHECK_INSTRUCTIONS）。words_*.txt と output_*.txt を `tools/check_etym.py` で検査して JSON にする。点検役の Gemini は補足（同じ語根の語）の誤りを見落とすので、補足は必ず自分で読む。
  - 反映: 手元のデータで組み直すと例文などが変わるページがあるので、変更前と変更後の2回ビルドし、`git merge-file 今のファイル 変更前 変更後` で語源の分だけ当てる。
- 12/25 語源の追加 その2（260語）: 英検準1級の続きを頻度順に `tools/content/etym_ja_batch7.json` に足した（admittedly から adversely まで、累計3,095語）。145ページが新しく sitemap に載った。依頼一式は Drive の `00_AI_Handoff/GEMINI_EIGO_GOGEN_B7_20261225/`。
  - Gemini の点検で9語、Claude の読み直しで15語ほど直した。点検役は river と rivalry を同じ語根とした誤りなどを見落としたので、補足を自分で読む手順は続ける。
  - 反映に使ったスクリプト（mk.py 語の抽出、mkcheck.py、apply.py、merge.py、fix.py、run.sh）は `/private/tmp/claude-501/s/929150980278/scratchpad/`、ビルド用データは `/private/tmp/claude-501/s/528812391632/scratchpad/tag/`。再起動で消えることがある。run.sh は bash で動かす。
- 12/25 語源の追加 その3（196語）: 英検準1級の最後の分を `tools/content/etym_ja_batch8.json` に足した（eligibility から conspicuously まで、累計3,291語）。元の750語のリストは全語埋まった。80ページが新しく sitemap に載った。依頼一式は Drive の `00_AI_Handoff/GEMINI_EIGO_GOGEN_B8_20261225/`。
  - Gemini の点検で12語、Claude の読み直しでさらに約10語を直した。原文（`etym_en.json`）が無い語が多かったので、Gemini に語源辞典を引かせた。
  - スクリプト一式と、Drive の読み取り結果を会話ログからファイルにする grab.py は `/private/tmp/claude-501/s/909345501647/scratchpad/`。fix.py は `eiken-p1.json` と `igaku.json` の両方の単語帳を直す（語が両方に入っていることがあるため）。次のリストでは mk.py と fix.py のリスト名を替える。
- 12/25 語源の追加 その4（260語）: TOEFL の未記入456語のうち頻度の高い260語を `tools/content/etym_ja_batch9.json` に足した（classical から tundra まで、累計3,551語）。191ページが新しく sitemap に載った。依頼一式は Drive の `00_AI_Handoff/GEMINI_EIGO_GOGEN_B9_20261225/`。
  - Gemini の点検で10語、Claude の読み直しで20語を直した（重なりあり）。点検役は epic と epilogue を同じ語根とした誤りを見落とした。
  - スクリプト一式は同じ Drive フォルダの `scripts/` にも置いた（元は `/private/tmp/claude-501/s/284789429663/scratchpad/`）。次は中のセッション番号、batch9、grab.py の会話ログの場所、mk.py の語数（130ずつ→98ずつ）を替える。
  - `diff -rq` は10分近くかかる。ファイルの大きさと中身を並列で比べると14秒で済む。
- 12/25 語源の追加 その5（196語）: TOEFL の元の788語の最後の分を `tools/content/etym_ja_batch10.json` に足した（barter から facet まで、累計3,747語）。70ページが新しく sitemap に載った。依頼一式とスクリプトは Drive の `00_AI_Handoff/GEMINI_EIGO_GOGEN_B10_20261225/`（`scripts/`）。
  - Gemini の点検で14語、Claude の読み直しで約25語を直した（重なりあり）。点検役は transcript の補足（describe の綴りは scrib）などを見落とした。
  - Gemini の画面は、開いて8秒ほど待つと Chat / Task の切り替えが出る。送る前に Task になっているかを画面で見る。
- 12/25 語源の追加 その6（260語）: 12/25に足した試験語（大学受験・英検2級・準1級・TOEFL）の未記入586語のうち、頻度の高い260語を `tools/content/etym_ja_batch11.json` に足した（jealous から temperament まで、累計4,007語）。245ページが新しく sitemap に載った。依頼一式とスクリプトは Drive の `00_AI_Handoff/GEMINI_EIGO_GOGEN_B11_20261225/`（`scripts/`）。
  - Gemini の点検で15語、Claude の読み直しで36語を直した（重なりあり）。点検役は desolate と isolate（語源は「島」）、recycle と circle を同じ語根とした誤りを見落とした。
  - `mk.py` は単語帳から未記入語を拾う形に直した（`mk.py フォルダ名 件数`）。自分の直しは `mine.py` に分けた。`fix.py` は5つの単語帳すべてを直す（merge.py が単語帳で「衝突」と出すのは正常で、fix.py が作り直す）。`cmpdir.py` はビルド結果の差を調べる。
  - 次に使うときは、scripts を新しい scratchpad に写し、セッション番号・batch11・grab.py の会話ログの場所・`mine.py` の中身・w.cjs の語を替える。output_2 の書き手が意味を（ ）で書いてきたので、「 」に直してから検査した。
  - ビルドは1回約3分半かかる。変更前のビルドは Gemini の執筆中に裏で済ませておく。
- 12/25 語源の追加 その7（260語）: 同じ試験語の続きを頻度順に `tools/content/etym_ja_batch12.json` に足した（fusion から allude まで、累計4,267語）。153ページが新しく sitemap に載った。依頼一式とスクリプトは Drive の `00_AI_Handoff/GEMINI_EIGO_GOGEN_B12_20261225/`（`scripts/`、テスト用の srv.py も入れた）。
  - Gemini の点検で13語、Claude の読み直しで15語を直した（重なり3語）。点検役は derivative の補足の river（rivus ではなく ripa が元）を今回は見つけた。
  - 前回のビルド結果（`new`）は次の回の「変更前」（`base`）にそのまま使える。`cp -Rc 前回/new 今回/base` と `今回/new` を作れば、ビルドは1回で済む（build.py や元データを変えていないときだけ）。今回の分は `/private/tmp/claude-501/s/165550264988/scratchpad/new`。
  - Gemini の利用上限に、12/25 の点検の終わりで達した（23:56 に解除の表示）。
- 12/26 語源の追加 その8（66語）: 試験語の最後の分を `tools/content/etym_ja_batch13.json` に足した（atrocity から jubilant まで、累計4,333語）。35ページが新しく sitemap に載った。これで大学受験・英検2級・準1級・TOEFL の単語帳は全語埋まった。依頼一式とスクリプトは Drive の `00_AI_Handoff/GEMINI_EIGO_GOGEN_B13_20261226/`（`scripts/`）。
  - 66語とも英語の原文（`etym_en.json`）が無かったので、依頼文に「全語を語源辞典で引く」と書き足した。Gemini の点検で5語、Claude の読み直しで13語を直した（重なり2語）。
  - ビルド結果は `/private/tmp/claude-501/s/891226034957/scratchpad/new`。次の回の「変更前」に使える。
  - `scripts/mk.py` の対象リストには igaku を足してある。次に使うときに替えるのは、セッション番号、batch13、grab.py の会話ログの場所、mine.py の中身、w.cjs の語。grab.py に渡す名前は Drive の読み取り結果の title（`corrections_1.txt` など）に合わせる。
- 12/26 語源の追加 その9（医学英語260語）: 医学英語の未記入616語のうち頻度の高い260語を `tools/content/etym_ja_batch14.json` に足した（surgery から cyanotic まで、累計4,593語）。医学英語のページは前から sitemap に載っているので、sitemap は変わらない。依頼一式とスクリプトは Drive の `00_AI_Handoff/GEMINI_EIGO_GOGEN_B14_20261226/`（`scripts/`）。
  - 依頼文に、医学用語の部品・人名・略語の書き方と、訳の医学的な正しさの点検を足した。Gemini の点検で40語、Claude の読み直しで約50語を直した（重なりあり）。
  - Gemini の指摘で訳も3語直した（`igaku_terms.txt`）: clearance は「クリアランス、除去率」、anorexia は「食欲不振、食欲欠如」、crackle は「断続性ラ音、湿性ラ音」。
  - colon（結腸）は句読点の colon と別の語（ギリシャ語 kólon と kôlon）。残りの語で結腸の部品を書くときも kólon にする。
  - ビルド結果は `/private/tmp/claude-501/s/376430793509/scratchpad/new`。次の回の「変更前」に使える。スクリプトは scratchpad に残った版ではなく、必ず Drive の `scripts/` の版を写す（今回、古い mk.py で一度止まった）。
  - `scripts/mk.py` の依頼文のもとは B14 の医学向けに替えてある。次に替えるのは、セッション番号（376430793509）、batch14、grab.py の会話ログの場所、mine.py の中身、w.cjs の語。
- 12/26 語源の追加 その10（医学英語260語）: 医学英語の続きを頻度順に `tools/content/etym_ja_batch15.json` に足した（cystitis から prostatitis まで、累計4,853語）。依頼一式とスクリプトは Drive の `00_AI_Handoff/GEMINI_EIGO_GOGEN_B15_20261226/`（`scripts/`）。
  - 260語とも英語の原文が無く、依頼文に「1語ずつ語源辞典で引く」と足した。Gemini の点検で16語、Claude の読み直しで36語を直した（重なりあり）。訳の直しは無し。
  - ビルド結果は `/private/tmp/claude-501/s/790178446789/scratchpad/new`。次の回の「変更前」に使える。次に替えるのは、セッション番号（790178446789）、batch15、grab.py の会話ログの場所、mine.py の中身、w.cjs の語。
  - 裏で動かした組み直しをやり直すときは、`pgrep -f "[P]ython new/tools/build.py"` で止まったのを確かめてから `new` を消す。zsh では `for p in $P` が複数行を分けない。
- 以下は以前の記録。`tools/data/` の辞書・試験リスト・語源を使う説明は古い。

## 進捗
- 例文: Tatoebaに例文が無かった受験リスト語448語すべてに、書き下ろしの例文を1つずつ追加した。
  データは `tools/content/examples_extra_*.tsv`（語・英文・和訳のタブ区切り）。`tools/build.py` の `load_examples_extra()` が読み、Tatoeba例文が3つに満たない語に補う。出典リンクは付かない。about.html に一文追記済み。
- 語源の日本語解説: `tools/content/etym_ja_batch3.json` に260語、続けて `etym_ja_batch4.json` に260語を追加（累計2388語）。大学受験・英検2級リストのうち頻度の高い順。batch4 は eventually から prescribe まで。

- 例文の配置を英和辞典式に変更した（本人の指示）。語義ごとに、和訳がその語義の言葉を含む例文をTatoebaの候補から探して語義の直下に1文置く。合う語義が見つからなかった例文は下の「その他の例文」に残す。
  実装は `tools/build.py` の `sense_keys()` `match_sense()`。例文のある12,075ページのうち9,867ページで語義の下に例文が付いた。
- 2026-10-13 にコミットして公開済み（batch4 も同日に公開）。

## 2026-10-15 医学英語リスト追加（10/15コミット・公開済み）
- 脳転移の放射線治療後嚢胞の症例報告(J Neurosurg Case Lessons CASE22462)から医学語140語を拾い、`tools/data/igaku_words.json` と build.py の EXAM_LISTS に「医学英語」リストとして追加。`list/igaku.html` ができ、新規ページ132語(15065→15197)。
- EJDict に無い語・医学の意味が無い語(necrosis=壊疽だけ等)は `tools/data/ejdict_extra.txt` 末尾に語義を足した。
- 新しい語には例文と語源がまだ無い。論文の文は転載しない（自作例文を examples_extra に足す）。
- 10/15 続き: 例文ゼロだった126語と、医学の意味の例文が無かった11語(tumor, resonance, weighted, enhancement 等)に書き下ろし例文137文を `tools/content/examples_extra_4.tsv` に追加。137文すべて語義の直下に付いた。
  語義に合わなかった語のため、ejdict_extra.txt に lesion=病変、parietal=頭頂の、inhibitor=阻害薬、palliative=緩和的な を追記。10/15 push・公開済み。
- 10/15 続き2: 医学英語の語源解説138語を `tools/content/etym_ja_igaku.json` に追加（radiation・symptomは既存なので140語すべて埋まった）。ビルド・コミット済み、push は未実施。
  由来が確かでない語（temporal・shunt・sentinel・esophagus）は本文で「はっきりしない」と書いた。dexamethasone は化学名の略なので parts なし。
  （その後 origin/main と一致しているのを確認。push 済み。）
- 10/15 続き3: 大学受験・英検2級リストで語源が未記入だった49語を `tools/content/etym_ja_batch5.json` に追加（累計2575語、このリストは全語埋まった）。scatter は由来はっきりしないと書いた。ビルド・コミット・push 済み（10/15公開）。

## 決定事項と理由
- 語義との照合は取りこぼしより誤りを避ける方に倒した。漢字1文字の動詞は活用形まで一致したときだけ採る（「運ぶ」に「運転」の文が付くのを防ぐため）。
- 例文の追加先は受験リスト語を優先した。受験生が調べに来る語で例文が空なのがいちばん困るため。
- 語源は「分解できる語は parts、意味の移り変わりは → でつなぐ、由来不明は不明と書く」という既存の書き方を踏襲。

## 次のタスク
- 語源の残り（次はここ）: 医学英語（igaku）の最後の96語を batch16 として足す（`mk.py フォルダ名 96`、48語ずつ）。これで全単語帳の語源が埋まる。手順は「その10」と同じで、訳の医学的な正しさも Gemini の点検に入れる。
- 例文の残り: 受験リスト以外で例文ゼロのページが約2,990。例文が1〜2個しかないページは約3,450。
- アプリ版（sakutto-eiwa、`EXPORT_DB`）には書き下ろし例文をまだ入れていない。examplesテーブルの tid が必須かを確認してから対応。

## 未確認事項
- 語義と例文の照合は機械的なので、ずれた例文が付いている語が残っているはず。気づいた語があれば、その語義の言葉と例文の和訳を見て `sense_keys()` の規則を足す。
- アプリ版は語義ごとの例文に未対応（従来どおり語ごとに3文）。

## 気づいた点（未対応）
- 10/8のOGP追加は生成後のHTMLに直接書かれていて、再ビルドで消える状態だった。今回 `build.py` の `seo_head()` に取り込んだ（トップのJSON-LDの閉じ括弧欠けも直した）。
- 頻度順位は同数の語の並びがビルドごとに少し入れ替わる（setの順序依存）。`list/rank-*.html` と sitemap に数行の差分が出るのはこのため。直すなら `(-回数, 語)` で並べる。
