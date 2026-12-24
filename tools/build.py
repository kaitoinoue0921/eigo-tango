#!/usr/bin/env python3
"""英和辞書サイトの静的ビルド。 python3 tools/build.py

データ:
  EJDict-hand (パブリックドメイン) … 語義
  Tatoeba (CC BY 2.0 FR)            … 例文と出現頻度
  CMUdict (BSD系)                   … 発音
環境変数 BASE_URL で sitemap / canonical の絶対URLを切り替える(独自ドメイン取得後)。
"""
import os, re, json, html, random, shutil
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "tools", "data")
OUT = ROOT
BASE_URL = os.environ.get("BASE_URL", "https://kaitoinoue0921.github.io/eigo-tango").rstrip("/")
SITE = "サクッと英和"
MIN_COUNT = 8          # 例文コーパスでの最低出現回数（薄いページを作らない）
# Tatoebaの例文が "Tom and Mary..." を多用するため、頻度上位に人名が混入する。
# 単語ページ自体は残すが、「よく使われる単語」等のおすすめ表示からは外す。
FEATURED_EXCLUDE = {"tom", "mary"}
MAX_EX = 3

random.seed(7)
esc = html.escape

# ---------- 辞書 ----------
def load_ejdict():
    d = {}
    for fname in ("ejdict.txt", "ejdict_extra.txt"):
        p = os.path.join(DATA, fname)
        if not os.path.exists(p): continue
        for line in open(p, encoding="utf-8"):
            line = line.rstrip("\n")
            if "\t" not in line or line.startswith("#"):
                continue
            heads, mean = line.split("\t", 1)
            for h in [x.strip() for x in heads.split(",")]:
                h = h.lower()
                if re.fullmatch(r"[a-z]+", h):
                    d.setdefault(h, []).append(mean)
    return d

KATA = re.compile(r"[ァ-ヶー]")
def split_bullets(s):
    out, cur, depth = [], "", 0
    for i, ch in enumerate(s):
        if ch in "〈《(（": depth += 1
        elif ch in "〉》)）": depth = max(0, depth - 1)
        if ch == "・" and depth == 0 and not (i > 0 and KATA.match(s[i-1]) and i+1 < len(s) and KATA.match(s[i+1])):
            if cur.strip(): out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip(): out.append(cur.strip())
    return out

def fmt_sense(t):
    t = re.sub(r"〈[CU]〉", "", t)
    t = t.replace("《", "<span class='n'>《").replace("》", "》</span>")
    t = re.sub(r"『([^』]*)』", r"<b>\1</b>", t)
    return t

def key_terms(means):
    terms = []
    for m in means:
        for t in re.findall(r"『([^』]+)』", m):
            t = t.strip()
            if t and t not in terms and re.search(r"[぀-ヿ一-鿿]", t) and not re.fullmatch(r"[名動形副]", t):
                terms.append(t)
    return terms

def plain_summary(means):
    terms = key_terms(means)
    if terms:
        return "、".join(terms[:5])
    m = re.sub(r"[《〈][^》〉]*[》〉]", "", means[0])
    m = re.sub(r"[『』]", "", m).split("/")[0]
    m = split_bullets(m)[0] if m.strip() else m
    return m.strip()[:40]


# ---------- 語義と例文の対応づけ ----------
MAX_SENSES = 14        # 1ページに出す語義の数
MAX_SENSE_EX = 6       # 例文を添える語義の数（1語義につき1文）
# 1文字だけでは語義の決め手にならない、ありふれた漢字
WEAK_KANJI = set("人物事者方目手上下中出来行見言思大小本時間気何分自的性化用所内外前後高長新古多少同日月年一二三生地心力体合取付入立持")

def sense_blocks(means):
    blocks = []
    for m in means:
        blocks += [b.strip() for b in m.split(" / ") if b.strip()]
    return blocks[:MAX_SENSES]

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

def sense_keys(block):
    """語義の日本語から、和訳に出てきそうな手がかり（正規表現と重み）を取り出す。"""
    t = re.sub(r"《[^》]*》|〈[^〉]*〉|\([^)]*\)|（[^）]*）", " ", block)
    t = re.sub(r"[『』…]", "", t)
    keys = {}
    for term in re.split(r"[,;、，；/\s・]+", t):
        term = re.sub(r"^[をにがとでへの]+", "", term.strip())
        k = _term_key(term) if term else None
        if k: keys[k[0]] = max(keys.get(k[0], 0), k[1])
    return [(re.compile(rx), wt) for rx, wt in keys.items()]

