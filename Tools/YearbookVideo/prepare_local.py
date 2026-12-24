# 유년부 2026 회고 영상 — 로컬 사진 폴더용 준비 단계 (웹 앨범 대신 PC에 일자별로 정리한 사진 사용)
# 사용법: 작업 폴더에서  python3 <이 폴더>/prepare_local.py "<사진 최상위 폴더>"
#   사진 폴더 구조 예) <최상위>/2026-02-27_겨울성경학교_1일차/*.jpg
#   - 하위 폴더 1개 = 앨범 1개. 폴더 이름의 날짜(YYYY-MM-DD, YYYYMMDD, YYYY.MM.DD)와 나머지를 행사명으로 사용
#   - 날짜가 없으면 사진 EXIF 촬영일 중 가장 이른 날짜 사용
# 결과: fonts/(이 폴더), albums.json, photos.json, emb_thumbs.json, th/<앨범번호>/*.jpg  → render.py 가 그대로 읽음
# 필요: pip install insightface onnxruntime opencv-python-headless pillow (HEIC 사진이면 pillow-heif 추가)
import os, re, sys, json, subprocess, zipfile, io
from datetime import datetime
from PIL import Image, ImageOps

ROOT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')
EXT = ('.jpg', '.jpeg', '.png', '.heic', '.webp')
try:
    import pillow_heif; pillow_heif.register_heif_opener()
except ImportError:
    pass

# 1) 폰트
def dl(url, out):
    if not os.path.exists(out): subprocess.run(['curl', '-sSL', '-m', '120', '--retry', '3', '-o', out, url])
os.makedirs(FONTS, exist_ok=True)
for f in ['jua/Jua-Regular.ttf', 'gaegu/Gaegu-Bold.ttf', 'nanumpenscript/NanumPenScript-Regular.ttf']:
    dl('https://raw.githubusercontent.com/google/fonts/main/ofl/' + f, os.path.join(FONTS, os.path.basename(f)))
if not os.path.exists(os.path.join(FONTS, 'Pretendard-Bold.otf')):
    z = subprocess.run(['curl', '-sSL', 'https://github.com/orioncactus/pretendard/releases/download/v1.3.9/Pretendard-1.3.9.zip'], capture_output=True).stdout
    with zipfile.ZipFile(io.BytesIO(z)) as zf:
        for n in ('Bold', 'Medium', 'ExtraBold'):
            open(os.path.join(FONTS, f'Pretendard-{n}.otf'), 'wb').write(zf.read(f'public/static/Pretendard-{n}.otf'))

# 2) 폴더 → 앨범, 사진 → 썸네일(긴 변 400px, 회전 보정)
DRE = re.compile(r'(20\d\d)[-._ ]?(\d{1,2})[-._ ]?(\d{1,2})')
def exif_time(im):
    try:
        ex = im.getexif(); v = ex.get_ifd(0x8769).get(36867) or ex.get(306)
        return datetime.strptime(v, '%Y:%m:%d %H:%M:%S') if v else None
    except Exception:
        return None

albums, photos = [], []
folders = sorted(d for d in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, d)))
for ai, fd in enumerate(folders, start=1):
    files = []
    for dp, _, fs in os.walk(os.path.join(ROOT, fd)):
        files += [os.path.join(dp, f) for f in fs if f.lower().endswith(EXT)]
    if not files: continue
    os.makedirs(f'th/{ai}', exist_ok=True)
    items = []
    for f in files:
        try:
            im = Image.open(f); t = exif_time(im); im = ImageOps.exif_transpose(im).convert('RGB')
        except Exception as e:
            print('skip', f, e); continue
        items.append((t or datetime.fromtimestamp(os.path.getmtime(f)), f, im))
    items.sort(key=lambda x: (x[0], x[1]))
    m = DRE.search(fd)
    date = f'{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}' if m else items[0][0].strftime('%Y-%m-%d')
    name = DRE.sub('', fd).strip(' _-.') or fd
    albums.append(dict(id=ai, name=name, at=date, n=len(items), folder=fd))
    for k, (t, f, im) in enumerate(items):
        th = f'th/{ai}/{k:04d}.jpg'
        if not os.path.exists(th):
            tim = im.copy(); tim.thumbnail((400, 400)); tim.save(th, quality=88)
        photos.append(dict(album=ai, aname=name, adate=date, pid=ai * 10000 + k, th=th, full=os.path.abspath(f),
                           name=os.path.basename(f), shot=t.strftime('%Y-%m-%d %H:%M:%S'), kb=os.path.getsize(f) // 1024))
    print(ai, date, name, len(items))
json.dump(albums, open('albums.json', 'w'), ensure_ascii=False, indent=1)

# 3) 얼굴 검출 + 임베딩 (썸네일을 2배로 키워 분석)
import cv2
from insightface.app import FaceAnalysis
app = FaceAnalysis(name='buffalo_l', allowed_modules=['detection', 'recognition'], providers=['CPUExecutionProvider'])
app.prepare(ctx_id=-1, det_size=(640, 640))
emb = {}
for p in photos:
    im = cv2.imread(p['th']); h = im.shape[0]
    fs = [x for x in app.get(cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)) if x.det_score > 0.6]
    p['nf'] = len(fs); p['hmax'] = float(max([(x.bbox[3] - x.bbox[1]) / 2 / h for x in fs], default=0))
    p['sharp'] = float(cv2.Laplacian(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
    if p['hmax'] >= 0.08:
        emb[p['th']] = [dict(b=[float(v) / 2 for v in x.bbox], e=x.normed_embedding.tolist()) for x in fs]
json.dump(photos, open('photos.json', 'w'), ensure_ascii=False)
json.dump(emb, open('emb_thumbs.json', 'w'))
print('done: albums', len(albums), 'photos', len(photos), 'face candidates', len(emb))
print('다음: albums.json 의 id 를 보고 render.py 의 CH(행사)·WORSHIP(주일예배) 앨범 번호를 맞춘 뒤 render.py 실행')
