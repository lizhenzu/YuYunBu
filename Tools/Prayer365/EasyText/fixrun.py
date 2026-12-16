import json,re,sys,time,os
from p365 import edit_form,save
ns={};exec(open(sys.argv[2]).read(),ns);F=ns['F']
def isH(l): l=l.strip(); return l.endswith(',') and len(l)<=30
def size(b): return len(re.sub(r'\s','','\n'.join(l for l in b.split('\n') if not isH(l))))
DO=sys.argv[1]=='save'
TAG=os.path.basename(sys.argv[2])[:-3]
for d,L in F.items():
    f=edit_form(d); b=f['body'].replace('\r\n','\n'); nb=b
    for a,c,n in L:
        ls=nb.split('\n'); body='\n'.join(l for l in ls if not isH(l))
        if (body.count(a)!=n) if n else (body.count(a)<1):
            if os.environ.get('SOFT') and not n: continue
            print(d,'FAIL',a); sys.exit(1)
        nb='\n'.join(l if isH(l) else l.replace(a,c) for l in ls)
    hb=[l for l in b.split('\n') if isH(l)]; hn=[l for l in nb.split('\n') if isH(l)]
    base=json.load(open(f'pre_{d}.json')).replace('\r\n','\n') if os.path.exists(f'pre_{d}.json') else b
    r=size(nb)/size(base)
    ok=hb==hn and nb.strip().endswith('아멘.') and 0.78<=r<=1.0
    print(d,f'{r:.0%}','OK' if ok else 'CHECK FAIL')
    if not ok: sys.exit(1)
    if DO:
        json.dump(b,open(f'bk_{TAG}_{d}.json','w'),ensure_ascii=False)
        st=save(d,f['title'],f['verseRef'],f['verseText'],nb,f['isReviewed']); time.sleep(1)
        v=edit_form(d)
        good=v['body'].replace('\r\n','\n').strip()==nb.strip() and v['title']==f['title'] and v['verseRef']==f['verseRef'] and v['verseText']==f['verseText']
        print('  saved',st[0],'verified',good)
        if not good: sys.exit(1)
    time.sleep(1)
