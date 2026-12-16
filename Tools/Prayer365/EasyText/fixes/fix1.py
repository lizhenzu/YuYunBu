import json,re,sys,time,os
from p365 import edit_form,save
F={
'0101':[("가슴이 뜨겁도록 해를 맞게 하셨으니","가슴 뜨겁게 새해를 맞게 하셨으니",1),("주님의 계획대로 자신의 인생을 이끄시는 손길","주님의 계획대로 아이들의 인생을 이끄시는 손길",1)],
'0105':[("이 아이는 저희들을 따라 이름을 지었으나","이 아이는 저희가 지어 준 이름을 가졌으나",1)],
'0106':[("하신 말씀에 순종하게 하옵소서","하신 말씀을 믿게 하옵소서",1)],
'0108':[("이제 그의 입술에서","또한 그의 입술에서",1)],
'0110':[("저희 가정에 아이들 형제를 주셔서","저희 가정에 아이들을 형제로 주셔서",1),("훌륭한 모습은 칭찬을 아끼지 말게 하옵소서","훌륭한 모습은 아낌없이 칭찬하게 하옵소서",1)],
'0116':[("사랑의 수고를 다하는 즐거움을 주옵소서","사랑의 수고를 다하는 즐거움을 누리게 하옵소서",1),("거룩한 특징이 있기를","거룩한 모습이 있기를",1)],
'0117':[("하소서","하옵소서",2)],
'0123':[("말씀을 가까이 하고","말씀을 가까이하고",1)],
'0124':[("억지로 순종하는 은혜","순종하는 은혜",1)],
'0128':[("온 몸을","온몸을",1)],
'0130':[("주님 밖에 없다고","주님밖에 없다고",1)],
}
def isH(l): l=l.strip(); return l.endswith(',') and len(l)<=30
def size(b): return len(re.sub(r'\s','','\n'.join(l for l in b.split('\n') if not isH(l))))
DO=sys.argv[1]=='save'
for d,L in F.items():
    f=edit_form(d); b=f['body'].replace('\r\n','\n'); nb=b
    for a,c,n in L:
        if nb.count(a)!=n: print(d,'FAIL',a); sys.exit(1)
        nb=nb.replace(a,c)
    hb=[l for l in b.split('\n') if isH(l)]; hn=[l for l in nb.split('\n') if isH(l)]
    base=json.load(open(f'pre_{d}.json')).replace('\r\n','\n') if os.path.exists(f'pre_{d}.json') else b
    r=size(nb)/size(base)
    ok=hb==hn and nb.strip().endswith('아멘.') and 0.78<=r<=1.0
    print(d,f'{r:.0%}','OK' if ok else 'CHECK FAIL')
    if not ok: sys.exit(1)
    if DO:
        json.dump(b,open(f'prefix1_{d}.json','w'),ensure_ascii=False)
        st=save(d,f['title'],f['verseRef'],f['verseText'],nb,f['isReviewed']); time.sleep(1)
        v=edit_form(d)
        good=v['body'].replace('\r\n','\n').strip()==nb.strip() and v['title']==f['title'] and v['verseRef']==f['verseRef'] and v['verseText']==f['verseText']
        print('  saved',st[0],'verified',good)
        if not good: sys.exit(1)
    time.sleep(1)
