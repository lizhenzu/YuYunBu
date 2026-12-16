import json,re,sys,time,os
from p365 import edit_form,save
F={
'0203':[("받게 하소서","받게 하옵소서",1)],
'0205':[("저의 아이가 하나님 앞에서 입으로 고백하고 그대로 믿는 믿음을 주옵소서","저의 아이에게 하나님 앞에서 입으로 고백하고 그대로 믿는 믿음을 주옵소서",1)],
'0206':[("귀담아 듣게","귀담아듣게",1)],
'0207':[("가까이 하","가까이하",0)],
'0210':[("알지 못한 채 사는 교만한 이들","알지 못한 채 사는 이들",1),("가까이 하","가까이하",0)],
'0212':[("거룩한 것만 듣게. 불의한 말은 듣지 말게 해","거룩한 것만 듣게 하시고, 불의한 말은 듣지 않게 해",1),("우레처럼 들려서 힘차게 하옵소서","우레처럼 들려 힘이 되게 하옵소서",1)],
'0214':[("그들의 마음을 덮기","그의 마음을 덮기",1)],
'0215':[("가까이 하","가까이하",0)],
'0216':[("나실인(하나님께 구별되어 바쳐진 사람)으로 보는","나실인(하나님께 구별되어 바쳐진 사람)처럼 보는",1),("가까이 하","가까이하",0)],
'0220':[("귀담아 듣게","귀담아듣게",1)],
'0221':[("부지런하게 하소서","부지런하게 하옵소서",1)],
'0227':[("선언하셨음을 사모하게 하옵소서","선언하셨음을 기억하게 하옵소서",1)],
}
def isH(l): l=l.strip(); return l.endswith(',') and len(l)<=30
def size(b): return len(re.sub(r'\s','','\n'.join(l for l in b.split('\n') if not isH(l))))
DO=sys.argv[1]=='save'
for d,L in F.items():
    f=edit_form(d); b=f['body'].replace('\r\n','\n'); nb=b
    for a,c,n in L:
        if (nb.count(a)!=n) if n else (nb.count(a)<1): print(d,'FAIL',a); sys.exit(1)
        nb=nb.replace(a,c)
    hb=[l for l in b.split('\n') if isH(l)]; hn=[l for l in nb.split('\n') if isH(l)]
    base=json.load(open(f'pre_{d}.json')).replace('\r\n','\n') if os.path.exists(f'pre_{d}.json') else b
    r=size(nb)/size(base)
    ok=hb==hn and nb.strip().endswith('아멘.') and 0.78<=r<=1.0
    print(d,f'{r:.0%}','OK' if ok else 'CHECK FAIL')
    if not ok: sys.exit(1)
    if DO:
        json.dump(b,open(f'prefix2_{d}.json','w'),ensure_ascii=False)
        st=save(d,f['title'],f['verseRef'],f['verseText'],nb,f['isReviewed']); time.sleep(1)
        v=edit_form(d)
        good=v['body'].replace('\r\n','\n').strip()==nb.strip() and v['title']==f['title'] and v['verseRef']==f['verseRef'] and v['verseText']==f['verseText']
        print('  saved',st[0],'verified',good)
        if not good: sys.exit(1)
    time.sleep(1)
