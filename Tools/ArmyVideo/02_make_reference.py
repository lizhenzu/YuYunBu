import cv2, numpy as np
from insightface.app import FaceAnalysis
app=FaceAnalysis(name='buffalo_l',providers=['CPUExecutionProvider']); app.prepare(ctx_id=-1,det_size=(640,640))
embs=[]
for f in ['ref1.jpg','ref2.jpg']:
    im=cv2.imread(f)
    if im.shape[0]<600: im=cv2.resize(im,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC)
    fs=app.get(im)
    print(f,[(round(float(x.det_score),2),[int(v) for v in x.bbox]) for x in fs])
    big=max(fs,key=lambda x:(x.bbox[2]-x.bbox[0])*(x.bbox[3]-x.bbox[1]))
    embs.append(big.normed_embedding)
print('ref1·ref2 sim',float(embs[0]@embs[1]))
m=np.mean(embs,0); np.save('ref.npy',m/np.linalg.norm(m))
