# 유년부 2026 회고 영상 — 저해상도 시안 렌더러 (960x540, 썸네일 사용)
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

random.seed(7)
W, H, FPS = 960, 540, 24
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts') + '/'
# 실행 위치: prepare.py 를 돌린 작업 폴더 (photos.json, emb_thumbs.json, th/ 가 있는 곳)
def F(name, size): return ImageFont.truetype(FONT + name, size)
JUA = lambda s: F('Jua-Regular.ttf', s)
PEN = lambda s: F('NanumPenScript-Regular.ttf', s)
PRE = lambda s: F('Pretendard-Bold.otf', s)

YEL, CORAL, MINT, NAVY, CREAM, TXT = '#F2B33D', '#F27C66', '#6CC5B0', '#2E4A7D', '#FFF8EC', '#3A3A3A'
def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

# ---------------- 데이터 ----------------
P = json.load(open('photos.json'))
EMB = json.load(open('emb_thumbs.json'))
DATE_FIX = {153: '2026-09-04', 109: '2026-02-15', 123: '2026-05-10', 144: '2026-08-30'}
for p in P:
    p['date'] = DATE_FIX.get(p['album'], p['adate'])
    p['month'] = int(p['date'][5:7]); p['day'] = int(p['date'][8:10])

# 얼굴 동일인 묶기 (탐욕적 클러스터링)
cents, cnt = [], []
for p in P:
    ids = []
    for f in EMB.get(p['th'], []):
        b = f['b']
        if (b[3] - b[1]) / 300 < 0.08: continue
        e = np.array(f['e'])
        if cents:
            sims = np.array(cents) @ e
            k = int(sims.argmax())
            if sims[k] > 0.42:
                cents[k] = (cents[k] * cnt[k] + e); cents[k] /= np.linalg.norm(cents[k]); cnt[k] += 1
                ids.append(k); continue
        cents.append(e); cnt.append(1); ids.append(len(cents) - 1)
    p['ids'] = ids
    p['faces'] = [f['b'] for f in EMB.get(p['th'], [])]

def score(p):
    h = min(p['hmax'], 0.35)
    return h * 3 + min(len(p['ids']), 4) * 0.12 + math.log1p(p['sharp']) * 0.08 - (0.3 if p['hmax'] > 0.55 else 0)

usage, used = {}, set()
def pick(albums, n, minh=0.10):
    pool = [p for p in P if p['album'] in albums and p['th'] in EMB and p['ids'] and p['pid'] not in used]
    pool.sort(key=score, reverse=True)
    out = []
    for thr in (minh, 0.07):
        for p in pool:
            if len(out) >= n: break
            if p in out or p['hmax'] < thr: continue
            if any(usage.get(i, 0) >= 3 for i in p['ids']): continue
            # 비슷한 연속 사진(같은 앨범, 가까운 번호, 같은 인물) 제외
            if any(q['album'] == p['album'] and abs(q['pid'] - p['pid']) <= 4 and set(q['ids']) & set(p['ids']) for q in out): continue
            out.append(p)
        if len(out) >= n: break
    for p in out:
        used.add(p['pid'])
        for i in p['ids']: usage[i] = usage.get(i, 0) + 1
    return out

def chrono(ps): return sorted(ps, key=lambda p: (p['date'], p['pid']))

# 타임라인 항목: event(오버레이 강조) / mini(작은 행사, 파노라마만)
CH = [
    ('event', '겨울성경학교', '추운 겨울, 마음은 제일 뜨거웠어요!', [111, 112, 113], 24, 6, 4, '#DCEBFA', '2.27 - 3.1'),
    ('mini', '새물결 기도회', None, [114], 3, None, None, None, '3.6'),
    ('event', '어린이주일', '너희는 하나님의 보물이야', [122], 8, 6, 2, '#FFE3DC', '5.3'),
    ('event', '여름수련회', '더워도 함께라서 좋았어', [139], 0, 4, 2, '#D8F3EC', '7.31'),
    ('mini', '금요기도회', None, [153], 4, None, None, None, '9.4'),
    ('mini', '감사트리', None, [156], 5, None, None, None, '11.8'),
    ('event', '추수감사주일', '감사가 열매 맺은 가을', [157], 14, 6, 3, '#FCE8C8', '11.15'),
    ('event', '드림스쿨 - 히스토리캠퍼스', '성경 속 이야기를 눈으로 보았어요', [158], 12, 6, 3, '#FFF1C2', '11.21'),
]
WORSHIP = [102, 103, 104, 105, 106, 107, 109, 110, 115, 116, 117, 118, 119, 120, 121, 123, 124, 125,
           141, 142, 143, 144, 145, 149, 150, 151, 152, 154, 155, 160, 161, 162]
