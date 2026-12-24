# 유년부 2026 회고 영상 렌더러 (시네마틱 버전: 7분, 속도 강약, 전환 효과, 비트 동기)
#   YB_SCALE=1 (기본): 960x540 시안, 썸네일 사용
#   YB_SCALE=2       : 1920x1080 최종본, 원본 사진 사용 (photos.json 의 full)
# 실행 위치: prepare_local.py 를 돌린 작업 폴더.  python render.py out.mp4   → out.mp4 는 무음, 음악은 music.py 로 따로 만들어 합침
import json, math, os, random, subprocess, sys, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

random.seed(7)
S = int(os.environ.get('YB_SCALE', '1'))
W, H, FPS = 960 * S, 540 * S, 30
BEAT, BAR = 12, 48            # 150 BPM: 1박 = 12프레임(0.4초), 1마디 = 48프레임(1.6초)
TARGET_F = 263 * BAR          # 약 7분 (420.8초)
def sc(v): return int(round(v * S))
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts') + '/'
def F(name, size): return ImageFont.truetype(FONT + name, max(1, int(size * S)))
JUA = lambda s: F('Jua-Regular.ttf', s)
PEN = lambda s: F('NanumPenScript-Regular.ttf', s)
PRE = lambda s: F('Pretendard-Bold.otf', s)

YEL, CORAL, MINT, NAVY, CREAM, TXT = '#F2B33D', '#F27C66', '#6CC5B0', '#2E4A7D', '#FFF8EC', '#3A3A3A'
def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def jl(path):
    raw = open(path, 'rb').read()
    try: return json.loads(raw.decode('utf-8'))
    except UnicodeDecodeError: return json.loads(raw.decode('cp949'))

# ---------------- 데이터 ----------------
P = jl('photos.json'); EMB = jl('emb_thumbs.json'); ALB = jl('albums.json')
PB = {p['pid']: p for p in P}
for p in P:
    p['date'] = p['adate']
    p['month'] = int(p['date'][5:7]); p['day'] = int(p['date'][8:10])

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
            if any(q['album'] == p['album'] and abs(q['pid'] - p['pid']) <= 4 and set(q['ids']) & set(p['ids']) for q in out): continue
            out.append(p)
        if len(out) >= n: break
    for p in out:
        used.add(p['pid'])
        for i in p['ids']: usage[i] = usage.get(i, 0) + 1
    return out

def chrono(ps): return sorted(ps, key=lambda p: (p['date'], p['pid']))

def fill(albums, n, have):
    if len(have) >= n: return have
    ids = {p['pid'] for p in have}
    rest = sorted([p for p in P if p['album'] in albums and p['pid'] not in used and p['pid'] not in ids], key=score, reverse=True)
    for p in rest[:n - len(have)]: used.add(p['pid']); have.append(p)
    return have

# (종류, 이름, 한줄문구, 앨범들, 파노라마 장수, 콜라주 장수, 히어로 장수, 배경색, 날짜표시, 버스트 장수)
CH = [
    ('event', '겨울성경학교', '추운 겨울, 마음은 제일 뜨거웠어요!', [9, 10, 11], 20, 9, 6, '#DCEBFA', '2.27 - 3.1', 16),
    ('event', '어린이주일', '너희는 하나님의 보물이야', [19], 6, 6, 3, '#FFE3DC', '5.3', 6),
    ('event', '여름수련회', '더워도 함께라서 좋았어', [25, 26, 27], 14, 9, 5, '#D8F3EC', '7.31 - 8.2', 14),
    ('mini', '금요기도회', None, [32], 4, None, None, None, '9.4', 0),
    ('mini', '윷놀이', None, [34], 5, None, None, None, '9.27', 0),
    ('mini', '감사트리', None, [40], 5, None, None, None, '11.8', 0),
    ('event', '추수감사주일', '감사가 열매 맺은 가을', [41], 3, 4, 3, '#FCE8C8', '11.15', 3),
    ('event', '드림스쿨 - 히스토리캠퍼스', '성경 속 이야기를 눈으로 보았어요', [42], 5, 6, 4, '#FFF1C2', '11.21', 5),
    ('event', '성탄발표회', '아기 예수님 오신 날을 기다려요', [46], 2, 4, 2, '#E3F0E0', '12.20', 2),
]
_NOT_WORSHIP = {9, 10, 11, 19, 25, 26, 27, 32, 34, 40, 41, 42, 46, 47}
WORSHIP = [a['id'] for a in ALB if a['id'] not in _NOT_WORSHIP]
MONTH_TXT = {1: '새해, 반가운 얼굴들', 2: '새해, 반가운 얼굴들', 3: '봄, 새 학년의 시작', 4: '봄, 새 학년의 시작',
             5: '가정의 달, 감사의 달', 6: '여름을 기다리며', 7: '뜨거운 여름', 8: '더워도 함께라서 좋았어', 9: '가을의 문턱에서',
             10: '감사가 열매 맺은 가을', 11: '감사가 열매 맺은 가을', 12: '다시, 성탄을 기다리며'}

sel = {}
for k, c in enumerate(CH):
    if c[0] == 'event':
        heroes = fill(c[3], c[6], pick(c[3], c[6], 0.14)); coll = fill(c[3], c[5], pick(c[3], c[5]))
        burst = fill(c[3], c[9], pick(c[3], c[9], 0.08)); pan = chrono(fill(c[3], c[4], pick(c[3], c[4])))
        sel[k] = dict(hero=heroes, coll=coll, burst=burst, pan=pan)
