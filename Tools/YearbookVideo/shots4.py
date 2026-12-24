import os,cv2,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(HERE,'final_movie.py'),encoding='utf-8').read().split("\nif __name__ ==")[0])
SC=g['SC']; k=[i for i,s in enumerate(SC) if s['layout']=='clip'][0]; t0=SC[k]['t0']; d=SC[k]['dur']; print('clip t0',t0,'dur',d,'mosaic t0',SC[k+1]['t0'],'TX0',TX0, 'prev',SC[k-1]['layout'])
ts=[t0-1.0,t0+0.3,t0+0.9,t0+3,t0+5.3,t0+7.5,t0+d-0.3,t0+d+0.8]
ims=[cv2.resize(cv2.cvtColor(fr_at(int(t*30)),cv2.COLOR_RGB2BGR),(640,360)) for t in ts]
cv2.imwrite(os.environ['OUTPNG'],np.vstack([np.hstack(ims[i:i+4]) for i in range(0,8,4)]))
