#!/usr/bin/env python3
"""日本語WordNet（NICT）の対訳例文を取り出す。 python3 tools/tag_wordnet.py <wn-data-jpn.tab> <spacyモデルのフォルダ> <出力 wn_tagged.jsonl>
完全な文だけを残す。和訳の質にむらがあるので、examples.py では和訳が語義の言葉を含むときだけ使う。"""
import json, re, sys, spacy
nlp = spacy.load(sys.argv[2], exclude=["ner"]); en, ja = {}, {}
for l in open(sys.argv[1], encoding="utf-8"):
    a = l.rstrip("\n").split("\t")
    if a[1] in ("eng:exe", "jpn:exe"): (en if a[1][0] == "e" else ja)[a[0], a[2]] = a[3].strip()
items = []
for k, e in en.items():
    j = ja.get(k, "")
    if not (15 <= len(e) <= 95 and 5 <= len(j) <= 60) or re.search(r"[\"“”;]|--|\.\.\.", e) or re.search(r"[A-Za-z]{3,}|[;；]|にに|をを|のの|がが", j): continue
    items.append((k[0], e, j))
seen = set(); n = 0
with open(sys.argv[3], "w", encoding="utf-8") as f:
    for doc, (i, e, j) in nlp.pipe(((x[1][0].upper() + x[1][1:], x) for x in items), as_tuples=True, batch_size=256):
        root = [t for t in doc if t.dep_ == "ROOT"][0]
        if root.pos_ not in ("VERB", "AUX") or not any(t.dep_ in ("nsubj", "nsubjpass", "expl") and t.head == root for t in doc) or root.tag_ in ("VBG", "VBN") and not any(c.dep_ in ("aux", "auxpass") for c in root.children): continue
        if e.lower() in seen: continue
        seen.add(e.lower()); n += 1
        s = doc.text if doc.text[-1] in ".!?" else doc.text + "."
        f.write(json.dumps(["W" + i, s, j if j[-1] in "。？！" else j + "。", [[t.text, t.lemma_.lower(), t.pos_, t.tag_, t.dep_] for t in doc if not t.is_punct]], ensure_ascii=False) + "\n")
print(len(items), n)