for k, c in enumerate(CH):
    if c[0] == 'mini': sel[k] = dict(hero=[], coll=[], burst=[], pan=chrono(fill(c[3], c[4], pick(c[3], c[4]))))

MONTH_ALB = {m: [a['id'] for a in ALB if a['id'] in WORSHIP and int(a['at'][5:7]) == m] for m in range(1, 13)}
mcards = {m: (chrono(pick(MONTH_ALB[m], 2, 0.12)) if MONTH_ALB[m] else []) for m in range(1, 13)}

wpool = []
for al in WORSHIP:
    n_al = next(a['n'] for a in ALB if a['id'] == al)
    wpool += pick([al], 2 if n_al >= 24 else 1, 0.16)
wpool = chrono(wpool)
w_heroes = sorted(wpool, key=lambda p: (p['hmax'] * min(len(p['ids']), 3)), reverse=True)[:6]
w_wall = [p for p in wpool if p not in w_heroes]
w_burst = pick(WORSHIP, 12, 0.09)
print('worship wall', len(w_wall), 'heroes', len(w_heroes), 'burst', len(w_burst), file=sys.stderr)

cand = sorted([p for p in P if p['pid'] in used and p['album'] != 47 and p['ids']], key=score, reverse=True)[:60]
mont, seen_pid = [], []
for p in cand:
    if any(q['album'] == p['album'] and abs(q['pid'] - p['pid']) <= 3 for q in mont): continue
    mont.append(p)
    if len(mont) >= 24: break
must = [p for p in P if p['album'] == 47]
mont = must + mont[:max(0, 28 - len(must))]
random.shuffle(mont)
print('montage', len(mont), file=sys.stderr)

