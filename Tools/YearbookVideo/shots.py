import sys,os,cv2,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(HERE,'render4.py'),encoding='utf-8-sig').read().split("if __name__")[0]
g={'__file__':os.path.join(HERE,'render4.py'),'__name__':'r4'}; exec(compile(src,'r4','exec'),g)
SC=g['SC']; out=sys.argv[1]; pick=[]
for lay in ('quad','full','pair','one'):
    k=next((i for i,s in enumerate(SC) if s['layout']==lay and i>5),None)
    if k: pick.append((lay,k,SC[k]['t0']+SC[k]['dur']*0.7)); pick.append((lay+'_tr',k,SC[k]['t0']+0.25))
tr=[k for k in g['TRNAME']][:6]
for k in tr[:6]: pick.append((g['TRNAME'][k],k,SC[k]['t0']+0.3))
ims=[]
for n,k,t in pick:
    fr=g['frame'](int(t*30)); im=cv2.cvtColor(fr,cv2.COLOR_RGB2BGR); cv2.putText(im,f'{n} {k}',(10,520),0,0.8,(0,255,255),2); ims.append(cv2.resize(im,(480,270)))
while len(ims)%4: ims.append(np.zeros((270,480,3),np.uint8))
cv2.imwrite(out,np.vstack([np.hstack(ims[i:i+4]) for i in range(0,len(ims),4)])); print(len(pick))
