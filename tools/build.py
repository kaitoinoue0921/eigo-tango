#!/usr/bin/env python3
"""英和辞書サイトの静的ビルド。 python3 tools/build.py

データ:
  big/e/*.json（EJDict-hand、品詞つき） … 語義（tools/senses.py が読む。古い tools/data/ejdict.txt は誤字と欠けが多いので使わない）
  tools/content/site_words.json      … 見出し語（頻度順）と試験リスト
  Tatoeba (CC BY 2.0 FR)            … 例文と出現頻度
  CMUdict (BSD系)                   … 発音
環境変数 BASE_URL で sitemap / canonical の絶対URLを切り替える(独自ドメイン取得後)。
"""
import os, re, json, html, shutil, sys, bisect
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import examples, senses as senses_mod
from senses import MINOR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "tools", "content")
DATA = os.environ.get("DATA_DIR") or os.path.join(ROOT, "tools", "data")   # cmudict.txt と tagged.jsonl
OUT = ROOT
BASE_URL = os.environ.get("BASE_URL", "https://kaitoinoue0921.github.io/eigo-tango").rstrip("/")
SITE = "サクッと英和"
VER = "?v=20261224d"     # style.css・search.js を変えたら上げる（word.html も）
THEME = """<script>try{var t=localStorage.getItem('eigo-theme');if(t)document.documentElement.dataset.theme=t}catch(e){}</script>
"""
MAX_EX = 3
SHOWN = 16     # はじめから見せる語義の数（残りは折りたたむ）

esc = html.escape

# ---------- 辞書 ----------
def fmt_sense(t):
    t = re.sub(r"^\([0-9]\)(?=[《…])", "", t)
    t = esc(t, quote=False).replace("《", "<span class='n'>《").replace("》", "》</span>")
    t = re.sub(r"『([^』]*)』", r"<b>\1</b>", t)
    return t.replace("~", "〜").replace(",", "、")

def key_terms(senses):
    """要点に出す訳語（『』で示された核の訳語）。"""
    terms = []
    for s in senses:
        if "base" in s or MINOR.search(s["text"]) or s["pos"] == "略語": continue
        for t in re.findall(r"『([^』]+)』", re.sub(r"《[^》]*》", "", s["text"])):
            t = t.strip(" …")
            if t and t not in terms and re.search(r"[぀-ヿ一-鿿]", t) and not re.fullmatch(r"[名動形副]", t):
                terms.append(t)
    return terms

def gloss(t):
    t = re.sub(r"《[^》]*》|〈[^〉]*〉|[『』]", "", t)
    return re.split(r"[;,、]", re.sub(r"\([^)]*\)", "", t).strip(" …をにの,;") or t)[0].strip()[:40]

def summarize(w, senses, all_senses, depth=0):
    out = []
    for s in senses:
        if "base" in s and depth == 0 and not any("の" in o for o in out):
            b = all_senses.get(s["base"])
            m = "、".join(summarize(s["base"], b, all_senses, 1).split("、")[:2]) if b else ""
            out.append(gloss(s["text"]) + (f"（{m}）" if m else ""))
    terms = key_terms(senses)
    out += terms[:5 - len(out)]
    return "、".join(out) or next((g for g in (gloss(s["text"]) for s in senses) if g), "")

# ---------- 語義と例文の対応づけ ----------
# 1文字だけでは語義の決め手にならない、ありふれた漢字
WEAK_KANJI = set("人物事者方目手上下中出来行見言思大小本時間気何分自的性化用所内外前後高長新古多少同日月年一二三生地心力体合取付入立持")

_ROWS = ["かきくけこい", "がぎぐげごい", "さしすせそ", "たちつてとっ", "なにぬねのん", "ばびぶべぼん",
         "まみむめもん", "らりるれろっ", "わいうえおっ"]
_KJ = "一-鿿々"

def _term_key(term):
    """語義の1語から (正規表現, 重み) を作る。決め手にならない語は None。"""
    if re.fullmatch(f"[{_KJ}]{{2,}}", term):                       # 断念 / 立候補
        return re.escape(term), len(term) * 2
    m = re.fullmatch(f"([{_KJ}]+)([ぁ-ん]+)", term)
    if m:
        stem, oku = m.groups()
        if len(stem) >= 2:                                         # 断念する / 継続する
            return re.escape(stem), len(stem) * 2
        if stem in WEAK_KANJI: return None
        c = oku[0]                                                 # 走る / 急ぐ / 支える / 高い
        nxt = "いくかさけ" if oku == "い" else next((r for r in _ROWS if c in r), c)
        if len(oku) > 1: nxt = c                                   # 支える→支え、捨てる→捨て
        return f"(?<![{_KJ}]){stem}[{nxt}]", 2
    if re.fullmatch(f"[{_KJ}]", term):                             # 春 / 熊 など1文字の名詞
        return (f"(?<![{_KJ}]){term}(?![{_KJ}])", 1) if term not in WEAK_KANJI else None
    if re.search(f"[{_KJ}]", term):                                # 売り方 / 走り去る / 持って行く
        t = re.sub(r"[るうくすつむぐぶぬい]$", "", term) if re.search(r"[ぁ-ん]$", term) else term
        return (re.escape(t), len(t)) if len(t) >= 3 else None
    if re.fullmatch(r"[ァ-ヶー]{2,}", term):                        # クマ / ばね は前後に同じ文字種が続かないこと
        return f"(?<![ァ-ヶー]){re.escape(term)}(?![ァ-ヶー])", len(term)
    if re.fullmatch(r"[ぁ-ん]{4,}", term):
        stem = re.sub(r"(する|である|な|に|い|る|う|く|す|つ|む)$", "", term)
        return (re.escape(stem), len(stem)) if len(stem) >= 3 else None
    return None

def sense_keys(block, kanji=None):
    """語義の日本語から、和訳に出てきそうな手がかり（正規表現と重み）を取り出す。kanji は 読み → 漢字（いす → 椅子）。"""
    t = re.sub(r"《[^》]*》|〈[^〉]*〉|\([^)]*\)|（[^）]*）", " ", block)
    t = re.sub(r"[『』…]", "", t)
    keys = {}
    for term in re.split(r"[,;、，；/\s・]+", t):
        term = re.sub(r"^[をにがとでへの]+", "", term.strip())
        k = _term_key(term) if term else None
        if term and re.fullmatch("[ぁ-ん]{2,}", term):      # いす: 漢字の表記でも、前後が仮名の並びに紛れない形でも探す
            alt = [re.escape(x) for x in (kanji or {}).get(term, ())]
            alt.append(f"(?<![ぁ-ん]){term}(?=[にをはがのでともへ。、？！])")
            keys["|".join(alt)] = 3
        if k: keys[k[0]] = max(keys.get(k[0], 0), k[1])
    return [(re.compile(rx), wt) for rx, wt in keys.items()]

# ---------- カタカナ語 ----------
def load_kata():
    d = {}
    for line in open(os.path.join(ROOT, "tools", "katakana.tsv"), encoding="utf-8"):
        w, k = line.rstrip("\n").split("\t")
        d[w] = k.split(",")
    return d
KATA_WORDS = {}

# ---------- 受験（英検準1級など）向けの追加見出し語 ----------
# Tatoebaの出現頻度だけでは、受験生が調べたい硬い語彙（評論文語彙など）が
# 収録から漏れる。専用リスト(tools/data/*_words.json: [{"word","note"}])に
# ある語は、頻度フィルタを通らなくても見出し語として追加する。
EXAM_LISTS = [
    {"key": "eiken-p1", "label": "英検準1級",
     "title": "英検準1級レベルの単語", "desc": "英検準1級の読解・語彙問題に出てきそうな単語をまとめました。"},
    {"key": "eiken-2", "label": "英検2級",
     "title": "英検2級レベルの単語", "desc": "英検2級の読解・語彙問題に出てきそうな単語をまとめました。"},
    {"key": "toefl", "label": "TOEFL",
     "title": "TOEFLレベルの単語", "desc": "TOEFLの講義・学術文献でよく使われるアカデミックな単語をまとめました。"},
    {"key": "juken", "label": "大学受験",
     "title": "大学受験英語の単語", "desc": "共通テスト〜MARCH・地方国公立レベルの長文読解に出てきそうな単語をまとめました。"},
    {"key": "igaku", "label": "医学英語",
     "title": "医学英語の単語", "desc": "医学論文・症例報告を読むときに出てくる単語をまとめました。"},
]

