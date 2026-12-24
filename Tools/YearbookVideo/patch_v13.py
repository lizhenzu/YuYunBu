# v13 수정 (한 번만 실행, data 폴더에서): 사진 목록 교체 + 3·5월 대표 얼굴 중심
import os, json
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data'); ROOT = os.path.join(HERE, '..', '..')

def patch(fn, pairs, src=None):
    p = os.path.join(HERE, fn); raw = open(p, encoding='utf-8', newline='').read(); bom = raw.startswith('\ufeff'); nl = '\r\n' if '\r\n' in raw else '\n'
    s = raw.lstrip('\ufeff').replace('\r\n', '\n')
    for old, new in pairs:
        assert s.count(old) == 1, (fn, old, s.count(old)); s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(('\ufeff' if bom else '') + s.replace('\n', nl)); print('ok', fn)

# 1) photos.json 에서 파일이 없어진 항목 제거
pj = os.path.join(DATA, 'photos.json'); P = json.load(open(pj, encoding='cp949')); Q = [p for p in P if os.path.exists(p['full'])]
json.dump(Q, open(pj, 'w', encoding='cp949'), ensure_ascii=False); print('photos.json', len(P), '->', len(Q))

# 2) pick_v13
pick = json.load(open(os.path.join(DATA, 'pick_v12.json'), encoding='utf-8'))
full = {p['name']: p['full'] for p in Q}
C = json.load(open(os.environ['CANDS'], encoding='utf-8'))
def cand(day, i): return C[day]['cand'][i]
REPL = [('202f9b346f47444aab207c1b90f69fe5.jpeg', cand('2026-03-22', 9)),
        ('a5dac48448e94819bd64cff98b1ec54a.jpg', cand('2026-04-12', 3)),
        ('BandPhoto_80453760031.jpg', cand('2026-07-31', 1)),
        ('BandPhoto_78722624807.jpg', full['31bceb4ec95a419485822f5d281c4fc8.jpg']),     # 6/07 남은 사진 없음 → 5/24 필수
        ('07e82b27c3bb4ca7a6b2b0cd4333d575.jpg', full['723d79e9c102494985fcc17c72a3d8b3.jpg'])]
for old, new in REPL:
    i = [os.path.basename(x) for x in pick].index(old); pick[i] = new; print(old, '->', os.path.basename(new))
assert len(pick) == 210 and len(set(pick)) == 210 and all(os.path.exists(x) for x in pick)
json.dump(pick, open(os.path.join(DATA, 'pick_v13.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# 3) 코드
patch('render4.py', [("'pick_v12.json'", "'pick_v13.json'")])
patch('intro_options.py', [
 ("5: 'c7c49596dd2e4af984a821ca7d2db0f8.jpg'", "5: '39850961e6464b6d810ab4567718db6f.jpeg'"),
 ("3: '000e4704aed0479aa01e5988865f3d48.jpeg'", "3: '9ccdef9f156a42bcae70c6a6679dc400.jpeg'"),
 ("def cover(pid, w, h):\n    im = photo_img(pid); ar = im.width / im.height; tar = w / h\n",
  "# v13: 얼굴 중심 지정 (원본 비율: 가로 중심, 세로 중심, 잘라낼 높이)\nFOCUS = {'9ccdef9f156a42bcae70c6a6679dc400.jpeg': (1560 / 4284, 1700 / 5712, 2300 / 5712),\n         '39850961e6464b6d810ab4567718db6f.jpeg': (1170 / 2386, 800 / 3294, 1500 / 3294)}\ndef cover(pid, w, h):\n    p_ = next(q for q in P if q['pid'] == pid)\n    if p_['name'] in FOCUS:\n        fx, fy, fh = FOCUS[p_['name']]; im = ImageOps.exif_transpose(Image.open(p_['full'])).convert('RGB'); tar = w / h\n        ch = fh * im.height; cw = ch * tar\n        if cw > im.width: cw = im.width; ch = cw / tar\n        l = min(max(0, fx * im.width - cw / 2), im.width - cw); t0 = min(max(0, fy * im.height - ch / 2), im.height - ch)\n        return np.array(im.resize((w, h), Image.LANCZOS, box=(l, t0, l + cw, t0 + ch)))\n    im = photo_img(pid); ar = im.width / im.height; tar = w / h\n"),
])
