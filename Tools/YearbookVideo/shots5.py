import os,cv2,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(HERE,'final_movie.py'),encoding='utf-8').read().split("\nif __name__ ==")[0])
SC=g['SC']
def pick(lay,title=None):
    for s in SC:
        if s['layout']==lay and (title is None or s.get('title')==title): return s
ts=[]
for lay,ti in (('pair','어린이주일'),('quad','여름수련회'),('full','겨울성경학교'),('one','금요기도회'),('pair',None),('one','추수감사주일')):
    s=pick(lay,ti)
    if s: ts.append(s['t0']+1.2); print(lay,ti,round(s['t0'],1))
ims=[cv2.cvtColor(fr_at(int(t*30)),cv2.COLOR_RGB2BGR) for t in ts]
ims=[cv2.resize(i,(960,540)) for i in ims]
while len(ims)%2: ims.append(np.zeros_like(ims[0]))
cv2.imwrite(os.environ['OUTPNG'],np.vstack([np.hstack(ims[i:i+2]) for i in range(0,len(ims),2)]))