# ---------- 発音 ----------
ARPA = {"AA":"ɑ","AE":"æ","AH":"ʌ","AO":"ɔ","AW":"aʊ","AY":"aɪ","EH":"ɛ","ER":"ɚ","EY":"eɪ","IH":"ɪ","IY":"i",
        "OW":"oʊ","OY":"ɔɪ","UH":"ʊ","UW":"u","B":"b","CH":"tʃ","D":"d","DH":"ð","F":"f","G":"ɡ","HH":"h",
        "JH":"dʒ","K":"k","L":"l","M":"m","N":"n","NG":"ŋ","P":"p","R":"r","S":"s","SH":"ʃ","T":"t",
        "TH":"θ","V":"v","W":"w","Y":"j","Z":"z","ZH":"ʒ"}
VOWEL = {"AA","AE","AH","AO","AW","AY","EH","ER","EY","IH","IY","OW","OY","UH","UW"}
ONSET = {tuple(x.split()) for x in ("P R,B R,T R,D R,K R,G R,F R,TH R,SH R,P L,B L,K L,G L,F L,S L,S P,S T,S K,S M,S N,S W,T W,D W,K W,G W,HH W,S F,"
         "S P R,S T R,S K R,S P L,S K W,P Y,B Y,K Y,F Y,V Y,M Y,HH Y,G Y,S P Y,S K Y").split(",")}
def to_ipa(phones):
    """CMUdictの音素列をIPAに。強勢記号は母音の直前ではなく、音節の頭に置く。"""
    seq = [re.fullmatch(r"([A-Z]+)([012])?", p).groups() for p in phones]
    if sum(b in VOWEL for b, _ in seq) <= 1: seq = [(b, "0" if st == "0" else None) for b, st in seq]
    marks, last = {}, -1
    for i, (b, st) in enumerate(seq):
        if b not in VOWEL: continue
        if st in ("1", "2"):
            k = i
            if last < 0: k = 0
            else:
                while k - 1 > last and seq[k-1][0] != "NG" and (k == i or tuple(x[0] for x in seq[k-1:i]) in ONSET): k -= 1
            marks[k] = "ˈ" if st == "1" else "ˌ"
        last = i
    out = ""
    for i, (b, st) in enumerate(seq):
        out += marks.get(i, "") + ("ə" if b == "AH" and st == "0" else ARPA[b])
    return out

def load_cmu():
    d = {}
    for line in open(os.path.join(DATA, "cmudict.txt"), encoding="latin-1"):
        parts = line.split("#")[0].split()
        if len(parts) < 2 or "(" in parts[0]: continue
        if all(re.fullmatch(r"[A-Z]+[012]?", p) for p in parts[1:]): d[parts[0]] = to_ipa(parts[1:])
    return d

# ---------- 活用形 ----------
def forms(w):
    """例文の中で見出し語に印を付けるための、ゆるい活用形の集合。"""
    f = {w + "s", w + "ed", w + "ing", w + "es", w + "er", w + "est", w + w[-1] + "ed", w + w[-1] + "ing"}
    if w.endswith("e"): f |= {w + "d", w[:-1] + "ing", w + "r", w + "st"}
    if w.endswith("y"): f |= {w[:-1] + "ies", w[:-1] + "ied", w[:-1] + "ier", w[:-1] + "iest"}
    return f

def real_forms(w, pos, attested):
    """検索で引ける活用形。品詞に合うものだけを作る（sequelaed のような無い形を出さない）。"""
    f = set(); double = re.search(r"[^aeiou][aeiou][bdgklmnprtvz]$", w)
    one = len(re.findall(r"[aeiouy]+", w)) == 1
    es = w.endswith(("s", "x", "z", "ch", "sh")); y = w.endswith("y") and w[-2:-1] not in "aeiou"
    if "名詞" in pos or "動詞" in pos: f.add(w[:-1] + "ies" if y else w + "es" if es else w + "s")
    if "動詞" in pos:
        if w.endswith("e"): f |= {w + "d", w[:-1] + "ing" if not w.endswith(("ee", "oe", "ye")) else w + "ing"}
        elif y: f |= {w[:-1] + "ied", w + "ing"}
        else:
            if not (double and one): f |= {w + "ed", w + "ing"}
            if double: f |= {x for x in (w + w[-1] + "ed", w + w[-1] + "ing") if one or x in attested}
    if "形容詞" in pos or "副詞" in pos:
        b = w[:-1] if w.endswith("e") else w[:-1] + "i" if y else w + w[-1] if double and one else w
        f |= {x for x in (b + "er", b + "est") if x in attested}
    if "名詞" in pos:
        for a, z in (("a", "ae"), ("sis", "ses"), ("us", "i"), ("um", "a"), ("oma", "omata")):
            if w.endswith(a) and w[:-len(a)] + z in attested: f.add(w[:-len(a)] + z)
    return f

TOK = re.compile(r"[a-z]+(?:'[a-z]+)?")

def main():
    KATA_WORDS.update(load_kata())
    site = json.load(open(os.path.join(CONTENT, "site_words.json"), encoding="utf-8"))
    order = list(site["order"]); n_rank = len(order)
    load_med()
    for w in MED:
        site["exam"]["igaku"].setdefault(w, "、".join(MED[w]["terms"]))
        if w not in order: order.append(w)     # 頻度順には入れない（new）
    for w, m in load_exam_terms().items():
        site["exam"][m["key"]].setdefault(w, "・".join(m["terms"]))
        if w not in order: order.append(w)
    cmu = load_cmu()
    S, ipa2, big = senses_mod.load_senses(order, site["exam"]["igaku"])
    for w, m in MED.items():       # 元の辞書に医学の訳が無い語に足す
        have = "".join(q["text"] for q in S[w]); miss = [t for t in m["terms"] if t not in have.replace("『", "").replace("』", "")]
        if m["terms"][0] in miss or not S[w]:
            q = dict(pos=m["pos"], tags=[], text="『" + m["terms"][0] + "』" + "".join("," + t for t in m["terms"][1:]))
            S[w].insert(len(S[w]) if w in GENERAL else 0, q)
    for w, m in load_exam_terms().items():   # 辞書に語義が無い語だけ、書いた訳を使う
        if not S[w]: S[w].append(dict(pos={"名": "名詞", "形": "形容詞", "動": "動詞", "副": "副詞"}[m["pos"]], tags=[], text="『" + m["terms"][0] + "』" + "".join("," + t for t in m["terms"][1:])))
    ipa_x = dict(l.split() for l in open(os.path.join(CONTENT, "ipa_extra.txt"), encoding="utf-8"))
    cand = examples.load([os.path.join(DATA, f) for f in ("tagged.jsonl", "wn_tagged.jsonl")], set(order))
    attested = set()
    for line in open(os.path.join(DATA, "tagged.jsonl"), encoding="utf-8"):
        attested.update(t[0].lower() for t in json.loads(line)[3])
    irr = json.load(open(os.path.join(ROOT, "big/irr.json"), encoding="utf-8"))
    attested |= set(irr)
    form_of = {}
    pages = set(order)
    for f, b in irr.items():
        if b in pages and f not in pages and re.fullmatch("[a-z]+", f): form_of[f] = b
    for w in order:
        for f in real_forms(w, {s["pos"] for s in S[w] if "base" not in s}, attested):
            if f not in pages and "e" not in big.get(f, {}): form_of.setdefault(f, w)
    words = {}
    for n, w in enumerate(order, 1):
        kj = defaultdict(list)
        for j in big.get(w, {}).get("j", []):
            if len(j) > 1 and j[1]: kj[j[1]].append(j[0])
        sx, rest = examples.assign(w, S[w], cand.get(w, []), lambda t: sense_keys(t, kj), MAX_EX)
        exam = [(sp["key"], sp["label"], site["exam"][sp["key"]][w]) for sp in EXAM_LISTS if w in site["exam"][sp["key"]]]
        ipa = cmu.get(w) or ipa_x.get(w)
        if not ipa and w in ipa2: ipa = ipa2[w].replace("(:)", "").replace(":", "ː")
        words[w] = dict(w=w, rank=n, new=n > n_rank, senses=S[w], sx=sx, rest=rest, ipa=ipa, summary=summarize(w, S[w], S),
                        terms=key_terms(S[w]), exam=exam)
    if os.environ.get("DEBUG_GAPS"):    # 核の訳語（『』）なのに例文が無い語義の一覧
        own = load_examples_extra()
        with open(os.environ["DEBUG_GAPS"], "w", encoding="utf-8") as f:
            for w in order:
                x = words[w]
                for k, q in enumerate(x["senses"][:SHOWN]):
                    if k in x["sx"] or "base" in q or any(max((wt for rx, wt in sense_keys(q["text"]) if rx.search(j)), default=0) for _, j in own.get(w, [])): continue
                    f.write(f'{x["rank"]}\t{w}\t{q["pos"]}\t{k}\t{"核" if "『" in re.sub("《[^》]*》", "", q["text"]) else ""}\t{q["text"]}\t{sum(map(len, x["sx"].values())) + len(x["rest"])}\n')
        return
    if os.environ.get("EXPORT_DB"):
        export_db(os.environ["EXPORT_DB"], words, form_of)
        return
    build_site(words, form_of, len(big))

