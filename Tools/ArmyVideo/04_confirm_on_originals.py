# 2차 확정: 후보 원본 받아 얼굴 재계산 + 번호 붙은 확인용 콘택트 시트
import cv2, numpy as np, json, os, subprocess, concurrent.futures as cf
from PIL import Image, ImageDraw, ImageFont
from insightface.app import FaceAnalysis
SITE = 'https://bit2001-001-site4.dtempurl.com'
albums = json.load(open('albums.json'))
meta = {f"{a['id']}_{p['id']}.jpg": (a, p) for a in albums for p in a['photos']}
cand = json.load(open('cand_thumb.json'))
os.makedirs('orig', exist_ok=True)

def dl(c):
    a, p = meta[c['f']]; out = 'orig/' + c['f']
    if not os.path.exists(out) or os.path.getsize(out) < 1000:
        subprocess.run(['curl', '-sS', '-m', '120', '-o', out, SITE + p['full']])
with cf.ThreadPoolExecutor(6) as ex: list(ex.map(dl, cand))

app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider']); app.prepare(ctx_id=-1, det_size=(640, 640))
ref = np.load('ref.npy'); res = []
for c in cand:
    im = cv2.imread('orig/' + c['f']); th = cv2.imread('thumbs/' + c['f'])
    if im is None or th is None: continue
    s = im.shape[1] / th.shape[1]
    x0, y0, x1, y1 = [v * s for v in c['box']]; bw = max(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; m = bw * 2.5
    X0, Y0 = int(max(0, cx - m)), int(max(0, cy - m)); X1, Y1 = int(min(im.shape[1], cx + m)), int(min(im.shape[0], cy + m))
    crop = im[Y0:Y1, X0:X1]; k = 640 / max(crop.shape[:2])
    crop = cv2.resize(crop, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    best, box = 0, None
    for f in app.get(crop):
        sim = float(f.normed_embedding @ ref)
        if sim > best: best, box = sim, [X0 + f.bbox[0] / k, Y0 + f.bbox[1] / k, X0 + f.bbox[2] / k, Y0 + f.bbox[3] / k]
    a, p = meta[c['f']]
    if best >= 0.30:
        res.append(dict(f=c['f'], album=a['name'], at=a['at'], name=p['name'], sim=best, tsim=c['sim'],
                        box=[float(v) for v in box], W=im.shape[1], H=im.shape[0], cls='ok' if best >= 0.40 else 'maybe'))
res.sort(key=lambda r: (r['at'], r['name']))
for i, r in enumerate(res): r['no'] = i + 1
json.dump(res, open('found.json', 'w'), ensure_ascii=False, indent=1)

# 콘택트 시트
F = ImageFont.truetype('fonts/Jua-Regular.ttf', 22); Fs = ImageFont.truetype('fonts/Jua-Regular.ttf', 15)
TW, TH, PER, COLS = 320, 240, 30, 5
for sh in range(0, len(res), PER):
    part = res[sh:sh + PER]; rows = (len(part) + COLS - 1) // COLS
    sheet = Image.new('RGB', (COLS * (TW + 12) + 12, rows * (TH + 40) + 12), (250, 244, 230)); d = ImageDraw.Draw(sheet)
    for j, r in enumerate(part):
        im = cv2.cvtColor(cv2.imread('orig/' + r['f']), cv2.COLOR_BGR2RGB); pil = Image.fromarray(im)
        k = min(TW / r['W'], TH / r['H']); t = pil.resize((int(r['W'] * k), int(r['H'] * k)), Image.LANCZOS)
        tile = Image.new('RGB', (TW, TH), (40, 40, 40)); ox, oy = (TW - t.width) // 2, (TH - t.height) // 2; tile.paste(t, (ox, oy))
        col = (40, 200, 90) if r['cls'] == 'ok' else (255, 150, 30)
        b = r['box']; dt = ImageDraw.Draw(tile)
        dt.rectangle((ox + b[0] * k - 3, oy + b[1] * k - 3, ox + b[2] * k + 3, oy + b[3] * k + 3), outline=col, width=3)
        fw = b[2] - b[0]; fc = pil.crop((int(b[0] - fw * .3), int(b[1] - fw * .3), int(b[2] + fw * .3), int(b[3] + fw * .3))).resize((96, 96))
        fx = TW - 100 if (ox + b[0] * k) < TW / 2 else 4
        tile.paste(fc, (fx, TH - 100)); dt.rectangle((fx, TH - 100, fx + 95, TH - 5), outline=col, width=3)
        x = 12 + (j % COLS) * (TW + 12); y = 12 + (j // COLS) * (TH + 40); sheet.paste(tile, (x, y))
        d.rounded_rectangle((x + 4, y + 4, x + 56, y + 34), 8, fill=col); d.text((x + 30, y + 19), str(r['no']), font=F, fill='white', anchor='mm')
        d.text((x, y + TH + 8), f"{r['at'][2:10]} {r['album'][:14]}  {r['sim']:.2f}", font=Fs, fill=(34, 50, 90))
    sheet.save(f'sheet_{sh // PER + 1}.jpg', quality=85)
print('found', len(res), 'ok', sum(r['cls'] == 'ok' for r in res), 'maybe', sum(r['cls'] == 'maybe' for r in res))
