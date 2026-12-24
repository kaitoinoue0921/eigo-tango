"""big/e（EJDict、品詞つき）から語義を読む。1語義 = dict(pos=品詞, tags=[自/他/可算/不可算], text=EJDict記法の訳, base=活用形の元の語)"""
import glob, json, os, re
import sense_tags
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = os.path.join(ROOT, "tools", "content")
LAB = {"自": ("動詞", "自"), "他": ("動詞", "他"), "動": ("動詞", None), "C": ("名詞", "可算"), "U": ("名詞", "不可算"), "名": ("名詞", None),
       "固": ("固有名詞", None), "形": ("形容詞", None), "副": ("副詞", None), "前": ("前置詞", None), "接": ("接続詞", None),
       "代": ("代名詞", None), "助": ("助動詞", None), "間": ("間投詞", None), "冠": ("冠詞", None), "略": ("略語", None), "縮": ("短縮形", None)}
NOTE = {"米", "英", "話", "俗", "古", "文"}
WN = {"名": "noun", "動": "verb", "形": "adj", "副": "adv"}
MINOR = re.compile(r"元素記号|化学記号|アルファベットの第|ローマ数字|\(音階の\)|字型\[の物\]")
FORM = re.compile(r"^\(?([a-z]+)\)?\s*の.*(過去|分詞|三人称|複数|比較級|最上級)")
BE = re.compile(r"^be(動詞)?の")

def load_big():
    big = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "big/e/*.json"))): big.update(json.load(open(f, encoding="utf-8")))
    return big

def parse_block(b, prev):
    pos, tags, notes = None, [], []
    b = re.sub(r"【[^】]*】", "", b).strip()
    while True:
        m = re.match(r"(?:《([^》]{1,2})》|〈([CU])〉|\{([^}]{1,2})\})\s*", b)
        t = m and (m[1] or m[2] or m[3])
        if t in LAB:
            p, tg = LAB[t]
            if pos is None: pos = p
            if tg and p == pos and tg not in tags: tags.append(tg)
        elif t in NOTE: notes.append(t)
        else: break
        b = b[m.end():]
        b = re.sub(r"^【[^】]*】", "", b).strip()
    b = re.sub(r"〈[CU]〉", "", b).strip()
    if notes: b = "《" + "・".join(notes) + "》" + b
    return pos, tags, b

def load_senses(order, igaku):
    big = load_big()
    extra = json.load(open(os.path.join(C, "senses_extra.json"), encoding="utf-8"))
    fixes = json.load(open(os.path.join(C, "senses_fix.json"), encoding="utf-8"))
    adj = sense_tags.adjective_stems(m for w in order for m in big.get(w, {}).get("e", []))
    out, ipa2 = {}, {}
    for w in order:
        ent = big.get(w, {}); own = extra.get(w, [])
        allowed = {}
        for x in ent.get("w", []): allowed[WN[x[0]]] = allowed.get(WN[x[0]], 0) + 1
        ss = []
        for m in fixes.get(w) or ent.get("e", []):
            i = re.search(r"【([^】|;]*)", m)
            if i and w not in ipa2 and re.search(r"[^\x00-\x7f]", i[1]): ipa2[w] = i[1].strip()
            prev = None
            for b in m.split(" / "):
                pos, tags, t = parse_block(b, prev)
                if not re.sub(r"[\s;,、。…]", "", re.sub(r"《[^》]*》", "", t)):
                    if not t: continue
                    if pos is None: continue
                if t in ("《独立用法》", "短縮文"): continue
                if pos is None:
                    if w == "to" and re.match(r"《(名詞|形容詞|副詞)的用法|《文全体", t): pos = "不定詞"
                    elif w == "a" and t == "answer": pos = "略語"
                    elif re.match(r"《名詞の前に|《補語", t): pos = "形容詞"
                    else: pos = prev or sense_tags.tag_blocks(w, [t], {w: allowed}, adj)[0]
                ss.append(dict(pos=pos, tags=tags, text=t)); prev = pos
        for t in own:   # EJDictに無い語と、医学英語の語義
            if fixes.get(w): continue
            pos, tags, t = parse_block(t, None)
            if not pos: pos = sense_tags.tag_blocks(w, [t], {w: allowed}, adj)[0]
            ss.append(dict(pos=pos or "", tags=tags, text=t))
        for s in ss:
            m = FORM.match(re.sub(r"[『』]", "", s["text"]))
            if m and m[1] != w: s["base"] = m[1]
            elif BE.match(s["text"]) and w != "be": s["base"] = "be"
        main = any(s["pos"] not in ("略語", "固有名詞") and not MINOR.search(s["text"]) for s in ss)
        def key(s):
            if not main: return 0
            if MINOR.search(s["text"]): return 3
            return 2 if s["pos"] == "略語" else 0
        ss.sort(key=key)
        if w in ("a", "an"): ss.sort(key=lambda s: s["pos"] != "冠詞")
        if w in igaku and own: ss.sort(key=lambda s: not any(s["text"] in t for t in own))   # 医学英語は医学の語義を先に
        seen = set(); out[w] = [s for s in ss if not ((s["pos"], s["text"]) in seen or seen.add((s["pos"], s["text"])))]
    return out, ipa2, big