# ---------- アプリ用SQLite ----------
def export_db(path, words, form_of):
    import sqlite3
    if os.path.exists(path): os.remove(path)
    db = sqlite3.connect(path)
    db.executescript("""
    create table words(word text primary key, rank integer, ipa text, summary text, terms text, senses text, etym text, kana text, etym_ja text, pos text);
    create table examples(word text, en text, ja text, tid integer, sense integer);
    create index ex_w on examples(word);
    create table idx(term text, word text, kind integer);   -- kind 0=見出し 1=活用形 2=カタカナ
    create index idx_t on idx(term);
    create table exam(word text, list_key text, label text, note text);
    create index exam_w on exam(word);
    create index exam_k on exam(list_key);
    create table exam_lists(list_key text primary key, label text, title text, desc text, sort integer);
    """)
    for i, spec in enumerate(EXAM_LISTS):
        db.execute("insert into exam_lists values(?,?,?,?,?)",
                   (spec["key"], spec["label"], spec["title"], spec["desc"], i))
    kata = load_kata()
    et = json.load(open(os.path.join(CONTENT, "etym_en.json"), encoding="utf-8"))
    for w, x in words.items():
        pos = json.dumps([q["pos"] for q in x["senses"][:40]], ensure_ascii=False)
        senses = json.dumps([[q["text"]] for q in x["senses"][:40]], ensure_ascii=False)
        e = re.sub(r"\s+", " ", et.get(w, "")).strip()
        if len(e) > 700:
            cut = e[:700]; e = cut[:cut.rfind(". ") + 1] if ". " in cut[300:] else cut.rstrip() + "…"
        db.execute("insert into words values(?,?,?,?,?,?,?,?,?,?)",
                   (w, x["rank"], x["ipa"], x["summary"], "、".join(x["terms"][:6]), senses, e, "・".join(kata.get(w, [])),
                    json.dumps(load_etym_ja()[w], ensure_ascii=False) if w in load_etym_ja() else "", pos))
        for k, l in [*x["sx"].items(), (-1, x["rest"])]:
            for c in l: db.execute("insert into examples values(?,?,?,?,?)", (w, c[1], c[2], 0 if c[0][0] == "W" else int(c[0]), k))
        db.execute("insert into idx values(?,?,0)", (w, w))
        for k in kata.get(w, []):
            db.execute("insert into idx values(?,?,2)", (k, w))
        for key, label, note in (x.get("exam") or []):
            db.execute("insert into exam values(?,?,?,?)", (w, key, label, note))
    for f, b in form_of.items():
        if b in words: db.execute("insert into idx values(?,?,1)", (f, b))
    db.commit(); db.execute("vacuum"); db.close()
    print("exported", path, os.path.getsize(path) // 1024, "KB")

# ---------- HTML ----------
# トップ・about・privacy に付けるOGPと構造化データ（単語ページには付けていない）
SEO_PAGES = ("", "about.html", "privacy.html")
def seo_head(title, desc, canon, is_top, ld=None):
    if ld: pass
    elif is_top:
        ld = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE, "url": BASE_URL + "/",
              "inLanguage": "ja", "description": desc}
    else:
        ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": canon, "inLanguage": "ja",
              "isPartOf": {"@type": "WebSite", "name": SITE, "url": BASE_URL + "/"}}
    return f"""
<!-- seo-boost -->
<meta name="theme-color" content="#14532d">
<meta property="og:type" content="{'website' if is_top else 'article'}">
<meta property="og:site_name" content="{SITE}">
<meta property="og:locale" content="ja_JP">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canon)}">
<meta property="og:image" content="{BASE_URL}/assets/ogp.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>"""

INDEXED = set()
def indexable(x):
    """検索に出す単語ページ: 医学英語と、日本語の語源解説がある語。どちらも例文が2文以上あるもの。"""
    w = x["w"]
    n = sum(map(len, x["sx"].values())) + len(x["rest"]) + len(load_examples_extra().get(w, [])) + len(load_examples_sense().get(w, []))
    return any(k == "igaku" for k, _, _ in x["exam"]) and n >= 1 or n >= 2 and w in load_etym_ja()

# ---------- 解説記事（tools/content/guide/*.txt） ----------
GUIDE_ORDER = ["case-report-phrases", "lesion-mass-nodule", "imaging-findings", "present-complain-history",
               "ectomy-otomy-ostomy", "itis-osis-oma", "organ-roots", "irregular-plurals"]
# 語根のまとめ（tools/content/guide/root-*.txt）。一覧は guide/roots.html
ROOT_ORDER = ["root-spect", "root-duc", "root-cap", "root-mit", "root-fer", "root-vert", "root-pos", "root-ced", "root-fac", "root-sta", "root-tain", "root-dict", "root-ven", "root-vid", "root-port", "root-ject"]
GUIDE_KINDS = [
    ("index", "医学英語の解説", "症例報告の表現、画像所見、語尾と語根、似た言葉の使い分けなど、医学英語をパターンで覚えるための解説です。",
     '<a href="../list/igaku.html">医学英語の単語一覧を見る</a>', "英語の学習のための解説です。診断や治療の判断には使わないでください。例文は当サイトで書いたものです。"),
    ("roots", "語根で覚える英単語", "spect（見る）、duct（導く）など、同じ語根を持つ英単語を、分け方と意味のつながりでまとめて覚えるためのページです。",
     '<a href="index.html">医学英語の解説を見る</a>', "語源には複数の説がある語もあります。例文は当サイトで書いたものです。"),
]
def guides_of(kind): return {s: g for s, g in load_guides().items() if (s in ROOT_ORDER) == (kind == "roots")}
_GUIDE = {}
def load_guides():
    """## 見出し / | 表 | / - 箇条書き / > 英文 | 和訳 / ! 注意 / ? 問題 | 答え / [[単語]]・[[表記|見出し語]] は単語ページへのリンク"""
    if not _GUIDE:
        for slug in GUIDE_ORDER + ROOT_ORDER:
            g = {"body": [], "words": []}
            for line in open(os.path.join(CONTENT, "guide", slug + ".txt"), encoding="utf-8").read().split("\n"):
                m = re.match(r"(title|desc|date|lead): (.*)", line)
                if m and not g["body"]: g[m[1]] = m[2]
                elif line.strip():
                    g["body"].append(line)
                    for t in re.findall(r"\[\[([^\]]+)\]\]", line):
                        w = t.split("|")[-1].lower()
                        if w not in g["words"]: g["words"].append(w)
            _GUIDE[slug] = g
    return _GUIDE

