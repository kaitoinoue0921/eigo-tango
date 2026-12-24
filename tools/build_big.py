#!/usr/bin/env python3
"""大辞典の層を作る。 python3 tools/build_big.py <データのフォルダ>

例文・語源つきの約1.5万語（w/*.html、build.py）とは別に、見出しと訳だけの項目を大量に足す。
  EJDict-hand (CC0)、JMdict (CC BY-SA 4.0、和英を逆引き)、日本語WordNet (NICT)＋Princeton WordNet
必要なもの（フォルダの中）:
  ej/EJDict-master/src/*.txt   https://github.com/kujirahand/EJDict
  jamdict.db                   pip の jamdict-data に入っている jamdict.db.xz を展開したもの
  jpn.tab                      https://github.com/omwn/omw-data の wns/jpn/wn-data-jpn.tab
  wordnet/                     https://github.com/nltk/nltk_data の wordnet.zip
出力: big/e/<頭3文字>.json（項目） big/p/<頭2文字>.json（語→その語を含む表現） big/meta.json
"""
import glob,json,os,re,shutil,sqlite3,sys
from collections import defaultdict
D=sys.argv[1];ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));OUT=os.path.join(ROOT,'big')
E={}  # キー(小文字) -> {h:見出し, e:[EJDictの訳], j:{日本語:(点,読み,注)}, w:[[品詞,[日本語],英語の説明]]}
def ent(h):
    k=re.sub(r'\s+',' ',h.lower()).strip()
    e=E.setdefault(k,dict(h=h,e=[],j={},w=[]))
    if h==k:e['h']=h  # 小文字の見出しがあれば、そちらを使う（AS より as）
    return e
OKHEAD=re.compile(r"[A-Za-z0-9][A-Za-z0-9 '’.,&/+-]*$")
# ---- EJDict
for f in sorted(glob.glob(os.path.join(D,'ej/EJDict-master/src/*.txt'))):
    for line in open(f,encoding='utf-8'):
        line=line.rstrip('\n')
        if '\t' not in line or line[0]=='#':continue
        heads,mean=line.split('\t',1)
        for h in heads.split(','):
            h=h.strip()
            if h and re.search('[A-Za-z]',h):
                e=ent(h)
                if mean not in e['e']:e['e'].insert(0,mean) if h.islower() else e["e"].append(mean)
nej=len(E)
# ---- JMdict（和英）を逆引き
c=sqlite3.connect(os.path.join(D,'jamdict.db'))
def rows(sql):
    d=defaultdict(list)
    for r in c.execute(sql):d[r[0]].append(r[1:])
    return d
kanji=rows('select idseq,text,id from Kanji order by id');kana=rows('select idseq,text,id from Kana order by id')
kpri={r[0] for r in c.execute("select kid from KJP where text in ('news1','ichi1','spec1','spec2','gai1')")}
rpri={r[0] for r in c.execute("select kid from KNP where text in ('news1','ichi1','spec1','spec2','gai1')")}
kinf={r[0] for r in c.execute('select kid from KJI')}
pos=rows('select sid,text from pos');misc=rows('select sid,text from misc');gloss=rows("select sid,text from SenseGloss where lang in ('','eng') or lang is null order by rowid")
senses=rows('select idseq,ID from Sense order by ID')
BAD=re.compile('archaism|obsolete|obscure|vulgar|derogatory|archaic|rare',re.I)
for seq,ss in senses.items():
    ks=[k for k in kanji.get(seq,[]) if k[1] not in kinf] or kanji.get(seq,[]);rs=kana.get(seq,[])
    if not rs:continue
    pri=any(k[1] in kpri for k in kanji.get(seq,[])) or any(r[1] in rpri for r in rs)
    last=[]
    for si,(sid,) in enumerate(ss):
        p=[x[0] for x in pos.get(sid,[])] or last;last=p
        m=' '.join(x[0] for x in misc.get(sid,[]))
        usekana=not ks or 'kana alone' in m
        jp=rs[0][0] if usekana else ks[0][0];read='' if usekana else rs[0][0]
        verb=any('verb' in x.lower() and 'adverb' not in x.lower() for x in p)
        gs=[g[0] for g in gloss.get(sid,[])]
        for gi,g in enumerate(gs):
            note='、'.join(re.findall(r'\(([^()]*)\)',g))[:60]
            h=re.sub(r'\s*\([^()]*\)\s*',' ',g).strip(' .;!?')
            h=re.sub(r'\s+',' ',h)
            isv=h.startswith('to ') and verb
            if isv:h=h[3:]
            h=re.sub(r'^(a|an|the) (?=\w)','',h)
            if not h or len(h)>48 or h.count(' ')>5 or not OKHEAD.match(h) or not re.search('[A-Za-z]{2}',h):continue
            score=(8 if pri else 0)-min(si,4)*1.5-min(gi,4)-(12 if BAD.search(m) else 0)-(2 if note else 0)+(2 if len(gs)<4 else 0)
            e=ent(h);old=e['j'].get(jp)
            if not old or old[0]<score:e['j'][jp]=(score,read,note)