def match_sense(jp, keysets):
    """和訳に最もよく合う語義の番号と点数。合うものが無ければ (None, 0)。"""
    top, at = 0, None
    for k, ks in enumerate(keysets):
        sc = max((wt for rx, wt in ks if rx.search(jp)), default=0)
        if sc > top: top, at = sc, k
    return at, top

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
    {"key": "eiken-p1", "label": "英検準1級", "file": "eiken_p1_words.json",
     "title": "英検準1級レベルの単語", "desc": "英検準1級の読解・語彙問題に出てきそうな単語をまとめました。"},
    {"key": "eiken-2", "label": "英検2級", "file": "eiken_2_words.json",
     "title": "英検2級レベルの単語", "desc": "英検2級の読解・語彙問題に出てきそうな単語をまとめました。"},
    {"key": "toefl", "label": "TOEFL", "file": "toefl_words.json",
     "title": "TOEFLレベルの単語", "desc": "TOEFLの講義・学術文献でよく使われるアカデミックな単語をまとめました。"},
    {"key": "juken", "label": "大学受験", "file": "juken_words.json",
     "title": "大学受験英語の単語", "desc": "共通テスト〜MARCH・地方国公立レベルの長文読解に出てきそうな単語をまとめました。"},
    {"key": "igaku", "label": "医学英語", "file": "igaku_words.json",
     "title": "医学英語の単語", "desc": "医学論文・症例報告を読むときに出てくる単語をまとめました。"},
]
EXAM_TAG = {}      # word -> [(key, label, note), ...]

def load_exam_words():
    out = {}
    for spec in EXAM_LISTS:
        p = os.path.join(DATA, spec["file"])
        if not os.path.exists(p): continue
        out[spec["key"]] = json.load(open(p, encoding="utf-8"))
    return out

# ---------- 発音 ----------
ARPA = {"AA":"ɑ","AE":"æ","AH":"ʌ","AO":"ɔ","AW":"aʊ","AY":"aɪ","EH":"ɛ","ER":"ɚ","EY":"eɪ","IH":"ɪ","IY":"i",
        "OW":"oʊ","OY":"ɔɪ","UH":"ʊ","UW":"u","B":"b","CH":"tʃ","D":"d","DH":"ð","F":"f","G":"ɡ","HH":"h",
        "JH":"dʒ","K":"k","L":"l","M":"m","N":"n","NG":"ŋ","P":"p","R":"r","S":"s","SH":"ʃ","T":"t",
        "TH":"θ","V":"v","W":"w","Y":"j","Z":"z","ZH":"ʒ"}
def load_cmu():
    d = {}
    for line in open(os.path.join(DATA, "cmudict.txt"), encoding="latin-1"):
        parts = line.split("#")[0].split()
        if len(parts) < 2: continue
        w = parts[0]
        if "(" in w: continue
        ph = []
        for p in parts[1:]:
            m = re.fullmatch(r"([A-Z]+)([012])?", p)
            if not m: break
            base, st = m.group(1), m.group(2)
            if base == "AH" and st == "0": ipa = "ə"
            elif base == "ER" and st == "0": ipa = "ɚ"
            else: ipa = ARPA[base]
            if st == "1": ph.append("ˈ")
            elif st == "2": ph.append("ˌ")
            ph.append(ipa)
        else:
            v = sum(1 for p in parts[1:] if p[:2] in ARPA and p[-1] in "012")
            if v <= 1: ph = [x for x in ph if x not in ("ˈ", "ˌ")]
            d[w] = "".join(ph)
    return d

# ---------- 屈折形 ----------
def forms(w):
    f = {w + "s", w + "ed", w + "ing"}
    if w.endswith("e"):
        f |= {w + "d", w[:-1] + "ing"}
    if w.endswith(("s", "x", "z", "ch", "sh")): f.add(w + "es")
    if w.endswith("y") and len(w) > 2 and w[-2] not in "aeiou":
        f |= {w[:-1] + "ies", w[:-1] + "ied"}
    if re.search(r"[^aeiou][aeiou][bdgmnprt]$", w):
        f |= {w + w[-1] + "ed", w + w[-1] + "ing"}
    return f