def guide_html(g, words):
    def inl(t):
        def link(m):
            a, _, b = m[1].partition("|"); w = (b or a).lower()
            return f'<a href="../w/{w}.html">{a}</a>' if w in words else a
        return re.sub(r"\[\[([^\]]+)\]\]", link, esc(t, quote=False))
    out, i, L = [], 0, g["body"]
    def cells(l): return [c.strip() for c in re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", "[[\\1\x00\\2]]", l).strip("| ").split(" | ")]
    while i < len(L):
        k = L[i][:2]; j = i
        while j < len(L) and L[j][:2] == k: j += 1
        block = L[i:j]
        if L[i].startswith("## "):
            out.append(f"<h2>{inl(L[i][3:])}</h2>"); i += 1; continue
        if k == "| ":
            rows = [[inl(c.replace("\x00", "|")) for c in cells(l)] for l in block]
            out.append('<div class="tw"><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in rows[0]) + "</tr></thead><tbody>" +
                       "".join("<tr>" + "".join(f"<td>{c}</td>" for c in x) + "</tr>" for x in rows[1:]) + "</tbody></table></div>")
        elif k == "> ":
            out.append('<ul class="ex">' + "".join('<li><p class="en">{}</p><p class="ja">{}</p></li>'.format(*map(inl, l[2:].rsplit(" | ", 1))) for l in block) + "</ul>")
        elif k == "- ": out.append("<ul>" + "".join(f"<li>{inl(l[2:])}</li>" for l in block) + "</ul>")
        elif k == "! ": out += [f'<p class="note">{inl(l[2:])}</p>' for l in block]
        elif k == "? ":
            out.append('<ol class="quiz">' + "".join('<li>{}<details><summary>答えを見る</summary><p>{}</p></details></li>'.format(*map(inl, l[2:].split(" | ", 1))) for l in block) + "</ol>")
        else:
            out.append(f"<p>{inl(L[i])}</p>"); i += 1; continue
        i = j
    return "\n".join(out)

def build_guides(words):
    shutil.rmtree(os.path.join(OUT, "guide"), ignore_errors=True)
    for top, t, d, more, note in GUIDE_KINDS:
        G = guides_of(top)
        for slug, g in G.items():
            path = f"guide/{slug}.html"
            ld = {"@context": "https://schema.org", "@type": "Article", "headline": g["title"], "description": g["desc"], "datePublished": g["date"],
                  "inLanguage": "ja", "url": f"{BASE_URL}/{path}", "image": f"{BASE_URL}/assets/ogp.png", "publisher": {"@type": "Organization", "name": SITE}}
            h = head(f'{g["title"]} | {SITE}', g["desc"], path, seo_head(g["title"], g["desc"], f"{BASE_URL}/{path}", False, ld))
            h += f'<article class="guide"><p class="crumb"><a href="../index.html">トップ</a> › <a href="{top}.html">{t}</a></p>\n<h1>{esc(g["title"])}</h1>\n'
            h += f'<p class="small">{g["date"].replace("-", "/")} 公開</p>\n<p class="lead">{esc(g["lead"])}</p>\n' + guide_html(g, words)
            h += '\n<h2>ほかの解説</h2>\n<ul class="gl">' + "".join(f'<li><a href="{s}.html">{esc(o["title"])}</a></li>' for s, o in G.items() if s != slug) + "</ul>\n"
            h += f'<p class="small">{note}</p></article>\n' + foot("../")
            write(path, h)
        h = head(f"{t} | {SITE}", d, f"guide/{top}.html", seo_head(t, d, f"{BASE_URL}/guide/{top}.html", False))
        h += f'<article class="guide"><p class="crumb"><a href="../index.html">トップ</a> › {t}</p><h1>{t}</h1><p class="lead">{d}</p>\n<ul class="gl">'
        h += "".join(f'<li><a href="{s}.html">{esc(g["title"])}</a><p>{esc(g["desc"])}</p></li>' for s, g in G.items())
        h += f'</ul>\n<p>{more}</p></article>\n' + foot("../")
        write(f"guide/{top}.html", h)
        INDEXED.update([f"guide/{top}.html"] + [f"guide/{s}.html" for s in G])

# ---------- 医学英語（tools/content/igaku_terms.txt: 語|品詞|訳|読み|部品|英文|和訳） ----------
MED, YOMI = {}, {}
MED_CATS = []       # [(分野, [語])]
# 医学より一般の意味で引かれることが多い語。見出しでは一般の意味を先に出す
GENERAL = set("culture delivery labor shock burn outcome reflex inspection percussion onset stool joint indication reservoir adhesion weighted infusion incubation "
              "drainage relapse dissection obstruction sentinel axial resonance shunt perforation temporal indolent cavernous inhibitor recurrence adjuvant "
              "imaging enhancement infiltration permeability proliferation irradiation degeneration systemic receptor ventilation trauma depression anxiety "
              "wound bone muscle infection complication screening sensitivity specificity toxicity rehabilitation immunity premature coma obesity stroke cough "
              "fever bleeding pregnancy surgery vaccine fatigue numbness chronic acute symptom steroid malformation occipital outcome "
              "flutter aspiration blast smear colonization contrast marker occult antagonist compulsion clearance".split())
def load_med():
    if MED: return MED
    MED_CATS.append(("脳腫瘍・放射線・病理", []))
    cat = None
    for l in open(os.path.join(CONTENT, "igaku_terms.txt"), encoding="utf-8"):
        l = l.rstrip("\n")
        if l.startswith("# "): MED_CATS.append((l[2:], [])); cat = MED_CATS[-1][1]; continue
        w, pos, terms, yomi, parts, en, ja = l.split("|")
        cat.append(w); YOMI[w] = yomi
        MED[w] = dict(pos={"名": "名詞", "形": "形容詞", "動": "動詞"}[pos], terms=terms.split(","), en=en, ja=ja,
                      parts=[dict(zip("pm", x.split("="))) for x in parts.split("+") if x])
    for l in open(os.path.join(CONTENT, "igaku_yomi.txt"), encoding="utf-8"):
        w, y = l.split(); YOMI[w] = y; MED_CATS[0][1].append(w)
    return MED

# ---------- 試験の追加語（tools/content/exam_terms.txt: 語|品詞|訳|英文|和訳。「# リストのkey」で区切る） ----------
_EXT = {}
def load_exam_terms():
    """語 -> dict(key, pos, terms, en, ja)"""
    f = os.path.join(CONTENT, "exam_terms.txt")
    if not _EXT and os.path.exists(f):
        key = None
        for l in open(f, encoding="utf-8"):
            l = l.rstrip("\n")
            if l.startswith("# "): key = l[2:]; continue
            w, pos, terms, en, ja = l.split("|")
            _EXT[w] = dict(key=key, pos=pos, terms=terms.split(","), en=en, ja=ja)
    return _EXT

def med_gloss(x):
    """医学英語としての短い訳。"""
    n = next((n for k, _, n in x["exam"] if k == "igaku"), "")
    return "、".join(re.split("[・、]", n.split("。")[0])[:2])

def main_gloss(x):
    m = med_gloss(x); g = "、".join(x["summary"].split("、")[:2])
    if not m: return g
    if x["w"] in GENERAL and re.sub("する$|の$", "", m.split("、")[0]) not in g: return f"{g}、（医学）{m}"
    return m

def note_line(exam):
    """試験ごとの短い説明を、医学英語を先頭に、同じ訳を繰り返さずにまとめる。"""
    seen, heads, tails = set(), [], []
    for _, _, n in sorted(exam, key=lambda e: e[0] != "igaku"):
        h, _, t = n.partition("。")
        for q in re.split(r"[・、](?![^（(]*[）)])", h):
            k = re.sub(r"[（(].*?[）)]|する$|の$|な$", "", q.strip())
            if q.strip() and k not in seen: seen.add(k); heads.append(q.strip())
        if t.strip(" 。") and t not in tails: tails.append(t.strip(" 。"))
    return "、".join(heads) + ("。" + "。".join(tails) if tails else "")

# 広告は画面の下の小さい帯だけ（全画面・ページ内は AdSense の管理画面でオフ）。検索に出すページだけに入れ、単語帳・about・privacy には入れない
AD = '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1744436882685241" crossorigin="anonymous" data-overlays="collapsed-bottom"></script>'

def head(title, desc, path, extra=""):
    canon = f"{BASE_URL}/{path}".rstrip("/") if path else BASE_URL + "/"
    up = "../" * path.count("/")
    if path in SEO_PAGES:
        extra += seo_head(title, desc, canon, path == "")
    # 自動生成の単語・一覧ページは検索/AdSense審査の対象から外す(2026-10-22 有用性の低いコンテンツで不合格)
    # 2026-12-24: 独自の内容があるページ(INDEXED)だけ検索対象に戻した。減らすときは indexable() の条件を厳しくする
    if path.startswith(("w/", "list/")) and path not in INDEXED:
        extra = '<meta name="robots" content="noindex">\n' + extra
    if path == "" or path.startswith("guide/") or path in INDEXED:
        extra += "\n" + AD
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canon)}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>%F0%9F%93%97</text></svg>">
{THEME}<link rel="stylesheet" href="{up}assets/style.css{VER}">
{extra}
</head>
<body data-up="{up}">
<header class="site-head"><div class="wrap">
  <a class="brand" href="{up}index.html">{SITE}</a>
  <form class="sform" role="search" autocomplete="off" onsubmit="return false">
    <input id="q" type="search" placeholder="英単語・表現を入力（例: run, take care of）" aria-label="英単語を検索">
    <ul id="sug" class="sug" hidden></ul>
  </form>
