#!/usr/bin/env python3
"""日本語から英語を引く索引を big/e から作る。 python3 tools/build_ja.py
出力: big/ja/<先頭の文字の16進>.json … {日本語: [英語の見出し, ...]}（関連の強い順、最大12）"""
import json, math, os, re, shutil
from collections import defaultdict
from senses import load_big, ROOT, C, parse_block
big = load_big()
site = json.load(open(os.path.join(C, "site_words.json"), encoding="utf-8")); rank = {w: i + 1 for i, w in enumerate(site["order"])}
extra = json.load(open(os.path.join(C, "senses_extra.json"), encoding="utf-8"))
JA = re.compile(r"[぀-ヿ一-鿿々]")
D = defaultdict(dict)
def add(ja, en, sc):
    ja = ja.strip(" …・")
    if not (1 <= len(ja) <= 16) or not JA.search(ja) or re.search(r"[()\[\]『』《》〈〉A-Za-z]", ja): return
    d = D[ja]; d[en] = min(sc, d[en]) - 1.2 if en in d and abs(sc - d[en]) > 1e-9 else sc
VULGAR = re.compile(r"\b(ass\w*|fuck\w*|shit\w*|cunt|bitch\w*|whore|dick|cock|pussy|nigg\w*|faggot|slut\w*|tits?|boobs?|bastard|radiation brain)\b", re.I)
for k, e in big.items():
    if VULGAR.search(k): continue
    h = e.get("h", k); r = rank.get(k)
    base = math.log10(r) * .7 if r else 3.3 + .15 * k.count(" ")
    n = len(e.get("j", []))
    for i, x in enumerate(e.get("j", [])):
        sc = base + min(i, 8) * .35 + (1.5 if len(x) > 2 and x[2] else 0)
        add(x[0], h, sc)
        if len(x) > 1 and x[1]: add(x[1], h, sc + .3)
    k_ = 0
    for m in e.get("e", []):
        for b in m.split(" / "):
            _, _, t = parse_block(b, None); t = re.sub(r"《[^》]*》|〈[^〉]*〉|\([^)]*\)", "", t)
            for q in re.split(r"[,;、]", t):
                q = re.sub(r"^…?[をにがのと]", "", q.strip()) if q.strip().startswith("…") else q
                core = "『" in q
                add(re.sub(r"[『』]", "", q), h, base + (.2 if core else 1.4) + min(k_, 8) * .25)
            k_ += 1
for q in ("私", "わたし", "僕", "俺"): add(q, "I", 0)
for w, l in extra.items():
    for t in l:
        for q in re.split(r"[,;、]", re.sub(r"\([^)]*\)", "", t)): add(re.sub(r"[『』]", "", q), w, .3)
for w, t in site["exam"]["igaku"].items():
    for q in re.split(r"[・、]", t.split("。")[0]): add(q, w, .2)
for l in open(os.path.join(C, "igaku_terms.txt"), encoding="utf-8"):
    if l[0] != "#":
        a = l.split("|")
        for i, q in enumerate(a[2].split(",")): add(q, a[0], .1 + i * .3)
out = os.path.join(ROOT, "big", "ja"); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
sh = defaultdict(dict)
for ja, d in D.items(): sh[f"{ord(ja[0]):x}"][ja] = [en for en, _ in sorted(d.items(), key=lambda t: (t[1], t[0]))[:12]]
for s, o in sh.items():
    open(f"{out}/{s}.json", "w", encoding="utf-8").write(json.dumps(dict(sorted(o.items())), ensure_ascii=False, separators=(",", ":")))
print(len(D), "語", len(sh), "ファイル")
for q in "心不全 走る はしる 食べる 病変 美しい 私 発作 見つける しんふぜん 経済 諦める 壊死 肺炎 説明する 犬".split(): print(q, D.get(q) and sh[f"{ord(q[0]):x}"][q][:8])

# ---- 医学英語の「その語を含む表現」は、医学の表現を先に並べ直す
MEDJ = re.compile("症|癌|腫|炎|療|病|薬|血|臓|梗塞|手術|検査|障害|麻痺|感染|不全|圧|感覚|骨|神経|筋|動脈|静脈|細胞|診|患|線量|照射|壊死|化学|免疫|肺|脳|腎|肝|胃|腸|皮膚")
med = list(site["exam"]["igaku"]) + [l.split("|")[0] for l in open(os.path.join(C, "igaku_terms.txt"), encoding="utf-8") if l[0] != "#"]
want = set(med); hit = defaultdict(list)
for k, e in big.items():
    if " " not in k and "-" not in k or VULGAR.search(k): continue
    for w in {x for x in re.findall("[a-z]+", k)} & want:
        ja = e.get("s", ""); pri = (0 if e.get("e") else 1) + (0 if MEDJ.search(ja) else 3) + (2 if re.search(r"[A-Z0-9]", e.get("h", k)) else 0)
        hit[w].append((pri, k.count(" "), len(k), e.get("h", k), ja))
fs = defaultdict(list)
for w in hit: fs[re.sub(r"[^a-z0-9]", "_", (w + "___")[:2])].append(w)
for s2, ws in fs.items():
    f = os.path.join(ROOT, "big", "p", s2 + ".json"); d = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    for w in ws: d[w] = {"n": len(hit[w]), "l": [[h, j] for *_, h, j in sorted(hit[w])[:150]]}
    open(f, "w", encoding="utf-8").write(json.dumps(dict(sorted(d.items())), ensure_ascii=False, separators=(",", ":")))
print("表現の並べ替え", len(hit), [x[3] for x in sorted(hit["radiation"])[:12]], [x[3] for x in sorted(hit["hypertension"])[:8]])