# ---------- Tatoeba ----------
def load_tatoeba():
    eng = {}
    for line in open(os.path.join(DATA, "eng.tsv"), encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) == 3: eng[p[0]] = p[2]
    jpn = {}
    for line in open(os.path.join(DATA, "jpn.tsv"), encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) == 3: jpn[p[0]] = p[2]
    pairs = {}  # eng id -> jpn text
    for line in open(os.path.join(DATA, "links.tsv"), encoding="utf-8"):
        a, b = line.split()
        if a in jpn and b in eng and b not in pairs:
            pairs[b] = jpn[a]
    return eng, pairs

TOK = re.compile(r"[a-z]+(?:'[a-z]+)?")

def main():
    ej = load_ejdict()
    KATA_WORDS.update(load_kata())
    cmu = load_cmu()
    eng, pairs = load_tatoeba()
    print("dict", len(ej), "eng", len(eng), "pairs", len(pairs))

    cnt = Counter()
    for s in eng.values():
        cnt.update(set(TOK.findall(s.lower())))  # 文書頻度（1文に複数回出ても1）
    ranked = [w for w, c in cnt.most_common() if w in ej and c >= MIN_COUNT]

    have = set(ranked)
    exam_lists = load_exam_words()
    for spec in EXAM_LISTS:
        items = exam_lists.get(spec["key"], [])
        missing_from_dict = []
        for item in items:
            w = re.sub(r"[^a-z-]", "", item.get("word", "").strip().lower())
            if not w: continue
            if w not in ej:
                missing_from_dict.append(w); continue
            EXAM_TAG.setdefault(w, []).append((spec["key"], spec["label"], item.get("note", "")))
            if w not in have:
                ranked.append(w); have.add(w)
        if missing_from_dict:
            print(spec["key"], "辞書に見出しが無く追加できなかった語:", len(missing_from_dict), missing_from_dict[:15])

    rank = {w: i + 1 for i, w in enumerate(ranked)}
    print("pages", len(ranked), "うち受験リストから追加:", sum(1 for w in EXAM_TAG if rank.get(w, 0) > 0))

    # 例文候補: 日本語訳つき・短め
    cand = defaultdict(list)
    need = set(ranked)
    for sid, jp in pairs.items():
        s = eng[sid]
        if not (25 <= len(s) <= 90) or len(jp) > 90 or "\t" in s: continue
        toks = set(TOK.findall(s.lower()))
        for t in toks & need:
            cand[t].append(sid)
        # 屈折形経由
    form_of = {}
    for w in ranked:
        if w.endswith(("ing", "ed")) or len(w) < 3:
            continue
        for f in forms(w):
            if f not in rank and f not in ej:
                form_of.setdefault(f, w)
    for sid in pairs:
        s = eng[sid]
        if not (25 <= len(s) <= 90): continue
        for t in set(TOK.findall(s.lower())):
            b = form_of.get(t)
            if b and len(cand[b]) < 400: cand[b].append(sid)

    words = {}
    for w in ranked:
        ids = list(dict.fromkeys(cand.get(w, [])))
        random.shuffle(ids)
        ids.sort(key=lambda i: abs(len(eng[i]) - 48))  # 中くらいの長さを優先
        pick = []
        for i in ids:
            if len(pick) >= MAX_EX: break
            pick.append(i)
        means = ej[w]
        blocks = sense_blocks(means)
        sx = {}
        if len(blocks) == 1:
            sx = {0: pick[:]}
        elif ids:
            keysets = [sense_keys(b) for b in blocks]
            best = {}
            for i in ids[:300]:
                k, sc = match_sense(pairs[i], keysets)
                if k is not None and sc > best.get(k, (0, None))[0]:
                    best[k] = (sc, i)
            for k in sorted(best)[:MAX_SENSE_EX]:
                sx[k] = [best[k][1]]
        used = {i for v in sx.values() for i in v}
        rest = [i for i in pick if i not in used][:max(0, MAX_EX - len(used))]
        words[w] = dict(w=w, rank=rank[w], means=means, ex=pick, ids=ids[:1000], sx=sx, rest=rest, ipa=cmu.get(w),
                        summary=plain_summary(means), terms=key_terms(means), exam=EXAM_TAG.get(w))

    if os.environ.get("EXPORT_DB"):
        export_db(os.environ["EXPORT_DB"], words, eng, pairs, form_of)
        return
    build_site(words, eng, pairs, form_of)

