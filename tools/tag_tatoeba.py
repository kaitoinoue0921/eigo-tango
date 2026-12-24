import spacy,glob,json,sys
nlp=spacy.load(glob.glob('m/en_core_web_sm/en_core_web_sm-*')[0],exclude=['ner'])
eng={};jp={}
for l in open('jpn_sentences.tsv',encoding='utf-8'):
    a=l.rstrip('\n').split('\t');jp[a[0]]=a[2]
pairs={}
for l in open('eng-jpn_links.tsv'):
    a=l.split()
    if a[1] in jp:pairs.setdefault(a[0],[]).append(a[1])
for l in open('eng_sentences.tsv',encoding='utf-8'):
    a=l.rstrip('\n').split('\t')
    if a[0] in pairs and 14<=len(a[2])<=95:eng[a[0]]=a[2]
seen=set();items=[]
for i in sorted(eng,key=int):
    k=eng[i].lower().strip('.!? ')
    if k in seen:continue
    seen.add(k);j=[jp[x] for x in pairs[i] if len(jp[x])<=80]
    if j:items.append((i,eng[i],j[0]))
print(len(items),flush=True)
out=open('tagged.jsonl','w')
for doc,(i,e,j) in nlp.pipe(((x[1],x) for x in items),as_tuples=True,batch_size=512,n_process=2):
    out.write(json.dumps([i,e,j,[[t.text,t.lemma_.lower(),t.pos_,t.tag_,t.dep_] for t in doc if not t.is_punct and not t.is_space]],ensure_ascii=False,separators=(',',':'))+'\n')