# ---------------- 이미지 준비 (캐시) ----------------
@functools.lru_cache(maxsize=64)
def prep(pid):
    p = PB[pid]
    thim = ImageOps.exif_transpose(Image.open(p['th'])).convert('RGB')
    if S == 1: im = thim
    else:
        im = ImageOps.exif_transpose(Image.open(p['full'])).convert('RGB')
        hh = int(H * 1.3)
        if im.height > hh: im = im.resize((int(im.width * hh / im.height), hh), Image.LANCZOS)
    fsc = im.height / thim.height
    src = np.array(im)
    bgim = im.resize((W, int(W * im.height / im.width)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(18 * S))
    bgn = np.array(bgim, np.float32); y0 = max(0, (bgn.shape[0] - H) // 2)
    fb = (cv2.resize(bgn[y0:y0 + H], (W, H)) * 0.75).astype(np.uint8)
    faces = np.array(p['faces'], np.float32) * fsc if p['faces'] else None
    return src, fb, faces, H / im.height

def get_pil(p): return Image.fromarray(prep(p['pid'])[0])

def ease(t): return t * t * (3 - 2 * t)

def kb_frame(p, f, nf, mode=0, zoom=0.16):
    src, fb, faces, s0 = prep(p['pid']); ih, iw = src.shape[:2]
    if faces is not None:
        cx = (faces[:, 0].min() + faces[:, 2].max()) / 2; cy = (faces[:, 1].min() + faces[:, 3].max()) / 2
    else: cx, cy = iw / 2, ih / 2
    x = min(1.0, f / max(1, nf - 1)); u = ease(x) if mode % 2 == 0 else 1 - (1 - x) ** 3   # 짝수: 느-빠-느, 홀수: 빠르게 시작해 감속
    ox, oy = iw / 2, ih / 2
    if mode % 4 == 0: z = 1 + zoom * u; fx = ox + (cx - ox) * u * .8; fy = oy + (cy - oy) * u * .8
    elif mode % 4 == 1: z = 1.02 + zoom * (1 - u); fx = cx + (ox - cx) * u * .8; fy = cy + (oy - cy) * u * .8
    elif mode % 4 == 2: z = 1 + zoom * .7; fx = ox + (cx - ox) * .5 + (u - .5) * iw * .10; fy = oy + (cy - oy) * .6
    else: z = 1 + zoom * .7; fx = ox + (cx - ox) * .5 - (u - .5) * iw * .10; fy = oy + (cy - oy) * .6
    s = s0 * z
    M = np.float32([[s, 0, W / 2 - fx * s], [0, s, H / 2 - fy * s]])
    img = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=0)
    mask = cv2.warpAffine(np.ones(src.shape[:2], np.float32), M, (W, H))[..., None]
    return (img * mask + fb * (1 - mask)).astype(np.uint8)

# ---------------- 그래픽 유틸 ----------------
def bg_solid(w, h, color, seed=1, sig=3.5):
    rng = np.random.default_rng(seed); tile = rng.normal(0, sig, (min(h, 540 * S), 960 * S, 1)).astype(np.float32)
    out = np.empty((h, w, 3), np.uint8); base = np.array(rgb(color), np.float32)
    for x0 in range(0, w, 960 * S):
        cw = min(960 * S, w - x0); th = min(h, tile.shape[0])
        for y0 in range(0, h, th):
            ch = min(th, h - y0)
            out[y0:y0 + ch, x0:x0 + cw] = np.clip(base + tile[:ch, :cw], 0, 255).astype(np.uint8)
    return Image.fromarray(out)

def polaroid(p, ph=180, caption=None, rot=None):
    ph = sc(ph); im = get_pil(p)
    w = int(ph * im.width / im.height); im = im.resize((w, ph), Image.LANCZOS)
    bw, bb = sc(8), sc(30)
    card = Image.new('RGBA', (w + 2 * bw, ph + bw + bb), (255, 255, 255, 255))
    card.paste(im, (bw, bw))
    if caption:
        d = ImageDraw.Draw(card)
        d.text((card.width // 2, ph + bw + bb // 2 + 1), caption, font=PEN(24), fill=TXT, anchor='mm')
    rot = random.uniform(-3, 3) if rot is None else rot
    card = card.rotate(rot, resample=Image.BICUBIC, expand=True)
    pad = sc(16)
    sh = Image.new('RGBA', (card.width + 2 * pad, card.height + 2 * pad), (0, 0, 0, 0))
    a = card.split()[3].point(lambda v: int(v * 0.28))
    blk = Image.new('RGBA', card.size, (0, 0, 0, 255)); blk.putalpha(a)
    sh.paste(blk, (pad, pad + sc(5))); sh = sh.filter(ImageFilter.GaussianBlur(7 * S))
    sh.alpha_composite(card, (pad, pad))
    return sh

def text_layer(lines, color_shadow=True):
    """lines: (문자열, 폰트, 색, y) → RGBA numpy (H,W,4)"""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for (txt, font, color, y) in lines:
        if color_shadow: d.text((W / 2 + sc(2), sc(y) + sc(3)), txt, font=font, fill=(0, 0, 0, 150), anchor='mm')
        d.text((W / 2, sc(y)), txt, font=font, fill=color, anchor='mm')
    return np.array(im)

def put_layer(fr, layer, alpha=1.0, dy=0):
    if alpha <= 0: return fr
    if dy:
        M = np.float32([[1, 0, 0], [0, 1, dy]]); layer = cv2.warpAffine(layer, M, (W, H))
    a = layer[..., 3:4].astype(np.float32) / 255.0 * alpha
    return (fr * (1 - a) + layer[..., :3] * a).astype(np.uint8)

def blit(fr, card, x, y, alpha=1.0):
    h, w = card.shape[:2]; x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0: return
    c = card[y0 - y:y1 - y, x0 - x:x1 - x]; a = c[..., 3:4].astype(np.float32) / 255.0 * alpha
    fr[y0:y1, x0:x1] = (fr[y0:y1, x0:x1] * (1 - a) + c[..., :3] * a).astype(np.uint8)

SAND = (206, 176, 128)
def sand(fr, cx, cy, ch, u, seed, bg=(250, 240, 225), n=30, reach=380):
    """사진이 날아올 때 뒤따르는 모래 바람 입자 (u: 0=멀리, 1=도착)"""
    if u >= 1 or u <= 0: return
    rng = np.random.default_rng(seed); fade = (1 - u)
    for _ in range(n):
        px, py, r, ph = rng.uniform(0.1, 1.0), rng.uniform(-0.55, 0.55), rng.uniform(1.0, 2.6), rng.uniform(0, 6.28)
        x = int(cx + fade * sc(reach) * (0.5 + px) + px * sc(60)); y = int(cy + py * ch + math.sin(u * 9 + ph) * sc(7) * fade)
        if 0 <= x < W and 0 <= y < H - FH:
            a = min(1, fade * 1.6) * (0.35 + 0.5 * px); col = tuple(int(bg[i] * (1 - a) + SAND[i] * a) for i in range(3))
            cv2.circle(fr, (x, y), max(1, int(r * S)), col, -1, cv2.LINE_AA)

def letterbox(fr, bar=38):
    b = sc(bar); fr = fr.copy(); fr[:b] = 0; fr[-b:] = 0
    return fr

# ---------------- 파노라마 띠 ----------------
FH = sc(44)
BAR_Y, PITCH, LEAD = sc(250), sc(150), W
def evdate(c): mm, dd = c[8].split(' ')[0].split('.'); return int(mm), int(dd)
items = []
for m in range(1, 13):
    items.append(('month', m))
    ent = [(p['day'], 0, ('card', p)) for p in mcards[m]]
    for k, c in enumerate(CH):
        mm, dd = evdate(c)
        if mm == m: ent.append((dd, 1, ('stop' if c[0] == 'event' else 'mini', k)))
    ent.sort(key=lambda e: (e[0], e[1]))
    for _, _, it in ent:
        items.append(it)
        if it[0] in ('stop', 'mini'):
            for p in sel[it[1]]['pan']: items.append(('card', p))
x = LEAD; pos = []
for it in items:
    if it[0] == 'month': x += sc(60); pos.append(x); x += sc(150)
    elif it[0] in ('stop', 'mini'): pos.append(x); x += sc(70)
    else: pos.append(x); x += PITCH
STRIP_W = x + W
strip = bg_solid(STRIP_W, H - FH, CREAM).convert('RGBA')
d = ImageDraw.Draw(strip)
d.rectangle([0, BAR_Y - 2 * S, STRIP_W, BAR_Y + 2 * S], fill=YEL)
top = True; month_x = []; CARDS = []
for it, px in zip(items, pos):
    if it[0] == 'month':
        d.ellipse([px - sc(14), BAR_Y - sc(14), px + sc(14), BAR_Y + sc(14)], fill=YEL, outline='white', width=3 * S)
        d.text((px, BAR_Y - sc(34)), f'{it[1]}월', font=JUA(34), fill=NAVY, anchor='mb')
        month_x.append((px, it[1]))
    elif it[0] in ('stop', 'mini'):
        c = CH[it[1]]; big = it[0] == 'stop'
        d.regular_polygon((px, BAR_Y, sc(18 if big else 12)), 5, fill=CORAL if big else MINT, outline='white')
        d.text((px, BAR_Y + sc(26)), c[1] + ('' if big else f' {c[8]}'), font=JUA(22 if big else 18), fill=CORAL if big else '#3E9C88', anchor='mt')
    else:
        p = it[1]
        card = polaroid(p, 150, f"{p['month']}.{p['day']}")
        cy = BAR_Y - sc(22) - card.height // 2 + sc(14) if top else BAR_Y + sc(22) + card.height // 2 - sc(14)
        CARDS.append(dict(x=int(px), y=max(0, int(cy - card.height // 2)), img=np.array(card), w=card.width, h=card.height, top=top, seed=len(CARDS)))
        top = not top
strip_np = np.array(strip.convert('RGB')); del strip

_FOOT = {}
def footer(month, frac):
    key = (month, int(frac * W / 4))
    if key in _FOOT: return _FOOT[key]
    im = Image.new('RGB', (W, FH), rgb(NAVY)); d = ImageDraw.Draw(im)
    cw = W / 12
    for m in range(1, 13):
        x0 = int((m - 1) * cw)
        if m < month: d.rectangle([x0 + 2 * S, 6 * S, x0 + cw - 2 * S, 38 * S], fill='#4D6AA0')
        if m == month: d.rectangle([x0 + 2 * S, 6 * S, x0 + cw - 2 * S, 38 * S], fill=YEL)
        d.text((x0 + cw / 2, 22 * S), f'{m}월', font=PRE(15), fill=NAVY if m == month else 'white', anchor='mm')
    d.rectangle([0, 0, int(W * frac), 3 * S], fill=CORAL)
    _FOOT[key] = np.array(im); return _FOOT[key]

HEAD = {}
def header(month):
    if month not in HEAD:
        im = Image.new('RGBA', (W, sc(100)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([sc(16), sc(14), sc(316), sc(86)], sc(16), fill=(255, 255, 255, 215))
        d.text((sc(32), sc(50)), f'{month}월', font=JUA(52), fill=NAVY, anchor='lm')
        d.text((sc(132), sc(50)), MONTH_TXT[month], font=PEN(30), fill=TXT, anchor='lm')
        HEAD[month] = np.array(im)
    return HEAD[month]

def month_at(xc):
    m = 1
    for px, mm in month_x:
        if px <= xc: m = mm
    return m

def pan_frame(xf, frac, v=0.0):
    M = np.float32([[1, 0, -xf], [0, 1, 0]])
    fr = cv2.warpAffine(strip_np, M, (W, H - FH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    for c in CARDS:
        sx = c['x'] - xf
        if sx - c['w'] / 2 > W + sc(500) or sx + c['w'] / 2 < 0: continue
        u = min(1.0, max(0.0, (W * 0.99 - sx) / (W * 0.36))); e = ease(u)          # 화면 오른쪽에서 들어오며 날아와 자리 잡음
        x0 = int(c['x'] - xf - c['w'] / 2 + (1 - e) * sc(240)); y0 = int(c['y'] + (1 - e) * sc(46) * (1 if c['top'] else -1))
        sand(fr, c['x'] - xf, c['y'] + c['h'] / 2, c['h'], u, c['seed'])
        blit(fr, c['img'], x0, y0, e)
    k = int(abs(v) / FPS * 0.5)           # 빠를 때 모션 블러
    if k >= 3: fr = cv2.blur(fr, (k, 1))
    m = month_at(xf + W / 2)
    out = np.empty((H, W, 3), np.uint8); out[:H - FH] = fr; out[H - FH:] = footer(m, frac)
    px = max([q for q, mm in month_x if q <= xf + W / 2] or [-1e9]); dx = xf + W / 2 - px
    ha = 1.0 if dx < sc(380) else max(0.0, 1 - (dx - sc(380)) / sc(160))
    if ha > 0:
        hd = header(m); a = hd[..., 3:4] / 255.0 * ha; hh = hd.shape[0]
        out[:hh] = (out[:hh] * (1 - a) + hd[..., :3] * a).astype(np.uint8)
    return out

# 파노라마 속도: 사진이 드문 구간은 빠르게, 사진이 있는 구간은 천천히 (좌표 기준 속도 → 시간 환산)
CARD_X = np.array([c['x'] for c in CARDS], np.float32)
V_SLOW, V_FAST = 95 * S, 250 * S          # px/s (960 기준 95~250)
def make_pan(x0, x1):
    xs = np.linspace(x0, x1, 1500); dens = np.array([(np.abs(CARD_X - x - W / 2) < W * 0.55).sum() for x in xs], np.float32)
    k = np.ones(61) / 61; dens = np.convolve(np.pad(dens, 30, mode='edge'), k, 'valid')
    v = V_FAST + (V_SLOW - V_FAST) * np.clip(dens / 2.5, 0, 1)
    dd = np.minimum(np.abs(xs - x0), np.abs(xs - x1)); v = v * np.clip(dd / (260 * S), 0.12, 1)     # 출발·도착은 부드럽게
    t = np.concatenate([[0], np.cumsum(np.diff(xs) / ((v[1:] + v[:-1]) / 2))])
    return xs, t
def pan_state(seg, f):
    xs, t = seg['tab']; u = f / seg['nf']; h = 0.01
    x = float(np.interp(u * t[-1], t, xs)); x2 = float(np.interp(min(1, u + h) * t[-1], t, xs)); x1 = float(np.interp(max(0, u - h) * t[-1], t, xs))
    return x, (x2 - x1) / (2 * h) / (seg['nf'] / FPS)

# ---------------- 전환 효과 ----------------
def _warp(img, sca, ang, tx=0.0):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), ang, sca); M[0, 2] += tx
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def trans(a, b, u, style):
    e = ease(u); sn = math.sin(math.pi * u)
    if style == 'soft':
        out = _warp(a, 1 + 0.05 * e, 0).astype(np.float32) * (1 - e) + _warp(b, 1.05 - 0.05 * e, 0).astype(np.float32) * e
    elif style == 'zoom':
        out = _warp(a, 1 + 0.9 * e, 0) * (1 - e) + _warp(b, 0.55 + 0.45 * e, 0) * e
        k = int(1 + 16 * S * sn)
        if k > 1: out = cv2.blur(out, (k, k))
    elif style == 'spin':
        out = _warp(a, 1 + 0.6 * e, 40 * e) * (1 - e) + _warp(b, 1.6 - 0.6 * e, -40 * (1 - e)) * e
        k = int(1 + 10 * S * sn)
        if k > 1: out = cv2.blur(out, (k, k))
    elif style == 'whip':
        canvas = np.concatenate([a, b], 1); off = int(e * W); out = canvas[:, off:off + W]
        k = int(1 + 110 * S * sn)
        if k > 1: out = cv2.blur(out, (k, 1))
    elif style == 'flash':
        out = a * (1 - 2 * u) + 255 * 2 * u if u < .5 else 255 * (2 - 2 * u) + b * (2 * u - 1)
    else:  # rgb 분리 글리치
        out = a.astype(np.float32) * (1 - e) + b.astype(np.float32) * e; sh = int(36 * S * sn)
        if sh: out[..., 0] = np.roll(out[..., 0], sh, 1); out[..., 2] = np.roll(out[..., 2], -sh, 1)
    return np.clip(out, 0, 255).astype(np.uint8)
STYLES = ['soft']

# ---------------- 구간(샷) 구성 ----------------
def burst_shots(photos):
    if not photos: return []
    B = max(1, round(len(photos) / 3)); b2 = B // 2; b1 = B - b2
    out = []; i = 0
    for _ in range(2 * b1): out.append(('burst', 2 * BEAT, photos[i % len(photos)], i)); i += 1
    for _ in range(4 * b2): out.append(('burst', BEAT, photos[i % len(photos)], i)); i += 1
    return out

def event_shots(k):
    s = sel[k]; sh = [('title', 2 * BAR, k), ('coll', 4 * BAR, k)]
    for i, p in enumerate(s['hero']): sh.append(('hero', 2 * BAR if i % 2 == 0 else BAR, p, i))
    sh += burst_shots(s['burst'])
    if s['hero']: sh.append(('hold', 2 * BAR, s['hero'][-1], 1))
    return sh

WALLS = [w_wall[i:i + 15] for i in range(0, len(w_wall), 15)]
def worship_shots():
    sh = [('wtitle', 2 * BAR, None)] + [('wall', 4 * BAR, wi) for wi in range(len(WALLS))]
    for i, p in enumerate(w_heroes): sh.append(('hero', 2 * BAR if i % 2 == 0 else BAR, p, i + 1))
    sh += burst_shots(w_burst)
    sh.append(('hold', 2 * BAR, w_heroes[-1], 1))
    return sh

def montage_shots():
    sh = []
    for i in range(12): sh.append(('burst', 2 * BEAT, mont[i % len(mont)], i))
    for i in range(12): sh.append(('burst', BEAT, mont[(12 + i) % len(mont)], i))
    sh.append(('hold', 2 * BAR, mont[-1], 1))
    return sh

tease = [sel[k]['hero'][0] for k, c in enumerate(CH) if c[0] == 'event' and sel[k]['hero']]
tease = (tease + [p for k in sel for p in sel[k]['coll'][:1]])[:8]

segs = [dict(kind='opening', nf=8 * BAR)]
stops = [(px, it[1]) for it, px in zip(items, pos) if it[0] == 'stop']
targets = [px - W / 2 for px, _ in stops] + [STRIP_W - W]
cam = 0.0; profs = ['build', 'wave', 'drop']
for i, tx in enumerate(targets):
    segs.append(dict(kind='pan', x0=cam, x1=tx, tab=make_pan(cam, tx), nf=0)); cam = tx
    if i < len(stops):
        k = stops[i][1]; shots = event_shots(k)
        segs.append(dict(kind='event', k=k, shots=shots, nf=sum(s[1] for s in shots), x=cam))
shots = worship_shots(); segs.append(dict(kind='worship', shots=shots, nf=sum(s[1] for s in shots)))
shots = montage_shots(); segs.append(dict(kind='montage', shots=shots, nf=sum(s[1] for s in shots)))
segs.append(dict(kind='ending', nf=10 * BAR))

for sg in segs:
    if sg['kind'] == 'pan': sg['nf'] = max(2 * BAR, int(math.ceil(sg['tab'][1][-1] * FPS / BAR)) * BAR)
if os.environ.get('YB_SAMPLE'):                      # 샘플: 오프닝 ~ 첫 큰 행사(겨울성경학교)까지
    segs = segs[:3]
TOTAL_F = sum(s['nf'] for s in segs)
print('TOTAL seconds', round(TOTAL_F / FPS, 1), 'pan cards', len(CARDS), file=sys.stderr)

# ---------------- 샷 렌더 ----------------
CARD_CACHE = {}; BGS = {}; TXT_CACHE = {}
def cached_bg(key, color):
    if key not in BGS: BGS[key] = np.array(bg_solid(W, H, color, seed=hash(key) % 1000))
    return BGS[key]

def caption_layer(p):
    key = ('cap', p['pid'])
    if key not in TXT_CACHE:
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); txt = f"{p['month']}월 {p['day']}일"
        d.text((sc(46) + 2, H - sc(62) + 2), txt, font=PRE(24), fill=(0, 0, 0, 170), anchor='ls')
        d.text((sc(46), H - sc(62)), txt, font=PRE(24), fill='white', anchor='ls')
        TXT_CACHE[key] = np.array(im)
    return TXT_CACHE[key]

def shot_frame(shot, f, seg):
    kind, nf = shot[0], shot[1]
    if kind == 'hero':
        p, i = shot[2], shot[3]
        fr = kb_frame(p, f, nf, mode=i, zoom=0.18)
        fr = letterbox(fr)
        return put_layer(fr, caption_layer(p), min(1, max(0, (f - 8) / 8)) * min(1, (nf - f) / 6))
    if kind == 'burst':
        p, i = shot[2], shot[3]
        return letterbox(kb_frame(p, f, nf, mode=i % 4, zoom=0.10))
    if kind == 'hold':
        return letterbox(kb_frame(shot[2], f, nf, mode=1, zoom=0.22))
    if kind == 'title':
        k = shot[2]; c = CH[k]; s = sel[k]; p = (s['hero'] or s['coll'] or s['burst'])[-1]
        fr = (kb_frame(p, f, nf, mode=0, zoom=0.12).astype(np.float32) * 0.34).astype(np.uint8)
        key = ('title', k)
        if key not in TXT_CACHE:
            TXT_CACHE[key] = text_layer([(c[1], JUA(80), 'white', 240), (c[8], PRE(28), YEL, 318), (c[2], PEN(46), 'white', 392)])
        u = min(1, f / 20)
        fr = put_layer(fr, TXT_CACHE[key], u, -int((1 - u) * sc(40)))
        ln = int(sc(300) * ease(min(1, max(0, (f - 14) / 24))))
        fr[sc(276):sc(276) + 3 * S, W // 2 - ln // 2:W // 2 + ln // 2] = rgb(CORAL)
        return fr
    if kind == 'coll':
        k = shot[2]; c = CH[k]; cs = sel[k]['coll']; n = len(cs); small = n > 6
        if k not in CARD_CACHE: CARD_CACHE[k] = [np.array(polaroid(p, 108 if small else 150, f"{p['month']}.{p['day']}")) for p in cs]
        key = ('colltitle', k)
        if key not in TXT_CACHE: TXT_CACHE[key] = text_layer([(c[1], JUA(34), NAVY, 34)], False)
        fr = put_layer(cached_bg(('coll', k), c[7]).copy(), TXT_CACHE[key], 1.0)
        cxs = 220 if small else 290; ry = 150 if small else 215; y0 = 130 if small else 175
        for i, cd in enumerate(CARD_CACHE[k]):
            r, q = divmod(i, 3); h_, w_ = cd.shape[:2]
            cx = W / 2 + (q - 1) * sc(cxs) + sc(12 if r % 2 else -12); cy = sc(y0 + r * ry)
            tt = (f - 10 * i) / FPS
            if tt <= 0: continue
            u = min(1.0, tt / 1.1); e = ease(u)
            sand(fr, cx + (1 - e) * sc(700) - w_ / 2, cy, h_, u, 100 * k + i, bg=rgb(c[7]), n=36, reach=300)
            blit(fr, cd, int(cx - w_ / 2 + (1 - e) * sc(700)), int(cy - h_ / 2 + (1 - e) * sc(40)), e)
        z = 1 + 0.03 * f / nf
        return cv2.warpAffine(fr, np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if kind == 'wtitle':
        fr = cached_bg('w', '#EAF5EE').copy(); key = ('wt',)
        if key not in TXT_CACHE: TXT_CACHE[key] = text_layer([('매주 예배 모습', JUA(70), NAVY, 230), ('1월부터 12월까지, 주일마다 함께 예배했어요', PEN(40), TXT, 315)], False)
        u = min(1, f / 24)
        return put_layer(fr, TXT_CACHE[key], u, -int((1 - u) * sc(36)))
    if kind == 'wall':
        return wall_frame(f, nf, shot[2])
    raise ValueError(kind)

TW, TH, GAP, NCOL = sc(176), sc(140), sc(12), 5
TILES = {}
def face_tile(p):
    if p['pid'] in TILES: return TILES[p['pid']]
    src, _, faces, _ = prep(p['pid']); im = Image.fromarray(src); ar = TW / TH
    if faces is not None: x0, y0, x1, y1 = faces[:, 0].min(), faces[:, 1].min(), faces[:, 2].max(), faces[:, 3].max()
    else: x0, y0, x1, y1 = im.width * .3, im.height * .3, im.width * .7, im.height * .7
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - (y1 - y0) * 0.1
    cw = max((x1 - x0) * 1.9, (y1 - y0) * 1.9 * ar, im.width * 0.38); cw = min(cw, im.width, im.height * ar); ch = cw / ar
    l = min(max(0, cx - cw / 2), im.width - cw); t = min(max(0, cy - ch / 2), im.height - ch)
    tile = im.crop((int(l), int(t), int(l + cw), int(t + ch))).resize((TW, TH), Image.LANCZOS).convert('RGBA')
    fr = Image.new('RGBA', (TW + 8 * S, TH + 8 * S), (255, 255, 255, 255)); fr.paste(tile, (4 * S, 4 * S))
    d = ImageDraw.Draw(fr); lab = f"{p['month']}.{p['day']}"
    d.text((12 * S, TH - 4 * S), lab, font=PRE(15), fill='black', anchor='ls'); d.text((11 * S, TH - 5 * S), lab, font=PRE(15), fill='white', anchor='ls')
    TILES[p['pid']] = fr; return fr

def wall_frame(f, nf, wi):
    wall = WALLS[wi]; base = Image.fromarray(cached_bg('w', '#EAF5EE')).convert('RGBA'); d = ImageDraw.Draw(base)
    ms = sorted({p['month'] for p in wall})
    d.text((W / 2, sc(36)), f"매주 예배 모습  ·  {ms[0]}월 - {ms[-1]}월", font=PRE(24), fill=NAVY, anchor='mm')
    gx = (W - (NCOL * TW + (NCOL - 1) * GAP)) / 2; gy = sc(66)
    for i, p in enumerate(wall):
        r, q = divmod(i, NCOL); u = min(1, max(0, (f - 6 * i) / 10))      # 한 박(12프레임)에 2장씩 팡팡
        if u <= 0: continue
        tl = face_tile(p); scl = 0.6 + 0.4 * (1 - (1 - u) ** 3)
        if scl < 1: tl = tl.resize((max(1, int(tl.width * scl)), max(1, int(tl.height * scl))), Image.BICUBIC)
        tl = tl.copy(); tl.putalpha(tl.split()[3].point(lambda v: int(v * u)))
        cx = gx + q * (TW + GAP) + TW / 2; cy = gy + r * (TH + GAP) + TH / 2
        base.alpha_composite(tl, (int(cx - tl.width / 2), int(cy - tl.height / 2)))
    fr = np.array(base.convert('RGB')); z = 1 + 0.05 * f / nf
    return cv2.warpAffine(fr, np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

def shots_frame(seg, f):
    acc = 0
    for i, sh in enumerate(seg['shots']):
        if f < acc + sh[1]: break
        acc += sh[1]
    lf = f - acc; fr = shot_frame(sh, lf, seg)
    TRS = min(18, sh[1] // 2)
    if i > 0 and lf < TRS and sh[0] != 'title':
        prev = shot_frame(seg['shots'][i - 1], seg['shots'][i - 1][1] - 1, seg)
        fr = trans(prev, fr, (lf + 1) / (TRS + 1), 'soft')
    return fr

# ---------------- 오프닝 / 엔딩 ----------------
def opening(f):
    t = f / FPS
    if f >= 6 * BAR:                      # 마지막 3.2초: 하이라이트 예고편(번개 컷)
        i = (f - 6 * BAR) // (2 * BEAT); lf = (f - 6 * BAR) % (2 * BEAT)
        fr = kb_frame(tease[i % len(tease)], lf, 2 * BEAT, mode=i, zoom=0.12)
        if lf < 8 and i > 0: fr = trans(letterbox(kb_frame(tease[(i - 1) % len(tease)], 2 * BEAT - 1, 2 * BEAT, mode=i - 1, zoom=0.12)), letterbox(fr), (lf + 1) / 9, 'soft'); return fr
        return letterbox(fr)
    base = Image.fromarray(cached_bg('cream', CREAM)).convert('RGBA'); d = ImageDraw.Draw(base)
    a1 = min(1, max(0, (t - 0.3) / 0.9))
    key = ('open',)
    if key not in TXT_CACHE:
        TXT_CACHE[key] = text_layer([('잠실새내교회 유년부', PRE(26), NAVY, 150), ('2026', JUA(130), CORAL, 250), ('하나님과 함께 자란 우리', PEN(52), TXT, 350)], False)
    fr = np.array(base.convert('RGB'))
    zs = 1.12 - 0.12 * ease(min(1, t / 3))
    fr = put_layer(fr, TXT_CACHE[key], a1)
    u = ease(min(1, max(0, (t - 3.2) / 4.8)))
    im = Image.fromarray(fr); d = ImageDraw.Draw(im)
    d.rectangle([0, sc(450), int(W * u), sc(454)], fill=YEL)
    for m in range(1, 13):
        x = int((m - 0.5) * W / 12)
        if x < W * u:
            d.ellipse([x - sc(7), sc(445), x + sc(7), sc(459)], fill=YEL); d.text((x, sc(478)), f'{m}월', font=PRE(15), fill=NAVY, anchor='mm')
    fr = np.array(im)
    if t < 1.0: fr = (fr * ease(t / 1.0)).astype(np.uint8)      # 검은 화면에서 페이드 인
    return fr

END_LINES = [('한 해 동안 사랑으로 함께해 주신', PEN(44), 'white', 190), ('부모님과 선생님, 감사합니다', PEN(44), 'white', 245),
             ('“너희는 하나님의 사랑을 받는 자녀니라”', PRE(22), YEL, 330), ('(말씀 구절 자리)', PRE(16), '#9FB2D6', 362),
             ('잠실새내교회 유년부 2026', JUA(30), 'white', 440)]
def ending(f):
    t = f / FPS; fr = cached_bg('navy', NAVY).copy()
    for j, ln in enumerate(END_LINES):
        key = ('end', j)
        if key not in TXT_CACHE: TXT_CACHE[key] = text_layer([ln], False)
        a = min(1, max(0, (t - 0.8 - j * 1.6) / 1.0))
        fr = put_layer(fr, TXT_CACHE[key], a, int((1 - a) * sc(14)))
    if f > 9 * BAR: fr = (fr * max(0, 1 - (f - 9 * BAR) / BAR)).astype(np.uint8)
    return fr

# ---------------- 후처리 (비트 펀치 + 비네트 + 필름 그레인) ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.34 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2)[..., None].astype(np.float32)
GRAIN = [np.random.default_rng(i).normal(0, 3.0, (H, W, 1)).astype(np.float32) for i in range(6)]
def post(fr, g, kind):
    return (fr.astype(np.float32) * VIG).astype(np.uint8)      # 고정 비네트만 (흔들림·깜빡임 없음)

SHOT_ENERGY = {'title': .55, 'coll': .7, 'hero': .8, 'burst': 1.0, 'hold': .55, 'wtitle': .5, 'wall': .8}
def render(out_path):
    big = S > 1
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', '17' if big else '24', '-preset', 'slow' if big else 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out_path], stdin=subprocess.PIPE)
    marks, energy = [], []; g = 0; prev_last = None; TR = 24
    for si, seg in enumerate(segs):
        kind, nf = seg['kind'], seg['nf']; T0 = g / FPS
        label = {'opening': '오프닝', 'montage': '1년 몽타주', 'ending': '엔딩', 'worship': '매주 예배 모습'}.get(kind)
        if kind == 'event': label = CH[seg['k']][1]
        if kind == 'pan': label = f"파노라마 {month_at(seg['x0'] + W / 2)}월→{month_at(seg['x1'] + W / 2)}월"
        marks.append((T0, nf / FPS, kind, label))
        # 에너지(음악용)
        if kind == 'opening': energy += [(T0, 6 * BAR / FPS, 0.35), (T0 + 6 * BAR / FPS, 2 * BAR / FPS, 1.0)]
        elif kind == 'pan': energy.append((T0, nf / FPS, 0.72))
        elif kind == 'ending': energy.append((T0, nf / FPS, 0.45))
        else:
            a = 0
            for sh in seg['shots']:
                energy.append((T0 + a / FPS, sh[1] / FPS, 1.0 if kind == 'montage' and sh[0] == 'burst' else SHOT_ENERGY[sh[0]])); a += sh[1]
        style = STYLES[si % len(STYLES)]
        for f in range(nf):
            if kind == 'opening': fr = opening(f)
            elif kind == 'pan': xf, v = pan_state(seg, f); fr = pan_frame(xf, g / TOTAL_F, v)
            elif kind == 'ending': fr = ending(f)
            else: fr = shots_frame(seg, f)
            if prev_last is not None and f < TR: fr = trans(prev_last, fr, (f + 1) / (TR + 1), style)
            fr = post(fr, g, kind)
            ff.stdin.write(np.ascontiguousarray(fr).tobytes()); g += 1
            if f == nf - 1: prev_last = fr
        print(f'[{si + 1}/{len(segs)}] {label} done', file=sys.stderr, flush=True)
    ff.stdin.close(); ff.wait()
    json.dump(marks, open('marks.json', 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(energy, open('energy.json', 'w'))
    lst = {'pan': {k: [p['full'] for p in sel[k]['pan']] for k in sel},
           'hero': {k: [p['full'] for p in sel[k]['hero']] for k in sel},
           'collage': {k: [p['full'] for p in sel[k]['coll']] for k in sel},
           'burst': {k: [p['full'] for p in sel[k]['burst']] for k in sel},
           'month_cards': {m: [p['full'] for p in v] for m, v in mcards.items()},
           'worship': [p['full'] for p in w_wall + w_heroes + w_burst],
           'montage': [p['full'] for p in mont]}
    json.dump(lst, open('selection.json', 'w', encoding='utf-8'), ensure_ascii=False)

if __name__ == '__main__':
    render(sys.argv[1] if len(sys.argv) > 1 else 'preview_silent.mp4')