# ---------- アプリ用SQLite ----------
def app_examples(x, blocks, pairs, eng=None, word=None, pos=None):
    """語義ごとに1文ずつ（novelなら「小説」と「斬新な」の文を1つずつ）。語義が決まった文が足りない語は、語義の数（最大MAX_EX）まで語義不明の文で補う。"""
    import sense_tags
    by_sense, other = {}, []
    for sid in x["ids"]:
        k = 0 if len(blocks) == 1 else sense_tags.match_sense(pairs[sid], blocks, eng and eng[sid], word, pos)
        if k >= 0 and k not in by_sense: by_sense[k] = sid
        elif k < 0 and len(other) < MAX_EX: other.append(sid)
        if len(by_sense) == len(blocks): break
    out = sorted(((sid, k) for k, sid in by_sense.items()), key=lambda t: t[1])
    out += [(sid, -1) for sid in other[:max(0, min(MAX_EX, len(blocks)) - len(out))]]
    return out

def export_db(path, words, eng, pairs, form_of):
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
    etf = os.path.join(DATA, "etymology.json")
    et = json.load(open(etf, encoding="utf-8")) if os.path.exists(etf) else {}
    import sense_tags
    wikt = sense_tags.load_wikt(DATA)
    adj_stems = sense_tags.adjective_stems(m for x in words.values() for m in x["means"])
    for w, x in words.items():
        blocks = []
        for m in x["means"]:
            blocks += [b.strip() for b in m.split(" / ") if b.strip()]
        blocks = blocks[:40]
        pos_l = sense_tags.tag_blocks(w, blocks, wikt, adj_stems)
        pos = json.dumps(pos_l, ensure_ascii=False)
        senses = json.dumps([[re.sub(r"〈[CU]〉", "", q) for q in split_bullets(b)[:10]] for b in blocks[:40]], ensure_ascii=False)
        e = re.sub(r"\s+", " ", et.get(w, "")).strip()
        if len(e) > 700:
            cut = e[:700]; e = cut[:cut.rfind(". ") + 1] if ". " in cut[300:] else cut.rstrip() + "…"
        db.execute("insert into words values(?,?,?,?,?,?,?,?,?,?)",
                   (w, x["rank"], x["ipa"], x["summary"], "、".join(x["terms"][:6]), senses, e, "・".join(kata.get(w, [])),
                    json.dumps(load_etym_ja()[w], ensure_ascii=False) if w in load_etym_ja() else "", pos))
        for sid, k in app_examples(x, blocks, pairs, eng, w, pos_l):
            db.execute("insert into examples values(?,?,?,?,?)", (w, eng[sid], pairs[sid], int(sid), k))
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
def seo_head(title, desc, canon, is_top):
    if is_top:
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

def head(title, desc, path, extra=""):
    canon = f"{BASE_URL}/{path}".rstrip("/") if path else BASE_URL + "/"
    up = "../" * path.count("/")
    if path in SEO_PAGES:
        extra += seo_head(title, desc, canon, path == "")
    # 自動生成の単語・一覧ページは検索/AdSense審査の対象から外す(2026-10-22 有用性の低いコンテンツで不合格)
    if path.startswith(("w/", "list/")):
        extra = '<meta name="robots" content="noindex">\n' + extra
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canon)}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>%F0%9F%93%97</text></svg>">
<link rel="stylesheet" href="{up}assets/style.css">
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