njm=len(E)-nej
# ---- 日本語WordNet
jw=defaultdict(list)
for line in open(os.path.join(D,'jpn.tab'),encoding='utf-8'):
    if line[0]=='#':continue
    a=line.rstrip('\n').split('\t')
    if a[1]=='jpn:lemma':
        t=a[2].replace('_',' ').replace('+','').strip()
        if t not in jw[a[0]]:jw[a[0]].append(t)
PN={'n':'名','v':'動','a':'形','r':'副'}
for name,q in (('noun','n'),('verb','v'),('adj','a'),('adv','r')):
    for line in open(os.path.join(D,'wordnet','data.'+name),encoding='utf-8'):
        if line[0]==' ':continue
        a=line.split(' ');n=int(a[3],16);ja=jw.get(a[0]+'-'+q)
        if not ja:continue
        d=line.split(' | ')[1].split('; "')[0].strip()[:110]
        for i in range(n):
            h=re.sub(r'\(\w+\)$','',a[4+2*i]).replace('_',' ')
            if not OKHEAD.match(h):continue
            # カタカナ・漢字まじりを先に、1見出しの同じ品詞は多いものを後ろへ
            ent(h)['w'].append([PN[q],ja[:8],d])
nwn=len(E)-nej-njm
# ---- 書き出し
shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT+'/e');os.makedirs(OUT+'/p')
key=lambda k,n:re.sub(r'[^a-z0-9]','_',(k+'___')[:n])
shard=defaultdict(dict);phr=defaultdict(lambda:defaultdict(list))
def short(e):
    if e['e']:
        t=re.sub(r'《[^》]*》|〈[^〉]*〉|【[^】]*】|[『』]','',e['e'][0]);t=re.sub(r'\([^()]*\)|《[^》]*$','',t);t=re.split(r'[/;・]',t)[0].strip(' ,、')
        if t:return t[:26]
    if e['j']:return '、'.join(j for j,_ in sorted(e['j'].items(),key=lambda x:-x[1][0])[:3])[:30]
    return '、'.join(e['w'][0][1][:3])[:30] if e['w'] else e['e'][0][:26]
STOP=set("a an the of to in on at for and or by with from as is be it one's one oneself someone something not no that s".split())
for k,e in E.items():
    j=[[x,v[1],v[2]] if v[2] else [x,v[1]] if v[1] else [x] for x,v in sorted(e['j'].items(),key=lambda x:-x[1][0])[:14]]
    o={'h':e['h']} if e['h']!=k else {}
    if e['e']:o['e']=e['e']
    if j:o['j']=j
    if e['w']:o['w']=e['w'][:10]
    o['s']=short(e)
    shard[key(k,3)][k]=o
    ws=re.findall(r"[a-z]+(?:'[a-z]+)?",k)
    if ' ' in k or '-' in k:
        rank=(0 if e['e'] else 1 if e['j'] and max(v[0] for v in e['j'].values())>4 else 2,len(ws),k)
        for w in {x.split("'")[0] for x in ws}-STOP:
            if len(w)>1:phr[key(w,2)][w].append((rank,e['h'],o['s']))
dump=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':'))
for s,o in shard.items():open(f'{OUT}/e/{s}.json','w',encoding='utf-8').write(dump(dict(sorted(o.items()))))
for s,o in phr.items():
    open(f'{OUT}/p/{s}.json','w',encoding='utf-8').write(dump({w:{'n':len(l),'l':[[h,t] for _,h,t in sorted(l)[:150]]} for w,l in sorted(o.items())}))
# 不規則変化（took→take）。活用形で引いた表現を元に戻すのに使う
irr={}
for q in('noun','verb'):
    for line in open(os.path.join(D,'wordnet',q+'.exc'),encoding='utf-8'):
        a=line.split()
        if '_' not in line and a[0]!=a[1]:irr[a[0]]=a[1]
open(OUT+'/irr.json','w').write(dump(irr))
multi=sum(' ' in k for k in E)
meta=dict(entries=len(E),phrases=multi,ejdict=nej,jmdict=njm,wordnet=nwn)
open(OUT+'/meta.json','w').write(dump(meta));print(meta)
