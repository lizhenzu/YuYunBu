import sys, os, cv2, numpy as np, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault('YB_V5', '1'); os.environ.setdefault('YB_V4', '1')
sys.argv = ['x', 'G', 'x']; __file__ = os.path.join(HERE, 'intro_options.py'); ns = {'__file__': __file__, '__name__': 'intro_mod'}
src = open(__file__, encoding='utf-8-sig').read().split("\nif __name__ ==")[0]; exec(compile(src, 'io', 'exec'), ns)
TG = ns['TG']; frameG = ns['frameG']; print({k: round(v, 1) for k, v in TG.items()}, 'W', ns['W'], file=sys.stderr)
ts = [float(x) for x in os.environ['TS'].split(',')]
ims = []
for t in ts:
    t0 = time.time(); fr = frameG(int(t * 30), TG['poof'] + 1.1); ims.append(cv2.resize(cv2.cvtColor(fr, cv2.COLOR_RGB2BGR), (640, 360))); print(t, round(time.time() - t0, 1), file=sys.stderr)
while len(ims) % 3: ims.append(np.zeros((360, 640, 3), np.uint8))
cv2.imwrite(os.environ['OUTPNG'], np.vstack([np.hstack(ims[i:i + 3]) for i in range(0, len(ims), 3)]))
