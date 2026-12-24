#!/usr/bin/env python3
"""公開済みのページから、リポジトリに無かった元データを取り出して tools/content/ に置く（2026-12-24に一度だけ実行）。
  site_words.json  … 見出し語（頻度順）と試験リストの注
  senses_extra.json … EJDict（big/e）に無い、サイト独自に足した語義
  etym_en.json     … Wiktionaryの語源（原文）
"""
import glob, html, json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = os.path.join(R, "tools", "content")
rd = lambda p: open(os.path.join(R, p), encoding="utf-8").read()
big = {}
for f in glob.glob(os.path.join(R, "big/e/*.json")): big.update(json.load(open(f, encoding="utf-8")))
row = re.compile(r'<li><a href="\.\./w/([^"]+)\.html"><b>[^<]*</b><span>([^<]*)</span>')
order = []
for n in range(1, 32): order += [m[0] for m in row.findall(rd(f"list/rank-{n}.html"))]
exam = {k: {w: html.unescape(t) for w, t in row.findall(rd(f"list/{k}.html"))} for k in ("eiken-p1", "eiken-2", "toefl", "juken", "igaku")}
norm = lambda s: re.sub(r"[\s『』/;,、・。.()（）\[\]]|《[^》]*》|〈[^〉]*〉|【[^】]*】", "", s)
extra, etym = {}, {}
for w in order:
    t = rd(f"w/{w}.html")
    m = re.search(r'<ol class="senses">\n(.*?)\n</ol>', t, re.S)
    body = re.sub(r'\n<ul class="ex">.*?</ul>\n', "", m[1], flags=re.S)
    have = norm("".join(big.get(w, {}).get("e", [])))
    for li in re.findall(r"<li>(.*?)</li>", body, re.S):
        s = html.unescape(re.sub(r"<br>", "・", re.sub(r"</?b>", lambda q: "』" if "/" in q[0] else "『", li)))
        s = re.sub(r"<[^>]+>", "", s).strip()
        if norm(s) and norm(s) not in have: extra.setdefault(w, []).append(s)
    m = re.search(r'<p lang="en">(.*?)</p>', t, re.S)
    if m: etym[w] = html.unescape(m[1])
dump = lambda o, f: open(os.path.join(C, f), "w", encoding="utf-8").write(json.dumps(o, ensure_ascii=False, separators=(",", ":")))
dump({"order": order, "exam": exam}, "site_words.json"); dump(extra, "senses_extra.json"); dump(etym, "etym_en.json")
print(len(order), {k: len(v) for k, v in exam.items()}, "extra", len(extra), "etym", len(etym))
