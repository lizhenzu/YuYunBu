import sys,os,cv2,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); AR=sys.argv[:]; exec(open(os.path.join(HERE,'intro5.py'),encoding='utf-8').read().split("\nif __name__ ==")[0])
ts=[float(x) for x in os.environ['TS'].split(',')]
ims=[cv2.resize(cv2.cvtColor(fr_at(int(t*30)),cv2.COLOR_RGB2BGR),(640,360)) for t in ts]
while len(ims)%3: ims.append(np.zeros((360,640,3),np.uint8))
cv2.imwrite(os.environ['OUTPNG'],np.vstack([np.hstack(ims[i:i+3]) for i in range(0,len(ims),3)]))