</div></header>
<main class="wrap">
"""

# 単語帳をホーム画面のアプリとして開くため（manifest.webmanifest・sw.js・assets/icon-*.png は手書き。ビルドでは作らない）
PWA = '<link rel="manifest" href="manifest.webmanifest">\n<link rel="apple-touch-icon" href="assets/icon-180.png">\n<meta name="apple-mobile-web-app-title" content="単語帳">\n<meta name="theme-color" content="#1f6f5c">\n'

def foot(up):
    return f"""</main>
<footer class="site-foot"><div class="wrap">
  <p><a href="{up}index.html">トップ</a> ・ <a href="{up}tango.html">単語帳</a> ・ <a href="{up}guide/index.html">医学英語の解説</a> ・ <a href="{up}list/rank-1.html">頻度順リスト</a> ・ <a href="{up}about.html">このサイトについて・出典</a> ・ <a href="{up}privacy.html">プライバシーポリシー</a></p>
  <p class="small">語義: EJDict-hand（パブリックドメイン）／例文: Tatoeba（CC BY 2.0 FR）、日本語WordNet（NICT）／語源: Wiktionary（CC BY-SA）／発音: CMUdict</p>
</div></footer>
<script src="{up}assets/search.js{VER}" defer></script>
</body></html>
"""

def write(path, content):
    p = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(content)

def hl(sentence, w, extra_forms):
    targets = {w} | forms(w) | extra_forms
    def rep(m):
        return f"<mark>{m.group(0)}</mark>" if m.group(0).lower() in targets else m.group(0)
    return re.sub(r"[A-Za-z]+", rep, esc(sentence, quote=False))

def level(r):
    if r <= 1000: return "最頻出"
    if r <= 3000: return "頻出"
    if r <= 6000: return "標準"
    return "やや難"

_ALPHA = {}
_ETYM = {}
_ETJA = {}

def load_etym_ja():
    if not _ETJA:
        d = {}
        import glob
        for f in sorted(glob.glob(os.path.join(ROOT, "tools", "content", "etym_ja*.json"))):
            d.update(json.load(open(f, encoding="utf-8")))
        for w, m in load_med().items():
            if m["parts"] and w not in d: d[w] = {"parts": m["parts"], "story": "・".join(q["m"] for q in m["parts"]) + "→「" + "、".join(m["terms"][:2]) + "」"}
        _ETJA["d"] = d
    return _ETJA["d"]

_EXX = {}
def load_examples_extra():
    """Tatoebaに例文が無い語のために書き下ろした例文(tools/content/examples_extra*.tsv: 語\t英文\t和訳)。"""
    if not _EXX:
        d = {}
        import glob
        for f in sorted(glob.glob(os.path.join(ROOT, "tools", "content", "examples_[ei][xg]*.tsv"))):
            for line in open(f, encoding="utf-8"):
                p = line.rstrip("\n").split("\t")
                if len(p) == 3: d.setdefault(p[0], []).append((p[1], p[2]))
        for w, m in load_med().items(): d.setdefault(w, []).insert(0, (m["en"], m["ja"]))
        for w, m in load_exam_terms().items(): d.setdefault(w, []).insert(0, (m["en"], m["ja"]))
        _EXX["d"] = d
    return _EXX["d"]

_EXS = {}
def load_examples_sense():
    """語義を指定して書き下ろした例文(tools/content/examples_sense.tsv: 語\\t品詞の頭文字\\t語義に含まれる言葉\\t英文\\t和訳)。"""
    if not _EXS:
        for line in open(os.path.join(CONTENT, "examples_sense.tsv"), encoding="utf-8"):
            w, p, key, en, jp = line.rstrip("\n").split("\t")
            _EXS.setdefault(w, []).append((p, key, en, jp))
    return _EXS

def story_flow_html(story):
    """語源の説明文（『→』でつなげて書いてある）を、矢印つきのチップの並びで見せる。
    矢印が無い普通の文はそのまま段落表示にする。"""
    steps = [s.strip(" 、") for s in story.split("→") if s.strip(" 、")]
    if len(steps) < 2:
        return f'<p class="story">{esc(story)}</p>'
    chips = f'<span class="flow-arrow" aria-hidden="true">→</span>'.join(
        f'<span class="flow-step">{esc(s)}</span>' for s in steps)
    return f'<p class="story flow">{chips}</p>'

def etym_html(w):
    if not _ETYM:
        f = os.path.join(CONTENT, "etym_en.json")
        _ETYM["d"] = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    t = _ETYM["d"].get(w, "").strip()
    ja = load_etym_ja().get(w)
    if not t and not ja: return ""
    t = re.sub(r"\s+", " ", t)
    # kaikki/Wiktionaryの「Etymology tree」ウィジェットのナビゲーション文言が
    # 語源本文の前に紛れ込むことがある（例: "Etymology tree English obvious Middle
    # English -ly ... From obvious + -ly."）ので、"Etymology tree" で始まる場合は
    # 本文らしき最初の大文字開始の文（From/Borrowed/Inherited等）以降だけを残す。
    if t.startswith("Etymology tree"):
        rest = t[len("Etymology tree"):]
        m = re.search(r"\b(From|Borrowed from|Inherited from|Compound of|Equivalent to|Derived from|A |An |The )", rest)
        t = rest[m.start():].strip() if m else ""
    if len(t) > 700:
        cut = t[:700]
        t = cut[:cut.rfind(". ") + 1] if ". " in cut[300:] else cut.rstrip() + "…"
    h = '<h2>語源</h2>\n'
    if ja:
        h += '<div class="etym ja">'
        if ja.get("parts"):
            h += '<p class="parts">' + '<span class="plus">＋</span>'.join(
                f'<span class="part"><b>{esc(x["p"])}</b><small>{esc(x["m"])}</small></span>' for x in ja["parts"]) + '</p>'
        h += story_flow_html(ja["story"])
        if ja.get("note"): h += f'<p class="small">{esc(ja["note"])}</p>'
        h += '</div>\n'
    if t:
        h += ('<details class="etym"><summary>英語の原文（Wiktionary）</summary><p lang="en">' + esc(t) + '</p>'
              f'<p class="src">出典: <a href="https://en.wiktionary.org/wiki/{w}#Etymology" rel="nofollow noopener">Wiktionary「{w}」</a>'
              '（<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ja" rel="noopener">CC BY-SA 4.0</a>）</p></details>\n')
    return h

def word_page(x, words, back):
    w = x["w"]
    up = "../"
    summ = x["summary"]
    kt = KATA_WORDS.get(w)
    kmain = f"（{kt[0]}）" if kt else ""
    exam = x.get("exam") or []
    exam_labels = [lbl for _, lbl, _ in exam]
    exam_title = f"【{'・'.join(exam_labels)}】" if exam_labels else ""
    mg = main_gloss(x); yomi = YOMI.get(w)
    title = f"{exam_title}{w}{kmain}の意味は「{mg}」{'読み方' if yomi else '発音'}・例文・語源 | {SITE}"
    desc = f"英単語 {w}" + (f"（カタカナ語「{'・'.join(kt)}」）" if kt else "") + f" の意味は「{mg if exam else summ}」。" + (f"読み方は「{yomi}」。" if yomi else "") + (f"{'・'.join(exam_labels)}レベルの単語です。" if exam_labels else "") + (f"発音記号 /{x['ipa']}/。" if x["ipa"] else "") + "日本語訳つきの例文で使い方を確認できます。"
    ld = json.dumps({"@context": "https://schema.org", "@type": "DefinedTerm", "name": w,
                     "description": summ, "inLanguage": "en",
                     "inDefinedTermSet": f"{BASE_URL}/"}, ensure_ascii=False)
    h = head(title, desc, f"w/{w}.html", f'<script type="application/ld+json">{ld}</script>')
    h += f'<article class="entry" data-g="{esc(mg)}" data-y="{yomi or ''}"><p class="crumb"><a href="{up}index.html">トップ</a> › <a href="{up}list/{w[0]}.html">{w[0].upper()}</a> › {w}</p>\n'
    h += f'<h1>{w}{("<small>（" + esc("・".join(kt)) + "）</small>") if kt else ""}</h1>\n<p class="meta">'
    if x["ipa"]:
        h += f'<span class="ipa">/{esc(x["ipa"])}/</span> '
    if yomi and not kt: h += f'<span class="yomi">{yomi}</span> '
    if not x["new"]: h += f'<span class="tag">{level(x["rank"])}</span> <span class="rank">頻度 {x["rank"]}位</span>'
    for _, lbl, _ in exam:
        h += f' <span class="tag exam">{esc(lbl)}</span>'
    h += "</p>\n"
    terms_line = x["summary"] if any("base" in q for q in x["senses"]) else "、".join(x["terms"][:6])
    if exam:
        notes = esc(note_line(exam))
        h += f'<p class="core exam"><span>{esc("・".join(exam_labels))}</span>{notes or "受験でよく出る単語です。"}</p>\n'
    if terms_line and not (exam and terms_line == x["summary"] and "の過去" not in terms_line):
        h += f'<p class="core"><span>要点</span>{esc(terms_line)}</p>\n'
    h += '<h2>意味</h2>\n'
    fx = back.get(w, set())
    def ex_li(en, jp, sid=None):
        src = (f'<p class="src"><a href="https://tatoeba.org/ja/sentences/show/{sid}" rel="nofollow noopener">Tatoeba #{sid}</a></p>'
               if sid and sid[0] != "W" else '<p class="src">日本語WordNet</p>' if sid else "")
        return f'<li><p class="en">{hl(en, w, fx)}</p><p class="ja">{esc(jp)}</p>{src}</li>\n'
    ss = x["senses"]
    under = {k: [ex_li(c[1], c[2], c[0]) for c in v] for k, v in x["sx"].items()}
    below = [ex_li(c[1], c[2], c[0]) for c in x["rest"]]
    # 書き下ろしの例文も、合う語義の下に置く。医学英語は必ず載せ、ほかの語はTatoebaの例文が足りないときに補う
    n_ex = sum(len(v) for v in under.values()) + len(below)
    own = load_examples_extra().get(w, [])
    if not any(k == "igaku" for k, _, _ in x["exam"]): own = own[:max(0, MAX_EX - n_ex)]
    keysets = [sense_keys(q["text"]) for q in ss]
    for en, jp in own:
        sc = [max((wt for rx, wt in ks if rx.search(jp)), default=0) for ks in keysets]
        k = 0 if len(ss) == 1 else sc.index(max(sc)) if max(sc) else None
        if k is None: below.insert(0, ex_li(en, jp))
        else: under.setdefault(k, []).insert(0, ex_li(en, jp))
    for p, key, en, jp in load_examples_sense().get(w, []):
        k = next((k for k, q in enumerate(ss) if q["pos"][:1] == p and key in re.sub("[『』]", "", q["text"])), None)
        if k is None: print("語義が見つからない例文:", w, key)
        else: under[k] = [ex_li(en, jp)] + under.get(k, [])[:1]
    def sense_li(k):
        q = ss[k]
        t = "<li>" + "".join(f'<span class="sub">{g}</span>' for g in q["tags"]) + fmt_sense(q["text"])
        b = q.get("base")
        if b in words: t += f' <a class="base" href="{b}.html">{b}（{esc(words[b]["summary"].split("、")[0])}）を見る</a>'
        if k in under: t += '\n<ul class="ex">\n' + "".join(under[k]) + "</ul>\n"
        return t + "</li>\n"
    def groups(ks):     # 品詞ごとにまとめる
        g = {}
        for k in ks: g.setdefault(ss[k]["pos"], []).append(k)
        return "".join(f'<h3 class="pos">{p}</h3>\n<ol class="senses">\n{"".join(map(sense_li, v))}</ol>\n' for p, v in g.items())
    first = [k for k in range(len(ss)) if k < SHOWN or k in under]
    more = [k for k in range(len(ss)) if k not in first]
    h += groups(first)
    if more: h += f'<details class="more"><summary>ほかの語義（{len(more)}）</summary>\n{groups(more)}</details>\n'
    h += '<div class="adslot" data-slot="mid"></div>\n'
    if below:
        h += f"<h2>{'その他の例文' if under else '例文'}</h2>\n<ul class=\"ex\">\n" + "".join(below) + "</ul>\n"
    h += etym_html(w)
    alpha0 = _ALPHA.setdefault("a", sorted(words))
    lo = bisect.bisect_left(alpha0, w)
    rel = []
    while lo < len(alpha0) and alpha0[lo].startswith(w) and len(rel) < 30:
        if alpha0[lo] != w and len(w) >= 3: rel.append(alpha0[lo])
        lo += 1
    rel = sorted(rel, key=lambda n: words[n]["rank"])[:8]
    alpha = _ALPHA.setdefault("a", sorted(words))
    k = _ALPHA.setdefault("p", {x: i for i, x in enumerate(alpha)})[w]
    neigh = [n for n in alpha[max(0, k - 3):k + 4] if n != w]
    if rel:
        h += '<h2>関連する単語</h2>\n<p class="chips">' + " ".join(f'<a href="{n}.html">{n}</a>' for n in rel) + "</p>\n"
    gs = [(s, g) for s, g in load_guides().items() if w in g["words"]]
    if gs: h += '<h2>この単語が出てくる解説</h2>\n<ul class="gl">' + "".join(f'<li><a href="../guide/{s}.html">{esc(g["title"])}</a></li>' for s, g in gs) + "</ul>\n"
    h += '<h2>辞書順で近い単語</h2>\n<p class="chips">' + " ".join(f'<a href="{n}.html">{n}</a>' for n in neigh) + "</p>\n"
    h += "</article>\n" + foot(up)
    return h

def build_site(words, form_of, n_big):
    for sub in ("w", "list"):
        shutil.rmtree(os.path.join(OUT, sub), ignore_errors=True)
    order = sorted(words, key=lambda w: words[w]["rank"])
    back = defaultdict(set)
    for f, b in form_of.items(): back[b].add(f)
    for f, b in json.load(open(os.path.join(ROOT, "big/irr.json"), encoding="utf-8")).items(): back[b].add(f)
    build_guides(words)
    INDEXED.update(f"w/{w}.html" for w in order if indexable(words[w]))
    INDEXED.update([f'list/{sp["key"]}.html' for sp in EXAM_LISTS] + ["list/katakana.html"])
    for w in order:
        write(f"w/{w}.html", word_page(words[w], words, back))

    # 検索インデックス: [見出し, 見出し, 要約]、活用形とカタカナは [表記, 見出し]
    idx = [[w, w, main_gloss(words[w]) + ("" if med_gloss(words[w]) in words[w]["summary"] or not med_gloss(words[w]) or w in GENERAL else "、" + words[w]["summary"])] for w in order]
    for f, b in form_of.items():
        if b in words:
            idx.append([f, b])
    for w, ks in KATA_WORDS.items():
        if w in words:
            for k in ks:
                idx.append([k, w])
    idx.sort(key=lambda r: (words.get(r[1], {}).get("rank", 10**9), r[0]))
    write("assets/index.json", json.dumps(idx, ensure_ascii=False, separators=(",", ":")))

    # 単語帳のデータ（assets/deck/*.json: [語, 訳, 読み, 部品, 英文, 和訳, 分野]）
    def card(w, note, cat=""):
        x = words[w]; own = load_examples_extra().get(w) or [(en, ja) for _, _, en, ja in load_examples_sense().get(w, [])]
        c = next((c for v in list(x["sx"].values()) + [x["rest"]] for c in v), None)
        en, ja = own[0] if own else (c[1], c[2]) if c else ("", "")
        pt = "＋".join(f'{q["p"]}（{q["m"]}）' for q in (load_etym_ja().get(w) or {}).get("parts") or [])
        return [w, note or x["summary"], YOMI.get(w, ""), pt, en, ja, cat]
    decks = []
    for sp in EXAM_LISTS:
        ws = [(w, c) for c, l in MED_CATS[1:] + MED_CATS[:1] for w in l] if sp["key"] == "igaku" else [(w, "") for w in order if any(k == sp["key"] for k, _, _ in words[w]["exam"])]
        d = [card(w, next(n for k, _, n in words[w]["exam"] if k == sp["key"]), c) for w, c in ws]
        write(f'assets/deck/{sp["key"]}.json', json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        decks.append([sp["key"], sp["title"], len(d), [[c, len(l)] for c, l in MED_CATS[1:] + MED_CATS[:1]] if sp["key"] == "igaku" else []])
    decks.sort(key=lambda d: d[0] != "igaku")
    h = head(f"単語帳 | {SITE}", "英単語の答えを隠して確認できる単語帳。医学英語は診療科ごと、英検・TOEFL・大学受験の単語にも対応。覚えていない語だけを、間隔をあけて復習できます。", "tango.html")
    h = h.replace("</head>", PWA + "</head>", 1)
    h += '<h1>単語帳</h1>\n<div id="tango"><p>読み込んでいます。</p></div>\n<noscript><p>単語帳の表示には JavaScript が必要です。</p></noscript>\n'
    h += f'<script type="application/json" id="decks">{json.dumps(decks, ensure_ascii=False)}</script>\n' + foot("").replace("</body>", '<script src="assets/tango.js%s" defer></script>\n</body>' % VER)
    write("tango.html", h)

    # 頭文字別
    by = defaultdict(list)
    for w in sorted(words): by[w[0]].append(w)
    letters = sorted(by)
    for L in letters:
        h = head(f"{L.upper()} で始まる英単語一覧 | {SITE}", f"{L.upper()}で始まる英単語 {len(by[L])} 語の一覧。意味・発音・例文つき。", f"list/{L}.html")
        h += f"<h1>{L.upper()} で始まる英単語</h1>\n<p class=\"small\">{len(by[L])}語</p>\n<ul class=\"wl\">\n"
        for w in by[L]:
            h += f'<li><a href="../w/{w}.html"><b>{w}</b><span>{esc(words[w]["summary"])}</span></a></li>\n'
        h += "</ul>\n" + foot("../")
        write(f"list/{L}.html", h)
    # 頻度順
    step = 500
    ranked = [w for w in order if not words[w]["new"]]
    bands = [ranked[i:i + step] for i in range(0, len(ranked), step)]
    for n, band in enumerate(bands, 1):
        a, b = (n - 1) * step + 1, (n - 1) * step + len(band)
        h = head(f"頻度 {a}〜{b} 位の英単語 | {SITE}", f"日常の英語でよく使われる順に並べた {a}〜{b} 位の英単語リスト。", f"list/rank-{n}.html")
        h += f"<h1>頻度 {a}〜{b} 位の英単語</h1>\n<p class=\"small\">例文コーパス(Tatoeba)での出現頻度順です。</p>\n"
        h += '<p class="chips">' + " ".join(f'<a href="rank-{k}.html"{" aria-current=page" if k == n else ""}>{(k-1)*step+1}〜</a>' for k in range(1, len(bands) + 1)) + "</p>\n"
        h += "<ol class=\"wl\" start=\"%d\">\n" % a
        for w in band:
            h += f'<li><a href="../w/{w}.html"><b>{w}</b><span>{esc(words[w]["summary"])}</span></a></li>\n'
        h += "</ol>\n" + foot("../")
        write(f"list/rank-{n}.html", h)

    # カタカナ語
    kw = sorted((w for w in KATA_WORDS if w in words), key=lambda w: words[w]["rank"])
    h = head(f"カタカナ語の英語一覧（{len(kw)}語）| {SITE}", "シャープ・サービス・ストライクなど、日本語でよく使うカタカナ語の英語の意味・発音・例文を一覧で調べられます。", "list/katakana.html")
    h += f"<h1>カタカナ語の英語</h1>\n<p class=\"small\">日本語で使うカタカナ語（{len(kw)}語）。英語の意味は、カタカナ語の意味と違うことがあります。</p>\n<ul class=\"wl\">\n"
    for w in kw:
        h += f'<li><a href="../w/{w}.html"><b>{esc("・".join(KATA_WORDS[w]))}</b><span>{w} — {esc(words[w]["summary"])}</span></a></li>\n'
    h += "</ul>\n" + foot("../")
    write("list/katakana.html", h)

    # 受験（英検準1級など）向け単語リスト
    exam_pages = []
    for spec in EXAM_LISTS:
        ew = sorted((w for w in words if any(k == spec["key"] for k, _, _ in (words[w].get("exam") or []))),
                    key=lambda w: words[w]["rank"])
        if not ew: continue
        exam_pages.append((spec, ew))
        h = head(f'{spec["title"]}一覧（{len(ew)}語）| {SITE}', spec["desc"], f'list/{spec["key"]}.html')
        h += f'<h1>{esc(spec["title"])}</h1>\n<p class="small">{esc(spec["desc"])}（{len(ew)}語）</p>\n<ul class="wl">\n'
        if spec["key"] == "igaku":
            h = h[:-len('<ul class="wl">\n')]
            h += '<p class="chips">' + "".join(f'<a href="#c{i}">{c}（{len(l)}）</a>' for i, (c, l) in enumerate(MED_CATS[1:] + MED_CATS[:1])) + '</p>\n<p><a class="btn" href="../tango.html#igaku">単語帳で覚える</a></p>\n'
            for i, (c, l) in enumerate(MED_CATS[1:] + MED_CATS[:1]):
                h += f'<h2 id="c{i}">{c}</h2>\n<ul class="wl">\n' + "".join(f'<li><a href="../w/{w}.html"><b>{w}<small>{YOMI.get(w, "")}</small></b><span>{esc(next(n for k, _, n in words[w]["exam"] if k == "igaku"))}</span></a></li>\n' for w in l) + "</ul>\n"
            h += '<ul class="wl">\n'
        for w in (ew if spec["key"] != "igaku" else []):
            note = next((n for k, _, n in words[w]["exam"] if k == spec["key"]), "")
            h += f'<li><a href="../w/{w}.html"><b>{w}</b><span>{esc(note or words[w]["summary"])}</span></a></li>\n'
        h += "</ul>\n"
        if spec["key"] == "igaku": h += '<h2>医学英語の解説</h2>\n<ul class="gl">' + "".join(f'<li><a href="../guide/{s}.html">{esc(g["title"])}</a></li>' for s, g in guides_of("index").items()) + "</ul>\n"
        h += foot("../")
        write(f'list/{spec["key"]}.html', h)

    # トップ
    rank_links = [f'<a href="list/rank-{k}.html">{(k-1)*step+1}〜{min(k*step, len(ranked))}位</a>' for k in range(1, len(bands)+1)]
    h = head(f"{SITE} — 広告の少ない、読みやすい英和辞書", f"英単語の意味・発音・例文をすばやく調べられる無料の英和辞書。表現・専門用語を含む約{n_big // 10000}万項目。", "")
    h += f"""<section class="hero">
