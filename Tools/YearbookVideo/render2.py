# 유년부 2026 회고 — 방식 2 (v2): 시네마틱 휴먼 다큐, 빠른 호흡 + 부드러운 변신 전환 + 시간 흐름 표시
#   python render2.py out_silent.mp4     # 샘플: PART 1(OPENING) + PART 2(BEGINNING: 1~2월), 약 79초
#   YB_SCALE=2 → 1920x1080.   실행 위치: prepare_local.py 를 돌린 작업 폴더.  음악: music2.py cues2.json out.wav
# 원칙: 흔들림·번쩍임·파티클 없음. 전환은 홍채(iris)·밀기·블라인드·대각 와이프·크로스줌처럼 부드럽게 '변신'.
import json, math, os, random, subprocess, sys, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

random.seed(11)
S = int(os.environ.get('YB_SCALE', '1'))
W, H, FPS = 960 * S, 540 * S, 30
BPM = 100; BEAT = 18                      # 100BPM → 1박 = 18프레임
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts') + '/'
def sc(v): return int(round(v * S))
def F(name, size): return ImageFont.truetype(FONT + name, max(1, int(size * S)))
MED, BOLD, XB = 'Pretendard-Medium.otf', 'Pretendard-Bold.otf', 'Pretendard-ExtraBold.otf'

def jl(path):
    raw = open(path, 'rb').read()
    try: return json.loads(raw.decode('utf-8'))
    except UnicodeDecodeError: return json.loads(raw.decode('cp949'))

# ---------------- 자료 ----------------
P = jl('photos.json'); EMB = jl('emb_thumbs.json'); ALB = jl('albums.json')
PB = {p['pid']: p for p in P}
for p in P:
    p['month'] = int(p['adate'][5:7]); p['day'] = int(p['adate'][8:10]); p['date'] = p['adate']
cents, cnt = [], []
for p in P:
    ids = []
    for f in EMB.get(p['th'], []):
        b = f['b']
        if (b[3] - b[1]) / 300 < 0.08: continue
        e = np.array(f['e'])
        if cents:
            sims = np.array(cents) @ e; k = int(sims.argmax())
            if sims[k] > 0.42:
                cents[k] = (cents[k] * cnt[k] + e); cents[k] /= np.linalg.norm(cents[k]); cnt[k] += 1; ids.append(k); continue
        cents.append(e); cnt.append(1); ids.append(len(cents) - 1)
    p['ids'] = ids; p['faces'] = [f['b'] for f in EMB.get(p['th'], [])]

def score(p):
    h = min(p['hmax'], 0.35)
    return h * 3 + min(len(p['ids']), 3) * 0.10 + math.log1p(p['sharp']) * 0.10 - (0.3 if p['hmax'] > 0.55 else 0)

used, usage = set(), {}
def choose(pool, n, per_person=2, minh=0.0, month_cap=None, key=score):
    out = []; mc = {}
    for p in sorted(pool, key=key, reverse=True):
        if len(out) >= n: break
        if p['pid'] in used or p['hmax'] < minh or not p['ids']: continue
        if any(usage.get(i, 0) >= per_person for i in p['ids']): continue
        if any(q['album'] == p['album'] and abs(q['pid'] - p['pid']) <= 3 for q in out): continue
        if month_cap and mc.get(p['month'], 0) >= month_cap: continue
        out.append(p); mc[p['month']] = mc.get(p['month'], 0) + 1; used.add(p['pid'])
        for i in p['ids']: usage[i] = usage.get(i, 0) + 1
    return out

NOT47 = [p for p in P if p['album'] != 47]
p1 = choose(NOT47, 17, per_person=2, minh=0.20, month_cap=3)
if len(p1) < 17: p1 += choose(NOT47, 17 - len(p1), per_person=2, minh=0.12)
print('part1 photos', len(p1), file=sys.stderr)

# ---------------- 이미지 · 카메라 ----------------
@functools.lru_cache(maxsize=48)
def prep(pid):
    p = PB[pid]
    thim = ImageOps.exif_transpose(Image.open(p['th'])).convert('RGB')
    im = ImageOps.exif_transpose(Image.open(p['full'])).convert('RGB')
    hh = int(H * 1.5)
    if im.height > hh: im = im.resize((int(im.width * hh / im.height), hh), Image.LANCZOS)
    fsc = im.height / thim.height
    faces = np.array(p['faces'], np.float32) * fsc if p['faces'] else None
    src = np.array(im); ih, iw = src.shape[:2]
    if faces is not None:
        cx = float((faces[:, 0].min() + faces[:, 2].max()) / 2); cy = float((faces[:, 1].min() + faces[:, 3].max()) / 2)
        fh = float((faces[:, 3].max() - faces[:, 1].min()) / ih); nfc = len(faces)
    else: cx, cy, fh, nfc = iw / 2, ih / 2, 0.0, 0
    return dict(src=src, im=im, cx=cx, cy=cy, fh=fh, nfc=nfc, iw=iw, ih=ih)

