import os,cv2,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(HERE,'final_movie.py'),encoding='utf-8').read().split("\nif __name__ ==")[0])
ts=[TX0+TE_CUT+x for x in (-1.0,0.25,2.5,5.0,8.0,13.0,16.5,22.0)]
ims=[cv2.resize(cv2.cvtColor(fr_at(min(TOTAL-1,int(t*30))),cv2.COLOR_RGB2BGR),(640,360)) for t in ts]
cv2.imwrite(os.environ['OUTPNG'],np.vstack([np.hstack(ims[i:i+4]) for i in range(0,8,4)]))