MONTH_TXT = {1: '새해, 반가운 얼굴들', 2: '새해, 반가운 얼굴들', 3: '봄, 새 학년의 시작', 4: '봄, 새 학년의 시작',
             5: '가정의 달, 감사의 달', 6: '여름을 기다리며', 7: '뜨거운 여름', 8: '더워도 함께라서 좋았어', 9: '가을의 문턱에서',
             10: '감사가 열매 맺은 가을', 11: '감사가 열매 맺은 가을', 12: '다시, 성탄을 기다리며'}

def fill(albums, n, have):
    """얼굴 후보가 모자라면 앨범의 나머지 사진으로 채움 (작은 행사용)"""
    if len(have) >= n: return have
    ids = {p['pid'] for p in have}
    rest = sorted([p for p in P if p['album'] in albums and p['pid'] not in used and p['pid'] not in ids], key=score, reverse=True)
    for p in rest[:n - len(have)]: used.add(p['pid']); have.append(p)
    return have

sel = {}
for k, c in enumerate(CH):
    if c[0] == 'event':
        heroes = fill(c[3], c[6], pick(c[3], c[6], 0.14)); coll = fill(c[3], c[5], pick(c[3], c[5])); pan = pick(c[3], c[4])
        sel[k] = (heroes, coll, chrono(pan))
for k, c in enumerate(CH):
    if c[0] == 'mini': sel[k] = (None, None, chrono(fill(c[3], c[4], pick(c[3], c[4]))))
# 매주 예배: 앨범마다 얼굴 크게 나온 대표 1~2장
wpool = []
for al in WORSHIP:
    got = pick([al], 2 if al in (115, 117, 125, 161, 145) else 1, 0.16)
    wpool += got
wpool = chrono(wpool)
w_heroes = sorted(wpool, key=lambda p: (p['hmax'] * min(len(p['ids']), 3)), reverse=True)[:4]
w_wall = [p for p in wpool if p not in w_heroes]
print('worship', len(wpool), file=sys.stderr)

montage = sorted([p for p in P if p['pid'] in used], key=score, reverse=True)
mont, seen = [], set()
for p in montage:
    if set(p['ids']) & seen: continue
    mont.append(p); seen |= set(p['ids'])
    if len(mont) >= 10: break
random.shuffle(mont)

# ---------------- 그래픽 유틸 ----------------
def load(p): return ImageOps.exif_transpose(Image.open(p['th'])).convert('RGB')

def polaroid(p, ph=180, caption=None, rot=None):
    im = load(p)
    w = int(ph * im.width / im.height); im = im.resize((w, ph), Image.LANCZOS)
    bw, bb = 8, 30
    card = Image.new('RGBA', (w + 2 * bw, ph + bw + bb), (255, 255, 255, 255))
    card.paste(im, (bw, bw))
    if caption:
        d = ImageDraw.Draw(card); f = PEN(24)
        d.text((card.width // 2, ph + bw + bb // 2 + 1), caption, font=f, fill=TXT, anchor='mm')
    rot = random.uniform(-3, 3) if rot is None else rot
    card = card.rotate(rot, resample=Image.BICUBIC, expand=True)
    pad = 16
    sh = Image.new('RGBA', (card.width + 2 * pad, card.height + 2 * pad), (0, 0, 0, 0))
    a = card.split()[3].point(lambda v: int(v * 0.28))
    blk = Image.new('RGBA', card.size, (0, 0, 0, 255)); blk.putalpha(a)
    sh.paste(blk, (pad, pad + 5)); sh = sh.filter(ImageFilter.GaussianBlur(7))
    sh.alpha_composite(card, (pad, pad))
    return sh

def bg_cream(w, h):
    base = np.full((h, w, 3), rgb(CREAM), np.float32)
    base += np.random.normal(0, 3.5, (h, w, 1))
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))

