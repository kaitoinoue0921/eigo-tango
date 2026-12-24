"""例文を語義に割り当てる。和訳に語義の言葉が出てくること、英文での品詞が語義の品詞と合うことの両方を条件にする。"""
import json, re
from collections import defaultdict
SPACY = {"動詞": {"VERB", "AUX"}, "名詞": {"NOUN"}, "固有名詞": {"PROPN"}, "形容詞": {"ADJ", "DET", "NUM", "PRON"}, "副詞": {"ADV", "ADP", "SCONJ"},
         "前置詞": {"ADP", "SCONJ", "PART"}, "接続詞": {"SCONJ", "CCONJ"}, "代名詞": {"PRON", "DET"}, "助動詞": {"AUX", "VERB"},
         "間投詞": {"INTJ"}, "冠詞": {"DET", "PRON"}, "不定詞": {"PART"}}
STRICT = {"動詞", "名詞", "形容詞", "副詞"}       # 語義が1つだけなら、品詞だけで割り当ててよいもの
BAD = re.compile(r"\b(sex\w*|fuck\w*|shit\w*|porn\w*|rape[ds]?|penis|vagina|bitch\w*|whore\w*|nigg\w*|suicide|dick|pussy|orgasm\w*|masturbat\w*|condoms?|nude|naked|jews?|nazis?|hitler|zero in)\b", re.I)
NAME = re.compile(r"\b(Tom|Mary|John|Ken|Sami|Layla|Ziri|Yanni)\b")

def load(path, need):
    """need の語を含む例文の一覧。語 -> [(id, 英文, 和訳, 品詞, 元の語, 表記どおりか)]"""
    out = defaultdict(list)
    for line in (l for p in path for l in open(p, encoding="utf-8")):
        i, e, j, toks = json.loads(line)
        if BAD.search(e) or re.search(r"[A-Za-z]{4,}", j): continue
        done = set()
        for text, lem, pos, tag, dep in toks:
            t = text.lower()
            for w in {t, lem}:
                if w in need and w not in done:
                    if pos == "PROPN" and text[0].isupper() and w not in need: continue
                    done.add(w); out[w].append((i, e, j, pos, lem, t == w))
    return out

def quality(c):
    e = c[1]; q = -abs(len(e) - 45) / 18 - 1.2 * bool(NAME.search(e)) - (0 if c[5] else .8)
    if re.search(r"[\"“”;:]|\d", e): q -= .6
    if e.count(".") + e.count("!") + e.count("?") > 1: q -= 1
    return q - (2.5 if c[0][0] == 'W' else int(c[0]) / 4e7)   # Tatoebaを優先し、同点なら古い（確認の進んだ）文

def near(a, b):
    x, y = (set(re.findall(r"[a-z']+", s.lower())) for s in (a, b))
    return len(x & y) / len(x | y) > .55

def assign(w, senses, cands, keys, total=3, max_sense=10):
    """戻り値: ({語義番号: [候補]}, その他[候補])"""
    n = defaultdict(int)
    for s in senses:
        if "base" not in s: n[s["pos"]] += 1
    ks = [keys(s["text"]) if "base" not in s else [] for s in senses]
    by, rest = defaultdict(list), []
    few = sum(c[0][0] != 'W' for c in cands)
    for c in sorted(cands, key=quality, reverse=True)[:1500]:
        best, at = 0, None
        for k, s in enumerate(senses):
            if c[3] not in SPACY.get(s["pos"], ()): continue
            if "base" in s:
                sc = 9 if c[5] and c[4] == s["base"] else 0
            elif any("base" in o and o["base"] == c[4] for o in senses): continue
            else:
                sc = max((wt for rx, wt in ks[k] if rx.search(c[2])), default=0)
                if c[0][0] == 'W' and (sc < 4 or few > 2 or len(c[1]) > 66 or re.search('[−－]|かかるす', c[2])): continue
                sc = sc + 1 if sc else (.5 if n[s["pos"]] == 1 and s["pos"] in STRICT else 0)
            if sc > best: best, at = sc, k
        if at is None:
            if c[0][0] != 'W': rest.append(c)
        else: by[at].append((min(best, 4) + quality(c), c))
    used, out = [], {}
    def take(l, k, m):
        for c in l:
            if m <= 0: return
            if any(c[0] == u[0] or near(c[1], u[1]) for u in used): continue
            used.append(c)
            (out.setdefault(k, []) if k is not None else other).append(c); m -= 1
    other = []
    ranked = {k: [c for _, c in sorted(v, key=lambda t: -t[0])] for k, v in by.items()}
    for k in sorted(ranked):
        if len(out) < max_sense: take(ranked[k], k, 1)
    for k in sorted(ranked):
        if len(used) < total and k in out: take(ranked[k], k, min(1 if len(ranked) > 1 else total, total - len(used)))
    if len(used) < total: take([c for c in rest if c[5]] , None, total - len(used))
    return out, other
