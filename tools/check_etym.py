"""Geminiの語源解説を検査し、問題が無ければ JSON にする。 使い方: python3 tools/check_etym.py 依頼フォルダ 出力フォルダ [保存先json]"""
import json, re, sys, os
D, G, OUT = sys.argv[1] + '/', sys.argv[2], (sys.argv[3:] or [None])[0]
res, bad = {}, 0
for k in (1, 2):
    want = [l.split('|')[1:3] for l in open(D + f'words_{k}.txt', encoding='utf-8')]
    p = f'{G}/output_{k}.txt'
    if not os.path.exists(p): print('なし', p); bad += 1; continue
    got = {}
    for l in open(p, encoding='utf-8-sig'):
        l = l.strip().replace('\\', '')
        if not l: continue
        a = [x.strip() for x in l.split('|')]
        if len(a) != 4: print('項目数', l[:90]); bad += 1; continue
        if a[0] in got: print('重複', a[0]); bad += 1
        got[a[0]] = a[1:]
    ws = [w for w, _ in want]
    if ws != list(got): print(k, '不足', [w for w in ws if w not in got], '余分', [w for w in got if w not in ws])
    for w, gloss in want:
        if w not in got: bad += 1; continue
        parts, story, note = got[w]; er = []; ps = []
        for x in parts.split('+') if parts else []:
            if x.count('=') != 1: er.append('部品の形 ' + x); continue
            q, m = (y.strip() for y in x.split('='))
            if not q or not m: er.append('部品が空 ' + x)
            ps.append({'p': q, 'm': m})
        pos = 0
        for q in ps:
            s = re.sub(r'\(.*?\)', '', q['p']).strip('-').lower(); i = w.find(s, pos)
            if i < 0: er.append('部品がつづりに無い ' + q['p'])
            else: pos = i + len(s)
        if len(ps) == 1: er.append('部品が1つ')
        if not story.endswith('。'): er.append('文末')
        if not 25 <= len(story) <= 170: er.append(f'長さ{len(story)}')
        if '→' not in story and 'はっきり' not in story: er.append('矢印なし')
        if '「' not in story: er.append('訳の「」なし')
        if re.search(r'[*`#]|https?:|\[cite', parts + story + note): er.append('記号')
        if note and not re.search('[A-Za-z]', note): er.append('補足に英語なし')
        if er: bad += 1; print(k, w, er, '|', story[:70])
        res[w] = {'parts': ps, 'story': story, **({'note': note} if note else {})}
print('語数', len(res), '要確認', bad)
if OUT: json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