<h1>{SITE}</h1>
<p>英単語や表現を入力するだけ。意味・発音・日本語訳つきの例文まで、1ページで確認できます。</p>
<p class="small">「心不全」のような日本語や、「シャープ」のようなカタカナからも引けます。活用形（running など）は、もとの単語に案内します。</p>
</section>
<p class="small news"><b>NEW</b>　2027/01/02　<a href="guide/roots.html">語根のまとめ</a>に6本（tain・dict・ven・vid・port・ject）を足して16本にしました。<a href="guide/case-report-phrases.html">症例報告の英語</a>に、case と patient の使い分けを足しました。<br>2026/12/25　<a href="tango.html">単語帳</a>をスマホ向けに作り直しました。1語ずつのカードと4択で確認でき、ホーム画面に追加するとアプリのように使えます。検索の候補や語の一覧の ☆ で、お気に入りとして入れられます。読み上げの声を変えました（Chrome では Google の音声）。<a href="tango.html">単語帳</a>の語を増やしました。医学英語は788語、英検準1級は950語、英検2級は835語、TOEFLは988語、大学受験は939語です。<a href="guide/index.html">医学英語の解説</a>は8本です。</p>
<h2>単語帳</h2>
<p>検索の候補や単語ページの ☆ を押すと、お気に入りとして単語帳に入ります。集めた語と、医学英語・英検・TOEFL・大学受験の語を、答えを隠して確認できます。</p>
<p><a class="btn" id="mybtn" href="tango.html#my" hidden></a> <a class="btn" href="tango.html">単語帳を開く</a></p>
<h2>医学英語の解説</h2>
<ul class="gl">{"".join(f'<li><a href="guide/{s}.html">{esc(g["title"])}</a></li>' for s, g in list(guides_of("index").items())[:5])}<li><a href="guide/index.html">すべての解説（{len(guides_of("index"))}本）</a></li></ul>
<h2>語根で覚える英単語</h2>
<ul class="gl">{"".join(f'<li><a href="guide/{s}.html">{esc(g["title"])}</a></li>' for s, g in list(guides_of("roots").items())[:5])}<li><a href="guide/roots.html">すべての語根（{len(guides_of("roots"))}本）</a></li></ul>
<section id="recent" hidden><h2>最近調べた単語</h2><p class="chips"></p></section>
{"".join(f'<h2>{esc(spec["title"])}</h2><p class="chips"><a class="all" href="list/{spec["key"]}.html">一覧（{len(ew)}語）</a> ' + (" ".join(f'<a href="list/igaku.html#c{i}">{c}</a>' for i, (c, _) in enumerate(MED_CATS[1:] + MED_CATS[:1])) if spec["key"] == "igaku" else " ".join(f'<a href="w/{w}.html">{w}</a>' for w in ew[:16])) + "</p>" for spec, ew in sorted(exam_pages, key=lambda t: t[0]["key"] != "igaku"))}
<h2>カタカナ語から探す</h2>
<p class="chips"><a class="all" href="list/katakana.html">一覧（{len(kw)}語）</a> {" ".join(f'<a href="w/{w}.html">{KATA_WORDS[w][0]}</a>' for w in kw[:16])}</p>
<h2>頻度順で探す</h2>
<p class="chips">{" ".join(rank_links[:6])}</p>
<details class="more"><summary>{6 * step + 1}位から先を見る</summary><p class="chips">{" ".join(rank_links[6:])}</p></details>
<h2>頭文字で探す</h2>
<p class="chips">{" ".join(f'<a href="list/{L}.html">{L.upper()}</a>' for L in letters)}</p>
"""
    h += foot("")
    write("index.html", h)

    about = head(f"このサイトについて・出典 | {SITE}", "データの出典とライセンス。", "about.html")
    about += f"""<h1>このサイトについて・出典</h1>
