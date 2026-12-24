import os, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
S_ = os.environ['PV']
exec(open(os.path.join(HERE, 'final_movie.py'), encoding='utf-8').read().split("\nif __name__ ==")[0])
SC = g['SC']
def grid(frames, name, cols=3):
    ims = [cv2.cvtColor(cv2.resize(fr_at(f), (640, 360)), cv2.COLOR_RGB2BGR) for f in frames]
    while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(f'{S_}/{name}.png', np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]))
c = next(s for s in SC if s['layout'] == 'card' and s['month'] == 6)
j = [s for s in SC if s['date'] == '2026-06-07']
d = next(s for s in SC if s['title'] == '드림스쿨')
grid([int((c['t0'] + x) * 30) for x in (2.6, 3.3, 4.0)] + [int((s['t0'] + 1.0) * 30) for s in j][:3] + [int((d['t0'] + 1.2) * 30)], 'v7a')
for s in SC:
    if s['date'][5:7] in ('03', '08') and s['date'] < '2026-08-10': print(s['date'], s['layout'], s.get('title'), round(s['t0'] + 43.333, 1))
    if s['layout'] == 'card' and s['month'] in (3, 8): print('CARD', s['month'], round(s['t0'] + 43.333, 1))
print('june', sum(len(s['photos']) for s in j))
# 본문 사진 전체 모음(얼굴 확인용)
from PIL import Image, ImageOps, ImageDraw
P = [(q['full'], s['date']) for s in SC if s['layout'] != 'mosaic' for q, _ in s['photos']]
for n in range(0, len(P), 40):
    S = Image.new('RGB', (8 * 300, 5 * 250), 'white'); dr = ImageDraw.Draw(S)
    for i, (f, dt) in enumerate(P[n:n + 40]):
        im = ImageOps.exif_transpose(Image.open(f)).convert('RGB'); im.thumbnail((296, 226)); x, y = (i % 8) * 300, (i // 8) * 250; S.paste(im, (x, y + 20)); dr.text((x + 4, y + 5), f'{n + i} {dt[5:]}', fill='black')
    S.save(f'{S_}/all{n // 40}.jpg', quality=88)
import json; json.dump([f for f, _ in P], open(f'{S_}/body_files.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('body photos', len(P), 'unique', len(set(f for f, _ in P)))