def foot(up):
    return f"""</main>
<footer class="site-foot"><div class="wrap">
  <p><a href="{up}index.html">トップ</a> ・ <a href="{up}list/rank-1.html">頻度順リスト</a> ・ <a href="{up}about.html">このサイトについて・出典</a> ・ <a href="{up}privacy.html">プライバシーポリシー</a></p>
  <p class="small">語義: EJDict-hand（パブリックドメイン）／例文: Tatoeba（CC BY 2.0 FR）／語源: Wiktionary（CC BY-SA）／発音: CMUdict</p>
</div></footer>
<script src="{up}assets/search.js" defer></script>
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
        _ETJA["d"] = d
    return _ETJA["d"]

_EXX = {}
def load_examples_extra():
    """Tatoebaに例文が無い語のために書き下ろした例文(tools/content/examples_extra*.tsv: 語\t英文\t和訳)。"""
    if not _EXX:
        d = {}
        import glob
        for f in sorted(glob.glob(os.path.join(ROOT, "tools", "content", "examples_extra*.tsv"))):
            for line in open(f, encoding="utf-8"):
                p = line.rstrip("\n").split("\t")
                if len(p) == 3: d.setdefault(p[0], []).append((p[1], p[2]))
        _EXX["d"] = d
    return _EXX["d"]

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
        f = os.path.join(DATA, "etymology.json")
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

def word_page(x, words, order, pos, eng, pairs, form_of):
    w = x["w"]
    up = "../"
    summ = x["summary"]
    kt = KATA_WORDS.get(w)
    kmain = f"（{kt[0]}）" if kt else ""
    exam = x.get("exam") or []
    exam_labels = [lbl for _, lbl, _ in exam]
    exam_title = f"【{'・'.join(exam_labels)}】" if exam_labels else ""
    title = f"{exam_title}{w}{kmain}の意味・発音・例文・語源 | {SITE}"
    desc = f"英単語 {w}" + (f"（カタカナ語「{'・'.join(kt)}」）" if kt else "") + f" の意味は「{summ}」。" + (f"{'・'.join(exam_labels)}レベルの単語です。" if exam_labels else "") + (f"発音記号 /{x['ipa']}/。" if x["ipa"] else "") + "日本語訳つきの例文で使い方を確認できます。"
    ld = json.dumps({"@context": "https://schema.org", "@type": "DefinedTerm", "name": w,
                     "description": summ, "inLanguage": "en",
                     "inDefinedTermSet": f"{BASE_URL}/"}, ensure_ascii=False)
    h = head(title, desc, f"w/{w}.html", f'<script type="application/ld+json">{ld}</script>')
    h += f'<article class="entry"><p class="crumb"><a href="{up}index.html">トップ</a> › <a href="{up}list/{w[0]}.html">{w[0].upper()}</a> › {w}</p>\n'
    h += f'<h1>{w}{("<small>（" + esc("・".join(kt)) + "）</small>") if kt else ""}</h1>\n<p class="meta">'
    if x["ipa"]:
        h += f'<span class="ipa">/{esc(x["ipa"])}/</span> '
    h += f'<span class="tag">{level(x["rank"])}</span> <span class="rank">頻度 {x["rank"]}位</span>'
    for _, lbl, _ in exam:
        h += f' <span class="tag exam">{esc(lbl)}</span>'
    h += "</p>\n"
    terms_line = "、".join(x["terms"][:6])
    if exam:
        seen_notes = []
        for _, _, n in exam:
            if n and n not in seen_notes: seen_notes.append(n)
        notes = "、".join(esc(n) for n in seen_notes)
        h += f'<p class="core exam"><span>{esc("・".join(exam_labels))}</span>{notes or "受験でよく出る単語です。"}</p>\n'
    if terms_line and not (exam and terms_line == x["summary"]):
        h += f'<p class="core"><span>要点</span>{esc(terms_line)}</p>\n'
    h += '<h2>意味</h2>\n'
    blocks = sense_blocks(x["means"])
    fx = {f for f, b in form_of.items() if b == w}
    def ex_li(en, jp, sid=None):
        src = (f'<p class="src"><a href="https://tatoeba.org/ja/sentences/show/{sid}" rel="nofollow noopener">Tatoeba #{sid}</a></p>'
               if sid else "")
        return f'<li><p class="en">{hl(en, w, fx)}</p><p class="ja">{esc(jp)}</p>{src}</li>\n'
    under = {k: [ex_li(eng[i], pairs[i], i) for i in v] for k, v in x["sx"].items()}
    below = [ex_li(eng[i], pairs[i], i) for i in x["rest"]]
    # 書き下ろしの例文（Tatoebaに例文が足りない語）も、合う語義の下に置く
    n_tatoeba = sum(len(v) for v in under.values()) + len(below)
    own = load_examples_extra().get(w, [])[:max(0, MAX_EX - n_tatoeba)]
    keysets = [sense_keys(b) for b in blocks] if own else []
    for en, jp in own:
        k = 0 if len(blocks) == 1 else match_sense(jp, keysets)[0]
        if k is None: below.append(ex_li(en, jp))
        else: under.setdefault(k, []).append(ex_li(en, jp))
    h += '<ol class="senses">\n'
    for k, b in enumerate(blocks):
        parts = split_bullets(b)
        h += "<li>" + "<br>".join(fmt_sense(p) for p in parts[:10])
        if k in under:
            h += '\n<ul class="ex">\n' + "".join(under[k]) + "</ul>\n"
        h += "</li>\n"
    h += "</ol>\n"
    if sum(len([b.strip() for b in m.split(" / ") if b.strip()]) for m in x["means"]) > MAX_SENSES:
        h += '<p class="small">※ 一部の語義を省略しています。</p>\n'
    h += '<div class="adslot" data-slot="mid"></div>\n'
    if below:
        h += f"<h2>{'その他の例文' if under else '例文'}</h2>\n<ul class=\"ex\">\n" + "".join(below) + "</ul>\n"
    h += etym_html(w)
    alpha0 = _ALPHA.setdefault("a", sorted(words))
    import bisect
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
    h += '<h2>辞書順で近い単語</h2>\n<p class="chips">' + " ".join(f'<a href="{n}.html">{n}</a>' for n in neigh) + "</p>\n"
    h += "</article>\n" + foot(up)
    return h

def build_site(words, eng, pairs, form_of):
    for sub in ("w", "list"):
        shutil.rmtree(os.path.join(OUT, sub), ignore_errors=True)
    order = sorted(words, key=lambda w: words[w]["rank"])
    pos = {w: i for i, w in enumerate(order)}
    for w in order:
        write(f"w/{w}.html", word_page(words[w], words, order, pos, eng, pairs, form_of))

    # 検索インデックス: [表記, 遷移先, 要約]
    idx = [[w, w, words[w]["summary"]] for w in order]
    for f, b in form_of.items():
        if b in words:
            idx.append([f, b, words[b]["summary"]])
    for w, ks in KATA_WORDS.items():
        if w in words:
            for k in ks:
                idx.append([k, w, words[w]["summary"]])
    idx.sort(key=lambda r: (words.get(r[1], {}).get("rank", 10**9), r[0]))
    write("assets/index.json", json.dumps(idx, ensure_ascii=False, separators=(",", ":")))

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
    bands = [order[i:i + step] for i in range(0, len(order), step)]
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
        for w in ew:
            note = next((n for k, _, n in words[w]["exam"] if k == spec["key"]), "")
            h += f'<li><a href="../w/{w}.html"><b>{w}</b><span>{esc(note or words[w]["summary"])}</span></a></li>\n'
        h += "</ul>\n" + foot("../")
        write(f'list/{spec["key"]}.html', h)

    # トップ
    h = head(f"{SITE} — 広告の少ない、読みやすい英和辞書", f"英単語の意味・発音・例文をすばやく調べられる無料の英和辞書。{len(words)}語収録。", "")
    h += f"""<section class="hero">
