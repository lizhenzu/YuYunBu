import sys,os,cv2,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(HERE,'final_movie.py'),encoding='utf-8').read().split("\nif __name__ ==")[0])
SC=g['SC']; ts=[float(x) for x in os.environ['TS'].split(',')]
ims=[cv2.cvtColor(fr_at(int(t*30)),cv2.COLOR_RGB2BGR) for t in ts]
cv2.imwrite(os.environ['OUTPNG'],np.vstack([np.hstack([cv2.resize(i,(960,540)) for i in ims[j:j+2]]) for j in range(0,len(ims),2)]))
# 장면 정보
for k,s in enumerate(SC):
    if s['t0']<=ts[0]<s['t0']+s['dur']: print(k,s['layout'],s.get('title'),round(s['t0'],1))
