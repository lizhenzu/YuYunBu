import cv2, numpy as np, json
from insightface.app import FaceAnalysis
app=FaceAnalysis(name='buffalo_l',providers=['CPUExecutionProvider']); app.prepare(ctx_id=-1,det_size=(1024,1024))
ref=np.load('ref.npy'); out={}
import os
for i in [i for i in (1,2,3) if os.path.exists(f'orig/g{i}.jpg')]:
    im=cv2.imread(f'orig/g{i}.jpg'); fs=app.get(im)
    sims=sorted([(float(f.normed_embedding@ref),[float(v) for v in f.bbox]) for f in fs],reverse=True)
    print(i,im.shape[:2],len(fs),[round(s,2) for s,_ in sims[:3]],[int(v) for v in sims[0][1]])
    out[i]=dict(sim=sims[0][0],box=sims[0][1],W=im.shape[1],H=im.shape[0])
json.dump(out,open('group.json','w'))