<p>{SITE}は、英単語の意味・発音・例文をすばやく調べるための無料の英和辞書です。個人が運営しています。</p>
<h2>データの出典</h2>
<ul>
<li><b>語義</b>: <a href="https://github.com/kujirahand/EJDict" rel="noopener">EJDict-hand</a>（パブリックドメイン／CC0）。収録語義は簡潔なため、辞書としての網羅性は市販の辞書に及びません。医学英語などの一部の語義は、当サイトで書き足しています。</li>
<li><b>大辞典（例文のない項目・語を含む表現・日本語での言い方）</b>: <a href="https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project" rel="noopener">JMdict</a>（<a href="https://www.edrdg.org/" rel="noopener">EDRDG</a>、<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ja" rel="noopener">CC BY-SA 4.0</a>）を英語から引けるように並べ替えたものと、<a href="https://bond-lab.github.io/wnja/" rel="noopener">日本語WordNet</a>（© 2009, 2010 NICT）、英語の説明は <a href="https://wordnet.princeton.edu/" rel="noopener">WordNet 3.0</a>（© Princeton University）です。並べ替えたデータ（big/ 以下）も CC BY-SA 4.0 で利用できます。機械的に並べ替えているため、その英語の訳として合わない日本語が混じることがあります。</li>
<li><b>例文</b>: <a href="https://tatoeba.org/" rel="noopener">Tatoeba</a> プロジェクトの投稿文（<a href="https://creativecommons.org/licenses/by/2.0/fr/" rel="noopener">CC BY 2.0 FR</a>）。各例文のリンクから原文と投稿者を確認できます。例文はユーザー投稿のため、不自然な表現を含む場合があります。足りない語義は、日本語WordNet（© 2009, 2010 NICT）と Princeton WordNet の例文で補っています。どちらにも例文が無い単語には、当サイトで書いた例文（出典リンクの無いもの）を載せています。どの語義の例文かは、和訳と品詞から機械的に決めているため、合っていないことがあります。</li>
<li><b>頻度</b>: Tatoeba の英文中の出現頻度から算出しています。一般的な英語全体の頻度とは異なる場合があります。</li>
<li><b>語源</b>: <a href="https://en.wiktionary.org/" rel="noopener">Wiktionary</a>（<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ja" rel="noopener">CC BY-SA 4.0</a>）の語源欄を、「英語の原文」に一部抜粋して掲載しています。各ページのリンクから原典と編集履歴を確認できます。日本語の図解は、当サイトで書いたものです。</li>
<li><b>発音記号</b>: <a href="https://github.com/cmusphinx/cmudict" rel="noopener">CMU Pronouncing Dictionary</a>（米国発音）から自動変換しています。無い語は EJDict-hand の発音記号です。音声は、お使いの端末の読み上げ機能によるもので、発音記号と一致しないことがあります。Copyright (C) 1993-2015 Carnegie Mellon University. All rights reserved.</li>
</ul>
<h2>広告について</h2>
<p>運営費をまかなうため、将来的に広告を表示することがあります。読みやすさを損なわないよう、表示は最小限にします。</p>
<h2>間違いを見つけたら</h2>
<p>語義や例文の誤りに気づいた場合は、<a href="https://github.com/kaitoinoue0921/eigo-tango/issues" rel="noopener">GitHubのIssue</a>からお知らせください。</p>
"""
    about += foot("")
    write("about.html", about)

    # 404（どの階層からも効くように、絶対パスで書く）
    base = "/" + BASE_URL.split("//", 1)[1].partition("/")[2]
    base = base.rstrip("/") + "/"
    nf = head(f"ページが見つかりません | {SITE}", "ページが見つかりません", "404.html", '<meta name="robots" content="noindex">')
    nf += '<h1>ページが見つかりません</h1>\n<p>上の欄から、単語を検索してください。</p>\n<div id="nf"></div>\n<p><a href="index.html">トップへ戻る</a></p>\n' + foot("")
    nf = nf.replace('data-up=""', f'data-up="{base}"')
    nf = re.sub(r'(href|src)="(?!https?:|data:|/|#)([^"]+)"', lambda m: f'{m[1]}="{base}{m[2]}"', nf)
    write("404.html", nf)

    pv = head(f"プライバシーポリシー | {SITE}", "プライバシーポリシー", "privacy.html")
    pv += f"""<h1>プライバシーポリシー</h1>