# ---------------- 파노라마 띠 만들기 ----------------
BAR_Y, PITCH, LEAD = 250, 150, W
items = []
evs = []
for k, c in enumerate(CH):
    m = int(c[8].split('.')[0]); evs.append((m, k))
for m in range(1, 13):
    items.append(('month', m))
    for mm, k in evs:
        if mm != m: continue
        items.append(('stop' if CH[k][0] == 'event' else 'mini', k))
        for p in sel[k][2]: items.append(('card', p))
x = LEAD; pos = []
for it in items:
    if it[0] == 'month': x += 60; pos.append(x); x += 150
    elif it[0] in ('stop', 'mini'): pos.append(x); x += 70
    else: pos.append(x); x += PITCH
STRIP_W = x + W
strip = bg_cream(STRIP_W, H - 44).convert('RGBA')
d = ImageDraw.Draw(strip)
d.rectangle([0, BAR_Y - 2, STRIP_W, BAR_Y + 2], fill=YEL)
top = True; month_x = []
for it, px in zip(items, pos):
    if it[0] == 'month':
        d.ellipse([px - 14, BAR_Y - 14, px + 14, BAR_Y + 14], fill=YEL, outline='white', width=3)
        d.text((px, BAR_Y - 34), f'{it[1]}월', font=JUA(34), fill=NAVY, anchor='mb')
        month_x.append((px, it[1]))
    elif it[0] in ('stop', 'mini'):
        c = CH[it[1]]; big = it[0] == 'stop'
        d.regular_polygon((px, BAR_Y, 18 if big else 12), 5, fill=CORAL if big else MINT, outline='white')
        d.text((px, BAR_Y + 26), c[1] + ('' if big else f' {c[8]}'), font=JUA(22 if big else 18), fill=CORAL if big else '#3E9C88', anchor='mt')
    else:
        p = it[1]
        card = polaroid(p, 150, f"{p['month']}.{p['day']}")
        cx = int(px)
        cy = BAR_Y - 22 - card.height // 2 + 14 if top else BAR_Y + 22 + card.height // 2 - 14
        strip.alpha_composite(card, (cx - card.width // 2, max(0, cy - card.height // 2)))
        d = ImageDraw.Draw(strip)
        top = not top
strip_np = np.array(strip.convert('RGB'))

# 하단 시간표 띠 & 상단 월 표시 (월별로 캐시)
def footer(month, frac):
    im = Image.new('RGB', (W, 44), rgb(NAVY)); d = ImageDraw.Draw(im)
    cw = W / 12
    for m in range(1, 13):
        x0 = int((m - 1) * cw)
        if m < month: d.rectangle([x0 + 2, 6, x0 + cw - 2, 38], fill='#4D6AA0')
        if m == month: d.rectangle([x0 + 2, 6, x0 + cw - 2, 38], fill=YEL)
        d.text((x0 + cw / 2, 22), f'{m}월', font=PRE(15), fill=NAVY if m == month else 'white', anchor='mm')
    d.rectangle([0, 0, int(W * frac), 3], fill=CORAL)
    return np.array(im)

HEAD = {}
def header(month):
    if month not in HEAD:
        im = Image.new('RGBA', (W, 100), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([16, 14, 16 + 300, 86], 16, fill=(255, 255, 255, 215))
        d.text((32, 50), f'{month}월', font=JUA(52), fill=NAVY, anchor='lm')
        d.text((32 + 100, 50), MONTH_TXT[month], font=PEN(30), fill=TXT, anchor='lm')
        HEAD[month] = im
    return HEAD[month]

def month_at(xc):
    m = 1
    for px, mm in month_x:
        if px <= xc: m = mm
    return m

# ---------------- 타임라인(세그먼트) ----------------
segs = []   # 각 세그먼트: (종류, 길이초, 인자)
keymom = []  # 스토리보드용 (시각, 라벨)
SPEED = 125.0  # px/s (풀HD 기준 250px/s)

def add(kind, dur, **kw): segs.append((kind, dur, kw))

add('opening', 12.0)
cam = 0.0
stops = [(px, it[1]) for it, px in zip(items, pos) if it[0] == 'stop']
targets = [px - W / 2 for px, _ in stops] + [STRIP_W - W]
for i, tx in enumerate(targets):
    dist = tx - cam
    add('pan', max(dist / SPEED, 1.5) + 1.0, x0=cam, x1=tx)
    cam = tx
    if i < len(stops):
        k = stops[i][1]; c = CH[k]; heroes, coll, _ = sel[k]
        add('event', 2.6 + 6.5 + 3.2 * len(heroes) + 1.0, k=k, x=cam)
add('worship', 0)  # 길이는 아래에서 설정
add('montage', 1.15 * len(mont) + 1.0)
add('ending', 13.0)
TOTAL = sum(s[1] for s in segs)
print('TOTAL seconds', round(TOTAL, 1), 'pan photos', sum(1 for it in items if it[0] == 'card'), file=sys.stderr)

# ---------------- 프레임 렌더 ----------------
def ease(t): return t * t * (3 - 2 * t)

def pan_pos(x0, x1, dur, t):
    # 사다리꼴 속도: 앞뒤 0.8초 가감속
    a = min(0.8, dur / 3); v = (x1 - x0) / (dur - a)
    if t < a: return x0 + v * t * t / (2 * a)
    if t > dur - a:
        r = dur - t; return x1 - v * r * r / (2 * a)
    return x0 + v * a / 2 + v * (t - a)

def pan_frame(xf, frac):
    M = np.float32([[1, 0, -xf], [0, 1, 0]])
    fr = cv2.warpAffine(strip_np, M, (W, H - 44), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    m = month_at(xf + W / 2)
    out = np.empty((H, W, 3), np.uint8); out[:H - 44] = fr; out[H - 44:] = footer(m, frac)
    px = max([q for q, mm in month_x if q <= xf + W / 2] or [-1e9]); dx = xf + W / 2 - px
    ha = 1.0 if dx < 380 else max(0.0, 1 - (dx - 380) / 160)
    if ha > 0:
        hd = np.array(header(m)); a = hd[..., 3:4] / 255.0 * ha
        out[:100] = (out[:100] * (1 - a) + hd[..., :3] * a).astype(np.uint8)
    return out

def fit_blur(im):
    """사진을 화면 높이에 맞추고 양옆은 흐린 배경으로 채움 (float 이미지 반환, 배치 정보)"""
    bgim = im.resize((W, int(W * im.height / im.width)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(18))
    bgn = np.array(bgim, np.float32); y0 = max(0, (bgn.shape[0] - H) // 2)
    bgn = cv2.resize(bgn[y0:y0 + H], (W, H)) * 0.75
    return bgn

def kb_frame(p, t, dur):
    im = load(p); s0 = H / im.height
    fb = fit_blur(im)
    # 얼굴 중심
    if p['faces']:
        bs = np.array(p['faces']); cx = (bs[:, 0].min() + bs[:, 2].max()) / 2; cy = (bs[:, 1].min() + bs[:, 3].max()) / 2
    else: cx, cy = im.width / 2, im.height / 2
    z = 1.0 + 0.14 * ease(min(1, t / dur))
    s = s0 * z
    # 화면 중심이 시작 시 사진 중심 → 끝에 얼굴 중심 쪽으로
    u = ease(min(1, t / dur))
    fx = im.width / 2 + (cx - im.width / 2) * u * 0.8; fy = im.height / 2 + (cy - im.height / 2) * u * 0.8
    M = np.float32([[s, 0, W / 2 - fx * s], [0, s, H / 2 - fy * s]])
    src = np.array(im, np.float32)
    img = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=0)
    mask = cv2.warpAffine(np.ones(src.shape[:2], np.float32), M, (W, H))[..., None]
    return (img * mask + fb * (1 - mask)).astype(np.uint8)

def text_img(lines, bg=None):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0) if bg is None else rgb(bg) + (255,))
    d = ImageDraw.Draw(im)
    for (txt, font, color, y) in lines: d.text((W / 2, y), txt, font=font, fill=color, anchor='mm')
    return im

CARD_CACHE = {}
def event_frames(k, t, x_cam):
    c = CH[k]; heroes, coll, _ = sel[k]; bgc = rgb(c[7])
    base = Image.new('RGB', (W, H), bgc)
    n = np.random.default_rng(k).normal(0, 3, (H, W, 1))
    base = Image.fromarray(np.clip(np.array(base, np.float32) + n, 0, 255).astype(np.uint8)).convert('RGBA')
    T_TITLE, T_COLL = 2.6, 6.5
    if t < T_TITLE:
        u = min(1, t / 0.5); sc = 0.6 + 0.4 * (1 - (1 - u) ** 3) + 0.05 * math.sin(min(1, t / 0.6) * math.pi)
        ti = text_img([('★', JUA(54), CORAL, 170), (c[1], JUA(int(70 * sc)), NAVY, 260), (c[8], PRE(26), TXT, 330), (c[2], PEN(40), TXT, 390)])
        base.alpha_composite(ti)
        fr = np.array(base.convert('RGB'))
        if t < 0.5:  # 파노라마에서 디졸브
            pf = pan_frame(x_cam, 0); a = t / 0.5; fr = (pf * (1 - a) + fr * a).astype(np.uint8)
        return fr
    t -= T_TITLE
    if t < T_COLL:
        if k not in CARD_CACHE:
            CARD_CACHE[k] = [polaroid(p, 150, f"{p['month']}.{p['day']}") for p in coll]
        cards = CARD_CACHE[k]; ncol = 3
        d = ImageDraw.Draw(base); d.text((W / 2, 34), c[1], font=JUA(34), fill=NAVY, anchor='mm')
        for i, cd in enumerate(cards):
            r, q = divmod(i, ncol)
            cx = W / 2 + (q - (ncol - 1) / 2) * 290 + (12 if r else -12); cy = 175 + r * 215
            tt = t - 0.18 * i
            if tt <= 0: continue
            u = min(1, tt / 0.55); yoff = -(1 - u) ** 3 * 500 + math.sin(u * math.pi) * 10 * (1 - u)
            base.alpha_composite(cd, (int(cx - cd.width / 2), int(cy - cd.height / 2 + yoff)))
        return np.array(base.convert('RGB'))
    t -= T_COLL
    HD = 3.2
    i = min(int(t // HD), len(heroes) - 1); tt = t - i * HD
    if i < len(heroes):
        fr = kb_frame(heroes[i], tt, HD + 0.5)
        if tt < 0.45:
            prev = kb_frame(heroes[i - 1], HD + tt, HD + 0.5) if i > 0 else np.array(base.convert('RGB'))
            a = tt / 0.45; fr = (prev * (1 - a) + fr * a).astype(np.uint8)
        if t < len(heroes) * HD: return fr
    # 마지막 1초: 파노라마로 복귀
    tt = t - len(heroes) * HD; a = min(1, tt / 0.8)
    last = kb_frame(heroes[-1], HD + 0.5, HD + 0.5)
    return (last * (1 - a) + pan_frame(x_cam, 0) * a).astype(np.uint8)

def opening(t):
    base = bg_cream(W, H).convert('RGBA')
    d = ImageDraw.Draw(base)
    a1 = min(1, max(0, (t - 0.3) / 0.8)); a2 = min(1, max(0, (t - 1.5) / 0.8))
    ti = text_img([('잠실새내교회 유년부', PRE(26), NAVY, 150), ('2026', JUA(130), CORAL, 250), ('하나님과 함께 자란 우리', PEN(52), TXT, 350)])
    ti.putalpha(ti.split()[3].point(lambda v: int(v * a1)))
    base.alpha_composite(ti)
    # 타임라인 바가 그려짐
    u = ease(min(1, max(0, (t - 3.0) / 4)))
    d.rectangle([0, 450, int(W * u), 454], fill=YEL)
    for m in range(1, 13):
        x = int((m - 0.5) * W / 12)
        if x < W * u:
            d.ellipse([x - 7, 445, x + 7, 459], fill=YEL); d.text((x, 478), f'{m}월', font=PRE(15), fill=NAVY, anchor='mm')
    fr = np.array(base.convert('RGB'))
    if t > 10.8:
        a = (t - 10.8) / 1.2; fr = (fr * (1 - a) + pan_frame(0, 0) * a).astype(np.uint8)
    return fr

def montage_frame(t):
    i = min(int(t // 1.15), len(mont) - 1); tt = t - i * 1.15
    if t >= 1.15 * len(mont):
        a = min(1, (t - 1.15 * len(mont)) / 1.0)
        return (kb_frame(mont[-1], 1.5, 1.5) * (1 - a) + np.full((H, W, 3), rgb(NAVY)) * a).astype(np.uint8)
    fr = kb_frame(mont[i], tt + 0.3, 1.6)
    if tt < 0.12: fr = np.clip(fr.astype(np.int16) + int(90 * (1 - tt / 0.12)), 0, 255).astype(np.uint8)  # 플래시 컷
    return fr

def ending(t):
    lines = [('한 해 동안 사랑으로 함께해 주신', PEN(44), 'white', 190), ('부모님과 선생님, 감사합니다', PEN(44), 'white', 245),
             ('“너희는 하나님의 사랑을 받는 자녀니라”', PRE(22), YEL, 330), ('(말씀 구절 자리)', PRE(16), '#9FB2D6', 362),
             ('잠실새내교회 유년부 2026', JUA(30), 'white', 440)]
    base = Image.new('RGBA', (W, H), rgb(NAVY) + (255,))
    for j, ln in enumerate(lines):
        a = min(1, max(0, (t - 0.4 - j * 0.9) / 0.8))
        ti = text_img([ln]); ti.putalpha(ti.split()[3].point(lambda v: int(v * a))); base.alpha_composite(ti)
    fr = np.array(base.convert('RGB'))
    if t > 11.5: fr = (fr * max(0, 1 - (t - 11.5) / 1.5)).astype(np.uint8)
    return fr

# ---------------- 매주 예배 모습 ----------------
TW, TH, GAP, NCOL, NROW = 176, 140, 12, 5, 3
WALLS = [w_wall[i:i + NCOL * NROW] for i in range(0, len(w_wall), NCOL * NROW)]
WALL_T, W_TITLE, W_HD = 7.5, 2.8, 3.2
W_DUR = W_TITLE + WALL_T * len(WALLS) + W_HD * len(w_heroes) + 0.6
TILES = {}
def face_tile(p):
    if p['pid'] in TILES: return TILES[p['pid']]
    im = load(p); ar = TW / TH
    if p['faces']:
        bs = np.array(p['faces']); x0, y0, x1, y1 = bs[:, 0].min(), bs[:, 1].min(), bs[:, 2].max(), bs[:, 3].max()
    else: x0, y0, x1, y1 = im.width * .3, im.height * .3, im.width * .7, im.height * .7
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - (y1 - y0) * 0.1
    cw = max((x1 - x0) * 1.9, (y1 - y0) * 1.9 * ar, im.width * 0.38); cw = min(cw, im.width, im.height * ar); ch = cw / ar
    l = min(max(0, cx - cw / 2), im.width - cw); t = min(max(0, cy - ch / 2), im.height - ch)
    tile = im.crop((int(l), int(t), int(l + cw), int(t + ch))).resize((TW, TH), Image.LANCZOS).convert('RGBA')
    fr = Image.new('RGBA', (TW + 8, TH + 8), (255, 255, 255, 255)); fr.paste(tile, (4, 4))
    d = ImageDraw.Draw(fr); lab = f"{p['month']}.{p['day']}"
    d.text((12, TH - 4), lab, font=PRE(15), fill='black', anchor='ls'); d.text((11, TH - 5), lab, font=PRE(15), fill='white', anchor='ls')
    TILES[p['pid']] = fr
    return fr

def worship_bg():
    base = np.full((H, W, 3), rgb('#EAF5EE'), np.float32) + np.random.default_rng(3).normal(0, 3, (H, W, 1))
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert('RGBA')
WBG = None
def worship_frame(t, x_cam):
    global WBG
    if WBG is None: WBG = worship_bg()
    if t < W_TITLE:
        base = WBG.copy(); u = min(1, t / 0.6)
        ti = text_img([('매주 예배 모습', JUA(int(62 * (0.8 + 0.2 * u))), NAVY, 230), ('1월부터 12월까지, 주일마다 함께 예배했어요', PEN(38), TXT, 310)])
        ti.putalpha(ti.split()[3].point(lambda v: int(v * u))); base.alpha_composite(ti)
        fr = np.array(base.convert('RGB'))
        if t < 0.6: fr = (pan_frame(x_cam, 1) * (1 - t / 0.6) + fr * (t / 0.6)).astype(np.uint8)
        return fr
    t -= W_TITLE
    if t < WALL_T * len(WALLS):
        wi = int(t // WALL_T); tt = t - wi * WALL_T; wall = WALLS[wi]
        base = WBG.copy(); d = ImageDraw.Draw(base)
        ms = sorted({p['month'] for p in wall})
        d.text((W / 2, 36), f"매주 예배 모습  ·  {ms[0]}월 - {ms[-1]}월", font=PRE(24), fill=NAVY, anchor='mm')
        gx = (W - (NCOL * TW + (NCOL - 1) * GAP)) / 2; gy = 66
        for i, p in enumerate(wall):
            r, q = divmod(i, NCOL); u = min(1, max(0, (tt - 0.2 * i) / 0.35))
            if u <= 0: continue
            tl = face_tile(p); sc = 0.7 + 0.3 * (1 - (1 - u) ** 3)
            if sc < 1: tl = tl.resize((max(1, int(tl.width * sc)), max(1, int(tl.height * sc))), Image.BICUBIC)
            tl = tl.copy(); tl.putalpha(tl.split()[3].point(lambda v: int(v * u)))
            cx = gx + q * (TW + GAP) + TW / 2; cy = gy + r * (TH + GAP) + TH / 2
            base.alpha_composite(tl, (int(cx - tl.width / 2), int(cy - tl.height / 2)))
        fr = np.array(base.convert('RGB'))
        z = 1 + 0.04 * tt / WALL_T
        M = np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]])
        fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if tt > WALL_T - 0.4: fr = (fr * 0.5 + np.array(WBG.convert('RGB')) * 0.5).astype(np.uint8) if tt > WALL_T - 0.2 else fr
        return fr
    t -= WALL_T * len(WALLS)
    i = min(int(t // W_HD), len(w_heroes) - 1); tt = t - i * W_HD
    fr = kb_frame(w_heroes[i], tt, W_HD + 0.5)
    if tt < 0.4:
        prev = kb_frame(w_heroes[i - 1], W_HD + tt, W_HD + 0.5) if i > 0 else np.array(WBG.convert('RGB'))
        fr = (prev * (1 - tt / 0.4) + fr * (tt / 0.4)).astype(np.uint8)
    return fr

def render(out_path):
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', '25', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out_path], stdin=subprocess.PIPE)
    T0 = 0.0; marks = []
    for kind, dur, kw in segs:
        if kind == 'worship': dur = W_DUR
        nf = int(round(dur * FPS))
        label = {'opening': '오프닝', 'montage': '1년 몽타주', 'ending': '엔딩', 'worship': '매주 예배 모습'}.get(kind)
        if kind == 'event': label = CH[kw['k']][1]
        if kind == 'pan': label = f"파노라마 {month_at(kw['x0'] + W / 2)}월→{month_at(kw['x1'] + W / 2)}월"
        for f in range(nf):
            t = f / FPS; gt = T0 + t
            if kind == 'opening': fr = opening(t)
            elif kind == 'pan': fr = pan_frame(pan_pos(kw['x0'], kw['x1'], dur, t), gt / TOTAL)
            elif kind == 'event': fr = event_frames(kw['k'], t, kw['x'])
            elif kind == 'worship': fr = worship_frame(t, STRIP_W - W)
            elif kind == 'montage': fr = montage_frame(t)
            else: fr = ending(t)
            ff.stdin.write(np.ascontiguousarray(fr).tobytes())
        marks.append((T0, dur, kind, label))
        T0 += nf / FPS
    ff.stdin.close(); ff.wait()
    json.dump(marks, open('marks.json', 'w'), ensure_ascii=False)
    # 선택 목록 저장
    lst = {'pan': {k: [p['full'] for p in sel[k][2]] for k in sel},
           'hero': {k: [p['full'] for p in sel[k][0]] for k in sel if CH[k][0] == 'event'},
           'collage': {k: [p['full'] for p in sel[k][1]] for k in sel if CH[k][0] == 'event'},
           'montage': [p['full'] for p in mont]}
    json.dump(lst, open('selection.json', 'w'), ensure_ascii=False)

if __name__ == '__main__':
    render(sys.argv[1] if len(sys.argv) > 1 else 'preview.mp4')
