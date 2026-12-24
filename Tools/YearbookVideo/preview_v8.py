import os, sys, json, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); S_ = os.environ['PV']
exec(open(os.path.join(HERE, 'final_movie.py'), encoding='utf-8').read().split("\nif __name__ ==")[0])
SC = g['SC']; O = 43.3333
new = [(os.path.basename(q['full']), s['date'], s['layout'], round(s['t0'] + O, 1)) for s in SC for q, _ in s['photos']]
old = {os.path.basename(f) for f in json.load(open(S_ + '/body_files.json', encoding='utf-8'))}
print('추가', [n for n in new if n[0] not in old]); print('빠짐', old - {n[0] for n in new})
for n in new:
    if n[0].startswith(('1797304', '20261220_1009', '202f9b', '39f32f', '93fc58', '66e4bb')): print(n)
def shot(f, name): cv2.imwrite(f'{S_}/{name}.png', cv2.cvtColor(cv2.resize(fr_at(f), (640, 360)), cv2.COLOR_RGB2BGR))
def at(s, x): return int((s['t0'] + x) * 30)
T = [s for s in SC if s['layout'] == 'title']; fs = []
for s in T: fs += [at(s, 0.1), at(s, 0.6), at(s, 0.9), at(s, 2.5), at(s, s['dur'] + 0.6)]
for key in ('1797304', '20261220_1009', '202f9b', '39f32f', '93fc58'):
    fs.append(at(next(s for s in SC if any(os.path.basename(q['full']).startswith(key) for q, _ in s['photos'])), 1.0))
c = next(s for s in SC if s['layout'] == 'card' and s['month'] == 6); fs += [at(c, 1.7), at(c, 2.8)]
for t in ('어린이주일', '드림스쿨'):
    s = next(s for s in SC if s['title'] == t and s['layout'] in ('one', 'pair', 'full')); fs.append(at(s, 1.0))
for i, f in enumerate(fs): shot(f, f'v8_{i:02d}')
ims = [cv2.imread(f'{S_}/v8_{i:02d}.png') for i in range(len(fs))]
while len(ims) % 4: ims.append(np.zeros_like(ims[0]))
cv2.imwrite(f'{S_}/v8grid.png', np.vstack([np.hstack(ims[i:i + 4]) for i in range(0, len(ims), 4)]))
