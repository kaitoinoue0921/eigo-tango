# 語根ページだけを作り、単語ページ・トップ・sitemap に増えた分を差し込む（全体を組み直すデータが無いとき用）。リポジトリの直下で python3 tools/apply_roots.py
import sys,re,os
sys.path.insert(0,'tools'); import build as B
words={f[:-5] for f in os.listdir('w') if f.endswith('.html')}
L=B.load_guides(); R=B.guides_of('roots')
miss={s:[w for w in g['words'] if w not in words] for s,g in R.items()}; print('単語ページ無し',{k:v for k,v in miss.items() if v})
B.build_guides(words)
n=0
for w in sorted({w for g in R.values() for w in g['words']}&words):
    p=f'w/{w}.html'; h=open(p).read()
    li=''.join(f'<li><a href="../guide/{s}.html">{B.esc(g["title"])}</a></li>' for s,g in R.items() if w in g['words'])
    if li in h: continue
    k='<h2>この単語が出てくる解説</h2>\n<ul class="gl">'; z='<h2>辞書順で近い単語</h2>'
    if k in h: i=h.index('</ul>',h.index(k)); h=h[:i]+li+h[i:]
    else: assert h.count(z)==1,w; h=h.replace(z,k+li+'</ul>\n'+z)
    open(p,'w').write(h); n+=1
print('単語ページ',n)
h=open('index.html').read(); sec='<h2>語根で覚える英単語</h2>'
if sec not in h:
    z='<section id="recent" hidden>'; assert h.count(z)==1
    b=sec+'\n<ul class="gl">'+''.join(f'<li><a href="guide/{s}.html">{B.esc(g["title"])}</a></li>' for s,g in list(R.items())[:5])+f'<li><a href="guide/roots.html">すべての語根（{len(R)}本）</a></li></ul>\n'
    open('index.html','w').write(h.replace(z,b+z))
m=open('sitemap.xml').read(); ls=m.splitlines(True)
def add(after,u):
    global ls
    i=next(i for i,l in enumerate(ls) if f'/{after}</loc>' in l)
    if not any(f'/{u}</loc>' in l for l in ls): ls.insert(i+1,ls[i].replace(after,u))
add('guide/index.html','guide/roots.html'); prev=f'guide/{B.GUIDE_ORDER[-1]}.html'
for s in B.ROOT_ORDER: add(prev,f'guide/{s}.html'); prev=f'guide/{s}.html'
open('sitemap.xml','w').write(''.join(ls))