<h1>{SITE}</h1>
<p>調べたい英単語を入力するだけ。意味・発音・日本語訳つきの例文まで、1ページで確認できます。</p>
<p class="small">カタカナ（シャープ、サービス など）でも検索できます。活用形（running など）は、もとの単語のページに案内します。</p>
</section>
<p class="small"><b>NEW</b>　2026/12/24　見出しを約1.5万語から約25万項目に増やしました。take care of のような表現や、heart failure のような専門用語も引けます。単語のページでは、その語を含む表現も見られます。</p>
<h2>よく使われる単語</h2>
<p class="chips">{" ".join(f'<a href="w/{w}.html">{w}</a>' for w in [x for x in order if x not in FEATURED_EXCLUDE][:80])}</p>
<h2>頻度順で探す</h2>
<p class="chips">{" ".join(f'<a href="list/rank-{k}.html">{(k-1)*step+1}〜{min(k*step, len(order))}位</a>' for k in range(1, len(bands)+1))}</p>
<h2>カタカナ語から探す</h2>
<p class="chips"><a href="list/katakana.html">カタカナ語の英語 一覧</a> {" ".join(f'<a href="w/{w}.html">{KATA_WORDS[w][0]}</a>' for w in kw[:24])}</p>
{"".join(f'<h2>{esc(spec["title"])}</h2><p class="chips"><a href="list/{spec["key"]}.html">{esc(spec["title"])} 一覧（{len(ew)}語）</a> ' + " ".join(f'<a href="w/{w}.html">{w}</a>' for w in ew[:24]) + "</p>" for spec, ew in exam_pages)}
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
<li><b>語義</b>: <a href="https://github.com/kujirahand/EJDict" rel="noopener">EJDict-hand</a>（パブリックドメイン／CC0）。収録語義は簡潔なため、辞書としての網羅性は市販の辞書に及びません。</li>
<li><b>大辞典（例文のない項目・語を含む表現・日本語での言い方）</b>: <a href="https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project" rel="noopener">JMdict</a>（<a href="https://www.edrdg.org/" rel="noopener">EDRDG</a>、<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ja" rel="noopener">CC BY-SA 4.0</a>）を英語から引けるように並べ替えたものと、<a href="https://bond-lab.github.io/wnja/" rel="noopener">日本語WordNet</a>（© 2009, 2010 NICT）、英語の説明は <a href="https://wordnet.princeton.edu/" rel="noopener">WordNet 3.0</a>（© Princeton University）です。並べ替えたデータ（big/ 以下）も CC BY-SA 4.0 で利用できます。機械的に並べ替えているため、その英語の訳として合わない日本語が混じることがあります。</li>
<li><b>例文</b>: <a href="https://tatoeba.org/" rel="noopener">Tatoeba</a> プロジェクトの投稿文（<a href="https://creativecommons.org/licenses/by/2.0/fr/" rel="noopener">CC BY 2.0 FR</a>）。各例文のリンクから原文と投稿者を確認できます。例文はユーザー投稿のため、不自然な表現を含む場合があります。Tatoebaに例文が無い単語には、当サイトで書いた例文（出典リンクの無いもの）を載せています。</li>
<li><b>頻度</b>: Tatoeba の英文中の出現頻度から算出しています。一般的な英語全体の頻度とは異なる場合があります。</li>
<li><b>語源</b>: <a href="https://en.wiktionary.org/" rel="noopener">Wiktionary</a>（<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ja" rel="noopener">CC BY-SA 4.0</a>）の語源欄を、加工せず原文（英語）のまま一部抜粋して掲載しています。各ページのリンクから原典と編集履歴を確認できます。</li>
<li><b>発音記号</b>: <a href="https://github.com/cmusphinx/cmudict" rel="noopener">CMU Pronouncing Dictionary</a>（米国発音）から自動変換しています。Copyright (C) 1993-2015 Carnegie Mellon University. All rights reserved.</li>
</ul>
<h2>広告について</h2>
<p>運営費をまかなうため、将来的に広告を表示することがあります。読みやすさを損なわないよう、表示は最小限にします。</p>
<h2>間違いを見つけたら</h2>
<p>語義や例文の誤りに気づいた場合は、<a href="https://github.com/kaitoinoue0921/eigo-tango/issues" rel="noopener">GitHubのIssue</a>からお知らせください。</p>
"""
    about += foot("")
    write("about.html", about)

    pv = head(f"プライバシーポリシー | {SITE}", "プライバシーポリシー", "privacy.html")
    pv += f"""<h1>プライバシーポリシー</h1>
