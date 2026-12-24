import sys,os,cv2,numpy as np
sys.argv=[sys.argv[0],'x']+sys.argv[1:]
HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(HERE,'final_movie.py'),encoding='utf-8').read().split("\nif __name__ ==")[0])
ts=[TAIL_T0-0.3, TAIL_T0+0.6, TAIL_T0+1.4, TAIL_T0+2.2, TX0-0.3, TX0+1.5, TX0+4, TX0+8, TX0+14, TX0+21, TX0+27, TX0+36.5]
ims=[cv2.resize(cv2.cvtColor(fr_at(int(t*30)),cv2.COLOR_RGB2BGR),(480,270)) for t in ts]
cv2.imwrite(sys.argv[2] if False else os.environ['OUTPNG'],np.vstack([np.hstack(ims[i:i+4]) for i in range(0,12,4)]))