<p>{SITE}（以下「当サイト」）は、以下のとおり利用者の情報を取り扱います。</p>
<h2>アクセス解析・広告について</h2>
<p>当サイトでは、Google 等の第三者配信事業者による広告（Google AdSense）やアクセス解析を導入する場合があります。これらはCookieを使用して、利用者の過去のアクセス情報に基づく広告の配信やアクセス状況の把握を行うことがあります。Cookieは、ブラウザの設定で無効にできます。詳細は <a href="https://policies.google.com/technologies/ads?hl=ja" rel="noopener">Googleの広告に関するポリシー</a> をご覧ください。</p>
<h2>検索について</h2>
<p>検索窓に入力した内容は、お使いのブラウザ内で処理され、当サイトのサーバーには送信されません。</p>
<h2>学習の記録について</h2>
<p>単語帳の記録とお気に入りは、お使いのブラウザの中に保存されます。利用者が<a href="/juken/sync/">合言葉</a>を設定したときだけ、端末の間でそろえるために、単語・段階・日付と、お気に入りの訳・読みを、運営者が使う外部のデータベース（Supabase）に預けます。合言葉そのもの、氏名、メールアドレスは送りません。預けた記録は、同じページの「預けた印を消す」で消せます。</p>
<h2>免責</h2>
<p>当サイトの情報の正確性には注意していますが、内容を保証するものではありません。利用により生じた損害について責任を負いかねます。</p>
<h2>お問い合わせ</h2>
<p><a href="https://github.com/kaitoinoue0921/eigo-tango/issues" rel="noopener">GitHubのIssue</a>からご連絡ください。</p>
"""
    pv += foot("")
    write("privacy.html", pv)

    urls = [""] + ["about.html", "privacy.html", "tango.html", "guide/index.html", "guide/roots.html"] + [f"guide/{s}.html" for s in load_guides()] + [f"list/{L}.html" for L in letters] + ["list/katakana.html"] + \
           [f'list/{spec["key"]}.html' for spec, _ in exam_pages] + \
           [f"list/rank-{n}.html" for n in range(1, len(bands) + 1)] + [f"w/{w}.html" for w in order]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += "".join(f"<url><loc>{BASE_URL}/{u}</loc></url>\n" for u in urls if u in INDEXED or not u.startswith(("w/", "list/"))) + "</urlset>\n"
    write("sitemap.xml", sm)
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")
    print("built", len(order), "words,", len(urls), "urls")

if __name__ == "__main__":
    main()
