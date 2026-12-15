import sys, onnxruntime as ort
_IS=ort.InferenceSession
class IS(_IS):
    def __init__(self,path,sess_options=None,providers=None,**kw):
        o=ort.SessionOptions(); o.intra_op_num_threads=1; o.inter_op_num_threads=1
        super().__init__(path,sess_options=o,providers=providers,**kw)
ort.InferenceSession=IS
import cv2, numpy as np, json, glob, os
cv2.setNumThreads(1)
from insightface.app import FaceAnalysis
K,N=int(sys.argv[1]),int(sys.argv[2])
app=FaceAnalysis(name='buffalo_l',providers=['CPUExecutionProvider']); app.prepare(ctx_id=-1,det_size=(640,640))
ref=np.load('ref.npy')
done=set()
for fn in glob.glob('scan*.jsonl'):
    done|={json.loads(l)['f'] for l in open(fn)}
out=open(f'scan_{K}.jsonl','a')
files=[f for i,f in enumerate(sorted(glob.glob('thumbs/*.jpg'))) if i%N==K and os.path.basename(f) not in done]
for f in files:
    im=cv2.imread(f); best=0; box=None
    if im is not None:
        im=cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
        for x in app.get(im):
            s=float(x.normed_embedding@ref)
            if s>best: best,box=s,[float(v)/2 for v in x.bbox]
    out.write(json.dumps({'f':os.path.basename(f),'sim':best,'box':box})+'\n'); out.flush()