_BG = {}
def blur_bg(pid, ow, oh):
    k = (pid, ow, oh)
    if k not in _BG:
        d = prep(pid); im = d['im']
        bgim = im.resize((ow, max(oh, int(ow * d['ih'] / d['iw']))), Image.LANCZOS).filter(ImageFilter.GaussianBlur(22 * S))
        bgn = np.array(bgim, np.float32); y0 = max(0, (bgn.shape[0] - oh) // 2)
        _BG[k] = (cv2.resize(bgn[y0:y0 + oh], (ow, oh)) * 0.7).astype(np.uint8)
        if len(_BG) > 60: _BG.pop(next(iter(_BG)))
    return _BG[k]

def sine_io(x): x = min(1.0, max(0.0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def curve(x, kind):
    x = min(1.0, max(0.0, x))
    return sine_io(x) if kind == 'io' else (x * x if kind == 'in' else 1 - (1 - x) ** 2)

def camera(p, f, nf, mode, zoom, cur='io', ow=None, oh=None, panel=False):
    """사진 한 장의 카메라 무브. 반환: (영상, 화면상의 얼굴 위치)"""
    ow = ow or W; oh = oh or H
    d = prep(p['pid']); iw, ih = d['iw'], d['ih']; cx, cy = d['cx'], d['cy']; ar = iw / ih
    cover = panel or ar >= 1.3 or (d['fh'] >= 0.12 and 0 < d['nfc'] <= 2)
    s0 = max(ow / iw, oh / ih) if cover else oh / ih
    ox, oy = iw / 2, ih / 2
    u = curve(f / max(1, nf - 1), cur)
    if mode == 'push': z = 1 + zoom * u; a = 0.35 + 0.55 * u
    elif mode == 'pull': z = 1 + zoom * (1 - u); a = 0.9 - 0.55 * u
    elif mode == 'drift_r': z = 1 + zoom * 0.55; a = 0.6; ox += (u - .5) * iw * 0.06
    else: z = 1 + zoom * 0.55; a = 0.6; ox -= (u - .5) * iw * 0.06
    fx = ox + (cx - ox) * a; fy = oy + (cy - oy) * a
    s = s0 * z
    if cover:
        hw, hh = ow / 2 / s, oh / 2 / s
        fx = min(max(fx, hw), iw - hw) if iw > 2 * hw else iw / 2
        fy = min(max(fy, hh), ih - hh) if ih > 2 * hh else ih / 2
    M = np.float32([[s, 0, ow / 2 - fx * s], [0, s, oh / 2 - fy * s]])
    img = cv2.warpAffine(d['src'], M, (ow, oh), flags=cv2.INTER_CUBIC, borderValue=0)
    if not cover:
        mask = cv2.warpAffine(np.ones(d['src'].shape[:2], np.float32), M, (ow, oh))[..., None]
        sb = 1 + (z - 1) * 0.4
        bg = cv2.warpAffine(blur_bg(p['pid'], ow, oh), np.float32([[sb, 0, ow / 2 * (1 - sb)], [0, sb, oh / 2 * (1 - sb)]]), (ow, oh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        img = (img * mask + bg * (1 - mask)).astype(np.uint8)
    face = (float(s * cx + M[0, 2]), float(s * cy + M[1, 2]))
    return img, face

# ---------------- 색보정 ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.26 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2)[..., None].astype(np.float32)
TINT = np.array([1.03, 1.0, 0.95], np.float32)
def grade(fr):
    x = fr.astype(np.float32) / 255.0
    x = x + 0.12 * (x - 0.5) * (1 - np.abs(2 * x - 1))
    g = x.mean(2, keepdims=True); x = g + (x - g) * 0.96
    x = x * TINT * 0.985 + 0.01
    return np.clip(x * VIG * 255, 0, 255).astype(np.uint8)

# ---------------- 타이포 ----------------
def tracked(d, xy, txt, font, fill, track, anchor='c'):
    widths = [d.textlength(c, font=font) for c in txt]; total = sum(widths) + track * (len(txt) - 1)
    x = xy[0] - total / 2 if anchor == 'c' else xy[0]; y = xy[1]
    for c, w in zip(txt, widths):
        d.text((x, y), c, font=font, fill=fill, anchor='lm'); x += w + track
    return total

def text_layer(lines, anchor='c', x=None):
    """lines: (문자열, 폰트, 크기, 색, y, 자간) → RGBA (그림자 포함)"""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for txt, fn, size, col, y, tr in lines:
        f = F(fn, size); px = (W / 2 if x is None else sc(x))
        tracked(d, (px + 1.5 * S, sc(y) + 2.5 * S), txt, f, (0, 0, 0, 120), tr * S, anchor)
        tracked(d, (px, sc(y)), txt, f, col, tr * S, anchor)
    return np.array(im)

def put_layer(fr, layer, alpha=1.0, wipe=None, dy=0, fe=40):
    """wipe: 0~1 이면 왼쪽→오른쪽으로 글자가 드러남"""
    if alpha <= 0: return fr
    a = layer[..., 3:4].astype(np.float32) / 255.0 * alpha
    if dy: a = np.roll(a, dy, 0); layer = np.roll(layer, dy, 0)
    if wipe is not None:
        fe = sc(fe); ramp = np.clip((wipe * (W + fe) - np.arange(W)) / fe, 0, 1).astype(np.float32)[None, :, None]; a = a * ramp
    return (fr * (1 - a) + layer[..., :3] * a).astype(np.uint8)

def shade(fr, amt, power=1.6):
    if amt <= 0: return fr
    g = np.linspace(0, 1, H, dtype=np.float32)[:, None, None] ** power
    return (fr * (1 - amt * 0.6 * g)).astype(np.uint8)

# ---------------- 전환(변신) 효과: 전부 부드러운 이징, 번쩍임·흔들림 없음 ----------------
def _zoom(img, s):
    return cv2.warpAffine(img, np.float32([[s, 0, W / 2 * (1 - s)], [0, s, H / 2 * (1 - s)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def trans(a, b, u, style, c=None):
    e = sine_io(u); af, bf = a.astype(np.float32), b.astype(np.float32)
    if style == 'crosszoom':
        out = _zoom(a, 1 + 0.22 * e).astype(np.float32) * (1 - e) + _zoom(b, 1.14 - 0.14 * e).astype(np.float32) * e
    elif style in ('push', 'pushr'):
        cv_ = np.concatenate([a, b], 1) if style == 'push' else np.concatenate([b, a], 1)
        off = int(e * W) if style == 'push' else int((1 - e) * W); out = cv_[:, off:off + W].astype(np.float32)
        out = out * (1 - 0.25 * (1 - e) * (1 if style == 'push' else 0))
    elif style == 'pushup':
        cv_ = np.concatenate([a, b], 0); off = int(e * H); out = cv_[off:off + H].astype(np.float32)
    elif style == 'iris':
        cx, cy = c if c else (W / 2, H / 2); cx = min(max(cx, 0), W); cy = min(max(cy, 0), H)
        R = math.hypot(max(cx, W - cx), max(cy, H - cy)); r = e * (R + 40 * S); fe = 36 * S
        dist = np.hypot(xx - cx, yy - cy); m = np.clip((r - dist) / fe, 0, 1)[..., None]
        out = _zoom(a, 1 + 0.04 * e).astype(np.float32) * (1 - m) + bf * m
    elif style == 'blinds':
        n = 8; sw = W / n; m = np.zeros(W, np.float32)
        for k in range(n):
            p = min(1, max(0, (u * 1.7 - 0.7 * k / (n - 1)))); p = sine_io(p)
            x0 = int(k * sw); m[x0:int((k + 1) * sw)] = (np.arange(int((k + 1) * sw) - x0) < p * sw)
        out = af * (1 - m[None, :, None]) + bf * m[None, :, None]
    elif style == 'diag':
        fe = 160 * S; pos = e * (W + H * 0.6 + fe); m = np.clip((pos - (xx + yy * 0.6)) / fe, 0, 1)[..., None]
        out = af * (1 - m) + bf * m
    else:
        out = af * (1 - e) + bf * e
    return np.clip(out, 0, 255).astype(np.uint8)
STYLES = ['iris', 'push', 'blinds', 'crosszoom', 'diag', 'pushup', 'pushr']

# ---------------- 샷 렌더러 ----------------
MODES = ['push', 'drift_r', 'pull', 'drift_l']
GAP = 3 * S
def slide_in(panel, dx, dy, e):
    h, w = panel.shape[:2]
    return panel, int(dx * (1 - e) * w), int(dy * (1 - e) * h)

def paste_panel(fr, panel, x, y):
    h, w = panel.shape[:2]; x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 > x0 and y1 > y0: fr[y0:y1, x0:x1] = panel[y0 - y:y1 - y, x0 - x:x1 - x]

BORD = max(2, int(round(4.5 * S)))      # 흰 테두리 (얇게)
MX = sc(32)
def margins(ev):
    """사진 둘레 여백 (좌우, 위, 아래). PART 2 는 아래쪽에 시간 표시줄 자리를 더 둠"""
    return (MX, sc(17), sc(45)) if 'date' in ev else (MX, sc(20), sc(23))

def framed(img):
    return cv2.copyMakeBorder(img, BORD, BORD, BORD, BORD, cv2.BORDER_CONSTANT, value=(250, 248, 244))

def dark_bg(p, k=0.5):
    return (blur_bg(p['pid'], W, H).astype(np.float32) * k).astype(np.uint8)

def render_event(ev, lf):
    k = ev['kind']; nf = ev['nb'] * BEAT
    if k in ('black', 'chapter'): return np.zeros((H, W, 3), np.uint8), None
    mx, mt, mb = margins(ev); RW, RH = W - 2 * mx, H - mt - mb
    if k in ('full', 'title'):
        img, face = camera(ev['p'], lf, nf, ev['mode'], ev['zoom'], ev.get('cur', 'io'), RW - 2 * BORD, RH - 2 * BORD, panel=True)
        if k == 'title': img = (img.astype(np.float32) * 0.55).astype(np.uint8)
        fr = dark_bg(ev['p']); fi = framed(img); fr[mt:mt + fi.shape[0], mx:mx + fi.shape[1]] = fi
        return fr, (face[0] + mx + BORD, face[1] + mt + BORD)
    # 분할 화면: 틀 안에서 패널들이 서로 다른 방향에서 미끄러져 들어와 자리를 잡음 (각 패널에도 흰 테두리)
    cols, rows = {'split2': (2, 1), 'tri': (3, 1), 'grid4': (2, 2)}[k]
    G = sc(10); cw = (RW - (cols - 1) * G) // cols; ch = (RH - (rows - 1) * G) // rows
    fr = dark_bg(ev['ps'][0], 0.45)
    for i, p in enumerate(ev['ps']):
        r, c = divmod(i, cols); e = sine_io((lf - 4 * i) / 14.0)
        img, _ = camera(p, lf, nf, MODES[(i + ev['i']) % 4], 0.16, 'io', cw - 2 * BORD, ch - 2 * BORD, panel=True)
        if k == 'grid4': dx, dy = (-1 if c == 0 else 1), (-1 if r == 0 else 1)
        else: dx, dy = 0, (-1 if i % 2 == 0 else 1)
        ox = mx + c * (cw + G) + (int(dx * (1 - e) * W * 0.5) if k == 'grid4' else 0); oy = mt + r * (ch + G) + int(dy * (1 - e) * H)
        paste_panel(fr, framed(img), ox, oy)
    return fr, None

# ---------------- 타임라인 (전체 7분 = 700박) ----------------
EV = []; PARTS = []
def add(kind, b0, nb, **kw): EV.append(dict(kind=kind, b0=b0, nb=nb, i=len(EV), **kw)); return b0 + nb
ALBD = {a['id']: a for a in ALB}
NORMAL = [('full', 3, 1), ('split2', 3, 2), ('full', 2, 1), ('tri', 3, 3)]
FAST = [('full', 2, 1), ('split2', 2, 2), ('full', 1, 1), ('full', 1, 1), ('tri', 2, 3), ('full', 2, 1), ('grid4', 3, 4), ('full', 1, 1)]
MODE_I = 0

def alloc(total, weights, minimum=2):
    tot = sum(weights); raw = [total * w / tot for w in weights]; out = [max(minimum, int(r)) for r in raw]
    while sum(out) < total: out[max(range(len(out)), key=lambda i: raw[i] - out[i])] += 1
    while sum(out) > total: out[max(range(len(out)), key=lambda i: out[i] - raw[i])] -= 1
    return out

def album_photos(al_id, n):
    pool = sorted([p for p in P if p['album'] == al_id and p['hmax'] >= 0.05 and p['ids'] and p['pid'] not in used], key=score, reverse=True)
    picks = []
    for p in pool:
        if len(picks) >= n: break
        if any(abs(q['pid'] - p['pid']) <= 2 and set(q['ids']) & set(p['ids']) for q in picks): continue
        if any(usage.get(i, 0) >= 3 for i in p['ids']): continue
        picks.append(p); used.add(p['pid'])
        for i in p['ids']: usage[i] = usage.get(i, 0) + 1
    return picks

def block(b, al_id, end, templ):
    """앨범(하루) 하나를 b~end 박 동안 채움. 사진이 모자라면 마지막 샷을 늘리거나 베스트 컷을 다시 사용"""
    global MODE_I
    al = ALBD[al_id]; beats = end - b
    if beats <= 0: return b
    picks = album_photos(al_id, min(60, int(beats * 1.1) + 2))
    if not picks: return b
    it = 0; ti = 0; nm = al['name'].replace('_', ' '); first = len(EV)
    while b < end:
        kind, nb, need = templ[ti % len(templ)]; ti += 1
        avail = len(picks) - it
        if avail <= 0: break
        if need > avail: kind, need = 'full', 1
        rem = end - b; nb = min(nb, rem)
        if rem - nb == 1: nb = rem
        ps = picks[it:it + need]; it += need
        kw = dict(date=al['at'], name=nm)
        if kind == 'full': b = add('full', b, nb, p=ps[0], mode=MODES[MODE_I % 4], zoom=0.13 + 0.04 * (MODE_I % 3), cur='io' if MODE_I % 2 else 'out', **kw)
        else: b = add(kind, b, nb, ps=ps, **kw)
        MODE_I += 1
    while b < end:                                    # 사진 소진: 베스트 컷으로 마무리
        nb = min(4, end - b); if_ = (end - b) - nb
        if if_ == 1: nb += 1
        b = add('full', b, nb, p=picks[(MODE_I) % len(picks)], mode='pull', zoom=0.16, cur='io', date=al['at'], name=nm); MODE_I += 1
    return b

def part_blocks(b, albums, weights, total, templ):
    sizes = alloc(total, weights); end = b
    for al_id, sz in zip(albums, sizes):
        end += sz; b = block(b, al_id, end, templ)
    if b < end and EV: EV[-1]['nb'] += end - b; b = end            # 사진 없는 날의 박은 직전 샷이 이어받음
    return b

def chapter(b, n, small, title, sub, e0, e1, nb=4):
    PARTS.append([f'PART {n}', b, None, e0, e1])
    return add('chapter', b, nb, card=(small, title, sub))

def close_part(b): PARTS[-1][2] = b

# ---- PART 1: OPENING (0~36박) ----
b = 0
b = add('black', b, 1)
pl = iter(p1)
b = add('full', b, 4, p=next(pl), mode='push', zoom=0.20, cur='in')
b = add('full', b, 3, p=next(pl), mode='drift_r', zoom=0.16)
b = add('full', b, 3, p=next(pl), mode='pull', zoom=0.18)
b = add('full', b, 2, p=next(pl), mode='push', zoom=0.14, cur='out')
b = add('full', b, 2, p=next(pl), mode='drift_l', zoom=0.14)
b = add('grid4', b, 4, ps=[next(pl) for _ in range(4)])
for j in range(6): b = add('full', b, 1, p=next(pl), mode=MODES[j % 4], zoom=0.12, cur='out')
b = add('full', b, 2, p=next(pl), mode='push', zoom=0.12)
b = add('title', b, 8, p=next(pl), mode='push', zoom=0.10)
b = add('black', b, 1)
assert b == 36, b
PARTS.append(['OPENING', 0, 36, 0.3, 0.8])

# ---- PART 2: BEGINNING 1~2월 (96박) ----
b = chapter(b, 2, 'PART 2', '함께 시작한 시간', '2026. 1월 - 2월', 0.78, 0.88)
b = part_blocks(b, [1, 2, 3, 4, 5, 6, 7, 8], [1] * 8, 92, NORMAL); close_part(b)
assert b == 132, b

# ---- PART 3: MOMENTS 2월 말~6월 (150박) : 빠른 편집 ----
b = chapter(b, 3, 'PART 3', '웃음과 열정의 순간들', '2026. 2월 - 6월', 0.88, 0.97)
cur_b = b
for albs, tot in (([9, 10, 11], 40), ([12, 13, 14, 15, 16, 17, 18], 44), ([19], 24), ([20, 21, 22, 23, 24], 38)):
    ws = [math.sqrt(ALBD[a]['n']) for a in albs]
    b = part_blocks(b, albs, ws, tot, FAST)
close_part(b); assert b == 282, b

# ---- PART 4: TOGETHER 7월 말~11월 (170박) ----
b = chapter(b, 4, 'PART 4', '우리가 함께했던 시간', '2026. 7월 - 11월', 0.80, 0.92)
for albs, tot in (([25, 26, 27], 56), ([28, 29, 30, 31], 16), ([32], 10), ([33], 8), ([34], 18), ([35, 36, 37, 38, 39], 22), ([40], 10), ([41], 12), ([42], 14)):
    ws = [math.sqrt(ALBD[a]['n']) for a in albs]
    b = part_blocks(b, albs, ws, tot, NORMAL)
close_part(b); assert b == 452, b

# ---- PART 5: GROWTH (90박) : 같은 아이의 1~3월과 10~12월을 나란히 ----
b = chapter(b, 5, 'PART 5', '우리는 조금씩 성장했다', '1월의 모습, 그리고 12월의 모습', 0.40, 0.55)
early, late = {}, {}
for p in NOT47:
    if p['hmax'] < 0.12 or len(p['ids']) > 2: continue
    for i in p['ids']:
        (early if p['month'] <= 3 else late if p['month'] >= 10 else {}).setdefault(i, []).append(p)
pairs = []
for pid_ in set(early) & set(late):
    e_ = max(early[pid_], key=score); l_ = max(late[pid_], key=score)
    pairs.append((min(score(e_), score(l_)), e_, l_))
pairs.sort(key=lambda x: -x[0]); sel_pairs = []; seen_p = set()
for sc_, e_, l_ in pairs:
    if len(sel_pairs) >= 6: break
    if e_['pid'] in seen_p or l_['pid'] in seen_p: continue
    seen_p |= {e_['pid'], l_['pid']}; sel_pairs.append((e_, l_))
print('growth pairs', len(sel_pairs), file=sys.stderr)
MUST = {p['name']: p for p in P if p['album'] == 47}
pray = MUST.get('PHOTO'); selfie = MUST.get('PHOTO'); street = MUST.get('PHOTO')
g_end = b + 86
for e_, l_ in sel_pairs:
    b = add('split2', b, 7, ps=[e_, l_], labels=(f"{e_['month']}월", f"{l_['month']}월"), grow=True)
    used.add(e_['pid']); used.add(l_['pid'])
if pray: b = add('full', b, 6, p=pray, mode='push', zoom=0.12, cur='io', grow=True)
close_ups = choose(NOT47, 12, per_person=3, minh=0.18, month_cap=2)
ci = 0
while b < g_end and ci < len(close_ups):
    nb = min(5 if ci % 2 == 0 else 4, g_end - b)
    if g_end - b - nb == 1: nb += 1
    b = add('full', b, nb, p=close_ups[ci], mode=MODES[ci % 4], zoom=0.12, cur='io', grow=True); ci += 1
if b < g_end: b = add('full', b, g_end - b, p=close_ups[0] if close_ups else p1[0], mode='pull', zoom=0.14, cur='io', grow=True)
close_part(b); assert b == 542, b

# ---- PART 6: GRATITUDE (70박) ----
b = chapter(b, 6, 'PART 6', '고마웠습니다', '아이들, 선생님, 그리고 부모님께', 0.50, 0.78)
grp = choose([p for p in NOT47 if p['nf'] >= 3], 22, per_person=3, minh=0.04, key=lambda p: min(p['nf'], 6) * 0.25 + score(p) * 0.5)
import itertools
gi = itertools.cycle(grp or close_ups or p1)
b = add('full', b, 7, p=selfie or next(gi), mode='push', zoom=0.12, cur='io', say=['아이들 곁을 지켜 주신', '선생님들께'], grat=True)
for kind, nb, need in [('full', 4, 1), ('split2', 4, 2), ('full', 4, 1), ('tri', 4, 3), ('full', 4, 1), ('split2', 4, 2), ('full', 3, 1), ('full', 3, 1)]:
    ps = [next(gi) for _ in range(need)]
    b = add(kind, b, nb, **({'p': ps[0], 'mode': MODES[MODE_I % 4], 'zoom': 0.14, 'cur': 'io'} if kind == 'full' else {'ps': ps}), grat=True); MODE_I += 1
b = add('full', b, 7, p=next(gi), mode='drift_r', zoom=0.14, cur='io', say=['기도로 함께해 주신', '부모님께'], grat=True)
for kind, nb, need in [('full', 4, 1), ('split2', 3, 2), ('full', 4, 1), ('full', 3, 1)]:
    ps = [next(gi) for _ in range(need)]
    b = add(kind, b, nb, **({'p': ps[0], 'mode': MODES[MODE_I % 4], 'zoom': 0.14, 'cur': 'io'} if kind == 'full' else {'ps': ps}), grat=True); MODE_I += 1
b = add('full', b, 8, p=next(gi), mode='pull', zoom=0.16, cur='io', say=['고맙습니다'], big=True, grat=True)
close_part(b); assert b == 612, b

# ---- PART 7: ENDING (88박) ----
b = chapter(b, 7, 'PART 7', '우리의 이야기는 계속된다', '2026. 11월 - 12월', 0.80, 0.90)
MSG_B = 26 + 8
dec_total = 700 - b - MSG_B
dec_albs = [43, 44, 45, 46]
ws = [math.sqrt(ALBD[a]['n']) for a in dec_albs]
b = part_blocks(b, dec_albs, ws, dec_total, NORMAL)
fin = choose(NOT47, 3, per_person=9, minh=0.08)
for q in sorted(p1, key=score, reverse=True):          # 새 사진이 모자라면 오프닝의 베스트 컷을 다시 사용
    if len(fin) >= 3: break
    fin.append(q)
b = add('full', b, 8, p=fin[0], mode='push', zoom=0.12, cur='io', say=['함께여서 행복했습니다.'], fin=True)
b = add('full', b, 8, p=fin[1] if len(fin) > 1 else fin[0], mode='drift_l', zoom=0.12, cur='io', say=['우리의 이야기는', '여기서 끝나지 않습니다.'], fin=True)
b = add('full', b, 10, p=street or fin[-1], mode='push', zoom=0.14, cur='io', say=['2027년,', '새로운 이야기로 다시 만나요.'], fin=True)
b = add('chapter', b, 8, card=('', '잠실새내교회 유년부', '2026'), credit=True)
close_part(b); PARTS.append(['END', 0, 0, 0, 0])
assert b == 700, b

TOTAL_B = b; TOTAL_F = TOTAL_B * BEAT
LIMIT = int(os.environ.get('YB_LIMIT', '0'))            # 샘플용: 앞부분 N프레임만
if LIMIT: TOTAL_F = LIMIT; TOTAL_B = int(math.ceil(LIMIT / BEAT))
for k, ev in enumerate(EV):    # 전환 스타일/길이
    ev['style'] = STYLES[k % len(STYLES)]
    ev['tr'] = 0 if ev['kind'] in ('black',) else min(14, ev['nb'] * BEAT // 2 - 1)
    if ev['kind'] == 'full' and ev['nb'] == 1: ev['tr'] = 8; ev['style'] = ['push', 'pushr'][k % 2]
    if ev.get('grow') or ev.get('grat') or ev.get('fin'): ev['style'] = 'crosszoom' if k % 2 else 'iris'; ev['tr'] = min(24, ev['nb'] * BEAT // 2 - 1)   # 감성 구간은 천천히
EV[1]['style'] = 'iris'; EV[1]['tr'] = 20

def ev_at(f):
    for i, ev in enumerate(EV):
        if ev['b0'] * BEAT <= f < (ev['b0'] + ev['nb']) * BEAT: return i
    return len(EV) - 1

# ---------------- 시간 흐름 표시 (HUD) ----------------
MARGIN = sc(40); LINE_Y = H - sc(8); BAR_X0, BAR_X1 = MARGIN, W - MARGIN
def day_x(date):
    import datetime
    d = datetime.date.fromisoformat(date); frac = (d.timetuple().tm_yday - 1) / 365.0
    return BAR_X0 + (BAR_X1 - BAR_X0) * frac
def hud_static(month):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for m in range(1, 13):
        x = BAR_X0 + (BAR_X1 - BAR_X0) * (m - 1) / 12.0
        cur = m == month
        d.line([x, LINE_Y - sc(4 if cur else 2.5), x, LINE_Y + sc(4 if cur else 2.5)], fill=(255, 255, 255, 255 if cur else 150), width=max(1, S * (2 if cur else 1)))
        d.text((x + sc(3), LINE_Y - sc(12)), f'{m}', font=F(BOLD if cur else MED, 11 if cur else 9), fill=(255, 255, 255, 255 if cur else 150), anchor='lm')
    return np.array(im)
HUD_S = {m: hud_static(m) for m in range(1, 13)}
_DT = {}
def date_layer(date, name):
    k = (date, name)
    if k not in _DT:
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = H - sc(34)
        m, dd = int(date[5:7]), int(date[8:10])
        w1 = tracked(d, (MARGIN + sc(1), y + sc(1.5)), f'{m}월 {dd}일', F(BOLD, 18), (0, 0, 0, 120), 1 * S, 'l')
        tracked(d, (MARGIN, y), f'{m}월 {dd}일', F(BOLD, 18), (255, 255, 255, 255), 1 * S, 'l')
        tracked(d, (MARGIN + w1 + sc(12), y + sc(1)), name, F(MED, 13), (255, 255, 255, 220), 2 * S, 'l')
        _DT[k] = np.array(im)
    return _DT[k]
DATE_EVS = [(ev['b0'] * BEAT, ev['date'], ev['name']) for ev in EV if 'date' in ev]
def hud(fr, f):
    if 'date' not in EV[ev_at(f)] or not DATE_EVS: return fr
    cur = max([x for x in DATE_EVS if x[0] <= f] or [DATE_EVS[0]], key=lambda x: x[0])
    ci = DATE_EVS.index(cur); prev = DATE_EVS[ci - 1] if ci > 0 else cur
    tt = min(1, (f - cur[0]) / 16.0); e = sine_io(tt)
    px = day_x(prev[1]) + (day_x(cur[1]) - day_x(prev[1])) * e
    month = int(cur[1][5:7])
    out = put_layer(fr, HUD_S[month], 1.0)
    o = np.ascontiguousarray(out)
    cv2.line(o, (BAR_X0, LINE_Y), (BAR_X1, LINE_Y), (255, 255, 255), max(1, S), cv2.LINE_AA)        # 1년 막대(옅게)는 아래에서 덮음
    o2 = o.copy()
    cv2.line(o2, (BAR_X0, LINE_Y), (int(px), LINE_Y), (255, 214, 120), max(2, 2 * S), cv2.LINE_AA)
    cv2.circle(o2, (int(px), LINE_Y), sc(6), (255, 214, 120), -1, cv2.LINE_AA)
    out = cv2.addWeighted(o, 0.0, o2, 1.0, 0)
    # 날짜 글자: 새 날짜가 되면 위로 살짝 올라오며 나타남
    out = put_layer(out, date_layer(cur[1], cur[2]), e, dy=int((1 - e) * sc(10)))
    return out

# 월 배너 (1월, 2월)
BANNERS = []
seen_m = set()
for ev in EV:
    if 'date' in ev:
        m = int(ev['date'][5:7])
        if m not in seen_m: seen_m.add(m); BANNERS.append((ev['b0'] * BEAT, m))
MONTH_SUB = {1: '새해, 반가운 얼굴들', 2: '겨울, 새 친구들과 함께', 3: '봄, 새 학년의 시작', 4: '봄날의 예배', 5: '가정의 달, 감사의 달', 6: '여름을 기다리며',
             7: '뜨거운 여름의 시작', 8: '더워도 함께라서 좋았어', 9: '가을의 문턱에서', 10: '깊어 가는 가을', 11: '감사가 열매 맺은 가을', 12: '다시, 성탄을 기다리며'}
_BL = {}
def banner_layer(m):
    if m not in _BL:
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        f1 = F(XB, 190); f2 = F(XB, 70); f3 = F(MED, 26)
        num = str(m); wn = d.textlength(num, font=f1)
        x0 = sc(70); y0 = sc(205)
        for dx, dy, col in ((3 * S, 4 * S, (0, 0, 0, 110)), (0, 0, (255, 255, 255, 255))):
            d.text((x0 + dx, y0 + dy), num, font=f1, fill=col, anchor='lm'); d.text((x0 + wn + sc(8) + dx, y0 + sc(44) + dy), '월', font=f2, fill=col, anchor='lm')
        tracked(d, (x0 + sc(4), y0 + sc(120)), MONTH_SUB[m], f3, (255, 255, 255, 235), 3 * S, 'l')
        d.rectangle([x0 + sc(4), y0 + sc(96), x0 + sc(4) + sc(90), y0 + sc(98)], fill=(242, 179, 61, 255))
        _BL[m] = np.array(im)
    return _BL[m]
def banner(fr, f):
    for s0, m in BANNERS:
        lf = f - s0
        if 0 <= lf < 3 * BEAT + 12:
            a_in = min(1, lf / 20.0); a_out = min(1, max(0, (3 * BEAT + 12 - lf) / 12.0)); dim = min(a_in, a_out)
            fr = (fr.astype(np.float32) * (1 - 0.38 * dim)).astype(np.uint8)
            return put_layer(fr, banner_layer(m), min(1, a_out), wipe=min(1, lf / 24.0))
    return fr

# ---------------- 문구 ----------------
L_T1 = text_layer([('함께 걸어온 시간,', XB, 46, (255, 255, 255, 255), 232, 4)])
L_T2 = text_layer([('우리 안에 남은 이야기', XB, 46, (255, 255, 255, 255), 292, 4)])
L_YEAR = text_layer([('2026  ·  잠실새내교회 유년부', MED, 17, (240, 240, 240, 255), 352, 6)])
_CL = {}
def card_layers(card):
    if card not in _CL:
        sm, ti, sb = card
        _CL[card] = (text_layer([(sm, MED, 15, (190, 190, 190, 255), 222, 10)]) if sm else None,
                     text_layer([(ti, XB, 58 if len(ti) < 12 else 50, (255, 255, 255, 255), 278, 4)]),
                     text_layer([(sb, MED, 18, (242, 179, 61, 255), 336, 5)]) if sb else None)
    return _CL[card]
_SL = {}
def say_layer(txt, size, y):
    k = (txt, size, y)
    if k not in _SL: _SL[k] = text_layer([(txt, XB, size, (255, 255, 255, 255), y, 3)])
    return _SL[k]
_LL = {}
def label_layer(labels, ev):
    k = (labels, ev['i'])
    if k not in _LL:
        mx, mt, mb = margins(ev); RW, RH = W - 2 * mx, H - mt - mb; G = sc(10); cols = 2; cw = (RW - G) // cols
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = F(BOLD, 22)
        for c, t in enumerate(labels):
            cx = mx + c * (cw + G) + cw // 2; cy = mt + RH - sc(34); w = d.textlength(t, font=f) + sc(36)
            d.rounded_rectangle([cx - w / 2, cy - sc(18), cx + w / 2, cy + sc(18)], sc(18), fill=(0, 0, 0, 150))
            d.text((cx, cy), t, font=f, fill=(255, 255, 255, 255), anchor='mm')
        _LL[k] = np.array(im)
    return _LL[k]

def overlays(fr, f):
    ev = EV[ev_at(f)]; lf = f - ev['b0'] * BEAT
    if ev['kind'] == 'title':
        fr = put_layer(fr, L_T1, 1.0, wipe=min(1, lf / 30.0), dy=0)
        fr = put_layer(fr, L_T2, 1.0, wipe=min(1, max(0, (lf - 26) / 34.0)))
        ln = int(sc(120) * sine_io(max(0, (lf - 56) / 24.0)))
        if ln: fr[sc(326):sc(326) + 2 * S, W // 2 - ln // 2:W // 2 + ln // 2] = (242, 179, 61)
        fr = put_layer(fr, L_YEAR, min(1, max(0, (lf - 70) / 20.0)))
    if 'say' in ev:
        n = ev['nb'] * BEAT; a = min(1, lf / 20.0) * min(1, (n - lf) / 16.0)
        fr = (fr.astype(np.float32) * (1 - 0.34 * a)).astype(np.uint8)
        size = 78 if ev.get('big') else 44; k = len(ev['say']); y0 = 270 - (k - 1) * 31
        for j, t in enumerate(ev['say']):
            fr = put_layer(fr, say_layer(t, size, y0 + j * 62), min(1, a * 1.5), wipe=min(1, max(0, (lf - 10 - j * 26) / 30.0)))
    if 'labels' in ev:
        fr = put_layer(fr, label_layer(ev['labels'], ev), min(1, max(0, (lf - 18) / 14.0)))
    return fr

def chapter_frame(ev, lf, nf):
    fr = np.zeros((H, W, 3), np.uint8); la, lb, lc = card_layers(ev['card'])
    if la is not None: fr = put_layer(fr, la, min(1, lf / 14.0))
    fr = put_layer(fr, lb, 1.0, wipe=min(1, max(0, (lf - 6) / 30.0)))
    ln = int(sc(160) * sine_io(max(0, (lf - 22) / 24.0)))
    if ln: fr[sc(314):sc(314) + 2 * S, W // 2 - ln // 2:W // 2 + ln // 2] = (242, 179, 61)
    if lc is not None: fr = put_layer(fr, lc, min(1, max(0, (lf - 34) / 16.0)))
    a_out = min(1, max(0, (nf - lf) / 14.0))
    return (fr.astype(np.float32) * a_out).astype(np.uint8)

FACE0 = {}
def base_frame(i, lf):
    ev = EV[i]
    if ev['kind'] == 'chapter': return chapter_frame(ev, lf, ev['nb'] * BEAT), None
    return render_event(ev, lf)

def frame(f):
    i = ev_at(f); ev = EV[i]; lf = f - ev['b0'] * BEAT
    fr, face = base_frame(i, lf)
    tr = ev['tr']
    if lf < tr and i > 0:
        pv = EV[i - 1]; pf, _ = base_frame(i - 1, pv['nb'] * BEAT - 1 + lf + 1)
        if i not in FACE0: FACE0[i] = base_frame(i, 0)[1]
        c = FACE0[i]
        fr = trans(pf, fr, (lf + 1) / (tr + 1), ev['style'], c)
    # 암전(파트 끝)
    last = EV[-1]
    if ev['kind'] == 'black' and i > 0 and lf == 0: pass
    fr = grade(fr) if ev['kind'] not in ('black', 'chapter') else fr
    fr = overlays(fr, f)
    fr = banner(fr, f)
    fr = hud(fr, f)
    fo = (TOTAL_F - f) / float(BEAT)                       # 마지막 1박은 서서히 암전
    if fo < 1: fr = (fr.astype(np.float32) * max(0, fo)).astype(np.uint8)
    return fr

def energy_list():
    out = []
    for bb in range(0, TOTAL_B, 4):
        if bb < 5: e = 0.3
        elif bb < 15: e = 0.55
        elif bb < 27: e = 0.8
        elif bb < 35: e = 0.45
        elif bb < 40: e = 0.2
        else:
            e = 0.8
            for nm, p0, p1_, e0, e1 in PARTS:
                if p0 <= bb < (p1_ or 0) and nm != 'OPENING': e = e0 + (e1 - e0) * (bb - p0) / max(1, p1_ - p0)
            if bb >= 700 - 8: e = 0.2
            elif bb >= 700 - 34: e = 0.5
        out.append(round(e, 2))
    return out

def render(out):
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', os.environ.get('YB_CRF', '17' if S > 1 else '24'), '-preset', 'slow' if S > 1 else 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(TOTAL_F):
        ff.stdin.write(np.ascontiguousarray(frame(f)).tobytes())
        if f % 300 == 0: print(f'{f}/{TOTAL_F}', file=sys.stderr, flush=True)
    ff.stdin.close(); ff.wait()
    json.dump(dict(bpm=BPM, total_beats=TOTAL_B, energy=energy_list()[:(TOTAL_B + 3) // 4], cuts=[ev['b0'] for ev in EV]), open('cues2.json', 'w'))
    json.dump([dict(b0=e['b0'], nb=e['nb'], kind=e['kind'], date=e.get('date'), photos=[q['full'] for q in ([e['p']] if 'p' in e else e.get('ps', []))]) for e in EV], open('selection2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

if __name__ == '__main__':
    render(sys.argv[1] if len(sys.argv) > 1 else 'sample2_silent.mp4')
