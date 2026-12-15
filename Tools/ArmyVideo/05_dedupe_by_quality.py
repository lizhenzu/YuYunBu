import cv2, numpy as np, json
keep=json.load(open('keep.json')); g=json.load(open('group.json'))
items=[dict(no=r['no'],f=r['f'],album=r['album'],at=r['at'],name=r['name'],box=r['box'],W=r['W'],H=r['H']) for r in keep]
for i in (1,2,3): items.append(dict(no=100+i,f=f'g{i}.jpg',album='단체 사진',at='2026-12',name='',box=g[str(i)]['box'],W=g[str(i)]['W'],H=g[str(i)]['H']))
def feat(it):
    im=cv2.imread('orig/'+it['f']); gr=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    small=cv2.resize(gr,(48,48),interpolation=cv2.INTER_AREA).astype(np.float32); small=(small-small.mean())/(small.std()+1e-6)
    b=[int(v) for v in it['box']]; w=b[2]-b[0]; x0,y0=max(0,b[0]-w//4),max(0,b[1]-w//4); fc=gr[y0:b[3]+w//4,x0:b[2]+w//4]
    fc=cv2.resize(fc,(160,160),interpolation=cv2.INTER_AREA)         # 얼굴 크기를 맞춰 비교
    it['sharp_face']=float(cv2.Laplacian(fc,cv2.CV_64F).var()); it['sharp_all']=float(cv2.Laplacian(cv2.resize(gr,(1000,int(1000*gr.shape[0]/gr.shape[1]))),cv2.CV_64F).var())
    it['facepx']=w; it['mp']=it['W']*it['H']/1e6; return small
fs=[feat(it) for it in items]
n=len(items); par=list(range(n))
def find(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
for i in range(n):
    for j in range(i+1,n):
        c=float((fs[i]*fs[j]).mean())
        same_group=(items[i]['album']=='단체 사진')==(items[j]['album']=='단체 사진')
        if c>0.80 and same_group and items[i]['album']==items[j]['album']: par[find(i)]=find(j)
cl={}
for i in range(n): cl.setdefault(find(i),[]).append(i)
out=[]
for k,m in cl.items():
    m.sort(key=lambda i:-(items[i]['sharp_face']*0.6+items[i]['sharp_all']*0.4)*(items[i]['facepx']**0.5))
    print('묶음',[(items[i]['no'],round(items[i]['sharp_face']),round(items[i]['sharp_all']),int(items[i]['facepx'])) for i in m],'-> 선택',items[m[0]]['no'],items[m[0]]['album'][:12])
    out.append(dict(best=items[m[0]]['no'],all=[items[i]['no'] for i in m]))
json.dump(out,open('dedupe.json','w'))
print('--- 같은 앨범 쌍 유사도 0.45 이상')
for i in range(n):
    for j in range(i+1,n):
        if items[i]['album']==items[j]['album']:
            c=float((fs[i]*fs[j]).mean())
            if c>0.45: print(items[i]['no'],items[j]['no'],round(c,2))
