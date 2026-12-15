# 유년부 2026 회고 영상 — 준비 단계
# 1) 폰트 받기  2) 2026년 앨범/사진 목록  3) 썸네일 받기  4) 얼굴 검출  5) 얼굴 임베딩
# 사용법: 작업 폴더(깃 밖, 예: scratchpad)에서  python3 <이 폴더>/prepare.py
# 필요: pip install insightface onnxruntime opencv-python-headless   (ffmpeg 는 설치돼 있어야 함)
import os, re, json, glob, subprocess, zipfile, io
from concurrent.futures import ThreadPoolExecutor

SITE = 'https://bit2001-001-site4.dtempurl.com'
YEAR = '2026'
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')

def get(u): return subprocess.run(['curl', '-sS', '-m', '60', SITE + u], capture_output=True, text=True).stdout
def dl(url, out):
    if not os.path.exists(out): subprocess.run(['curl', '-sS', '-m', '120', '--retry', '3', '-o', out, url])

# 1) 폰트 (무료, OFL)
os.makedirs(FONTS, exist_ok=True)
for f in ['jua/Jua-Regular.ttf', 'gaegu/Gaegu-Bold.ttf', 'nanumpenscript/NanumPenScript-Regular.ttf']:
    dl('https://raw.githubusercontent.com/google/fonts/main/ofl/' + f, os.path.join(FONTS, os.path.basename(f)))
if not os.path.exists(os.path.join(FONTS, 'Pretendard-Bold.otf')):
    z = subprocess.run(['curl', '-sSL', 'https://github.com/orioncactus/pretendard/releases/download/v1.3.9/Pretendard-1.3.9.zip'], capture_output=True).stdout
    with zipfile.ZipFile(io.BytesIO(z)) as zf:
        for n in ('Bold', 'Medium', 'ExtraBold'):
            open(os.path.join(FONTS, f'Pretendard-{n}.otf'), 'wb').write(zf.read(f'public/static/Pretendard-{n}.otf'))

# 2) 앨범과 사진 목록
albums = json.loads(re.search(r'const DATA = (\[.*?\]);', get('/Albums'), re.S).group(1))
albums = [a for a in albums if a['at'].startswith(YEAR) and a['n'] > 0]
for a in albums:
    a['P'] = json.loads(re.search(r'let P = (\[.*?\]);', get(f"/Albums/Details/{a['id']}"), re.S).group(1))
json.dump(albums, open('albums.json', 'w'), ensure_ascii=False)
print('albums', len(albums), 'photos', sum(len(a['P']) for a in albums))

# 3) 썸네일 (400x300, 전체 약 70MB)
jobs = []
for a in albums:
    os.makedirs(f"th/{a['id']}", exist_ok=True)
    for p in a['P']: jobs.append((SITE + p['th'], f"th/{a['id']}/{os.path.basename(p['th'])}"))
with ThreadPoolExecutor(6) as ex: list(ex.map(lambda j: dl(*j), jobs))

# 4) 얼굴 검출 + 5) 임베딩 (cv2.imread 는 EXIF 회전을 자동 적용함)
import cv2
from insightface.app import FaceAnalysis
app = FaceAnalysis(name='buffalo_l', allowed_modules=['detection', 'recognition'], providers=['CPUExecutionProvider'])
app.prepare(ctx_id=-1, det_size=(640, 640))
photos, emb = [], {}
for a in albums:
    for p in a['P']:
        f = f"th/{a['id']}/{os.path.basename(p['th'])}"
        im = cv2.imread(f)
        if im is None: continue
        h, w = im.shape[:2]
        big = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        fs = [x for x in app.get(big) if x.det_score > 0.6]
        hmax = max([(x.bbox[3] - x.bbox[1]) / 2 / h for x in fs], default=0)
        sharp = float(cv2.Laplacian(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
        photos.append(dict(album=a['id'], aname=a['name'], adate=a['at'], pid=p['id'], th=f, full=p['full'],
                           name=p['name'], kb=p['kb'], nf=len(fs), hmax=float(hmax), sharp=sharp))
        if hmax >= 0.08:
            emb[f] = [dict(b=[float(v) / 2 for v in x.bbox], e=x.normed_embedding.tolist()) for x in fs]
json.dump(photos, open('photos.json', 'w'), ensure_ascii=False)
json.dump(emb, open('emb_thumbs.json', 'w'))
print('done: photos', len(photos), 'face candidates', len(emb))