<p>{SITE}（以下「当サイト」）は、以下のとおり利用者の情報を取り扱います。</p>
<h2>アクセス解析・広告について</h2>
<p>当サイトでは、Google 等の第三者配信事業者による広告（Google AdSense）やアクセス解析を導入する場合があります。これらはCookieを使用して、利用者の過去のアクセス情報に基づく広告の配信やアクセス状況の把握を行うことがあります。Cookieは、ブラウザの設定で無効にできます。詳細は <a href="https://policies.google.com/technologies/ads?hl=ja" rel="noopener">Googleの広告に関するポリシー</a> をご覧ください。</p>
<h2>検索について</h2>
<p>検索窓に入力した内容は、お使いのブラウザ内で処理され、当サイトのサーバーには送信されません。</p>
<h2>免責</h2>
<p>当サイトの情報の正確性には注意していますが、内容を保証するものではありません。利用により生じた損害について責任を負いかねます。</p>
<h2>お問い合わせ</h2>
<p><a href="https://github.com/kaitoinoue0921/eigo-tango/issues" rel="noopener">GitHubのIssue</a>からご連絡ください。</p>
"""
    pv += foot("")
    write("privacy.html", pv)

    urls = [""] + ["about.html", "privacy.html"] + [f"list/{L}.html" for L in letters] + ["list/katakana.html"] + \
           [f'list/{spec["key"]}.html' for spec, _ in exam_pages] + \
           [f"list/rank-{n}.html" for n in range(1, len(bands) + 1)] + [f"w/{w}.html" for w in order]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += "".join(f"<url><loc>{BASE_URL}/{u}</loc></url>\n" for u in urls if not u.startswith(("w/", "list/"))) + "</urlset>\n"
    write("sitemap.xml", sm)
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")
    print("built", len(order), "words,", len(urls), "urls")

if __name__ == "__main__":
    main()
