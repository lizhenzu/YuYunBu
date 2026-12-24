# 유년부 2026 회고 — 방식 3 "시간 복도(The Year Corridor)"  (앞 60초 샘플)
#   1년이 하나의 긴 복도. 카메라가 복도를 걸어가고 사진은 멀리서 다가와 걸린다. 지나간 사진은 흐려져 왼쪽 '추억 더미'로 쌓인다.
#   하단의 얇은 52주 눈금 + 움직이는 점이 시간표. 흔들림·번쩍임 없음(모든 움직임은 pchip 이징).
#   python render3.py out_silent.mp4   (작업 폴더에서) ,  YB_SCALE=2 → 1080p
import json, math, os, random, subprocess, sys, datetime, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
from scipy.interpolate import PchipInterpolator

S = int(os.environ.get('YB_SCALE', '1'))
W, H, FPS = 960 * S, 540 * S, 30
DUR = float(os.environ.get('YB_SECONDS', '60')); TOTAL_F = int(DUR * FPS)
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts') + '/'
def sc(v): return int(round(v * S))
def F(name, size): return ImageFont.truetype(FONT + name, max(1, int(size * S)))
MED, BOLD, XB = 'Pretendard-Medium.otf', 'Pretendard-Bold.otf', 'Pretendard-ExtraBold.otf'
def jl(path):
    raw = open(path, 'rb').read()
    try: return json.loads(raw.decode('utf-8'))
    except UnicodeDecodeError: return json.loads(raw.decode('cp949'))

# ---------------- 자료 ----------------
P = jl('photos.json'); EMB = jl('emb_thumbs.json'); ALB = jl('albums.json'); ALBD = {a['id']: a for a in ALB}
for p in P: p['month'] = int(p['adate'][5:7]); p['day'] = int(p['adate'][8:10])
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
def take(albums, n, minh=0.08, key=score):
    """앨범들에서 중복 없이 n장 (같은 사진은 영상 전체에서 1번만)"""
    pool = sorted([p for p in P if p['album'] in albums and p['hmax'] >= minh and p['ids'] and p['pid'] not in used], key=key, reverse=True)
    out = []
    for p in pool:
        if len(out) >= n: break
        if any(usage.get(i, 0) >= 2 for i in p['ids']): continue
        if any(q['album'] == p['album'] and abs(q['pid'] - p['pid']) <= 3 and set(q['ids']) & set(p['ids']) for q in out): continue
        out.append(p); used.add(p['pid'])
        for i in p['ids']: usage[i] = usage.get(i, 0) + 1
    return out

# ---------------- 복도 구성 (스테이션) ----------------
SP = 1.10 * W; SPE = 0.95 * W
ST = []      # dict(kind, X, t, date, photos[], role heights, label)
def duo(ps):
    """[가운데 크게, 오른쪽 작게] — 가장 좋은 사진이 가운데"""
    ps = sorted([q for q in ps if q], key=score, reverse=True)
    return [(ps[0], 'C')] + ([(ps[1], 'R')] if len(ps) > 1 else []) if ps else []
def station(kind, t, date, label, photos=None, text=None, big=False, ev=False, layout='duo'):
    ST.append(dict(kind=kind, t=t, date=date, label=label, photos=photos or [], text=text, big=big, ev=ev, layout=layout))
def plain(ps): return [(q, 'C') for q in ps if q]
def dlabel(d, name): return f"{int(d[5:7])}월 {int(d[8:10])}일 · {name}"

# 구성 섞기: duo(지금 크게+다음 작게 대기) / two(2장 동시) / four(4장 동시)
J = [(1, 9.0, 'duo', 2), (2, 17.0, 'four', 4), (3, 25.0, 'two', 2)]
for alb, t, lay, n in J:
    a_ = ALBD[alb]; ps = take([alb], n)
    station('st', t, a_['at'], dlabel(a_['at'], '주일예배'), duo(ps) if lay == 'duo' else plain(ps), layout=lay)
station('gl', 32.0, '2026-02-01', None, text='2월')
EVP = take([9, 10, 11], 8, minh=0.10)
hero = max(EVP, key=lambda p: p['hmax']) if EVP else None
rest = [p for p in EVP if p is not hero]
EG = [('duo', [hero] + rest[0:1]), ('four', rest[1:5]), ('two', rest[5:7])]
for k, ((lay, g), t) in enumerate(zip(EG, (39.0, 47.0, 55.0))):
    g = [q for q in g if q]; d = g[0]['adate'] if g else '2026-02-28'
    station('st', t, d, dlabel(d, '겨울성경학교'), duo(g) if lay == 'duo' else plain(g), big=(k == 0), ev=True, layout=lay)
# 월 글자 위치: 연속된 스테이션 사이 간격
x = 0.0
for i, s in enumerate(ST):
    if i: x += SPE if (s['ev'] and ST[i - 1]['ev']) else SP
    s['X'] = x
print('stations', len(ST), 'photos', sum(len(s['photos']) for s in ST), file=sys.stderr)

# ---------------- 카메라(시간→복도 위치), 줌, 포커스 ----------------
def doy(d): return datetime.date.fromisoformat(d).timetuple().tm_yday
knots = [(0.0, ST[0]['X'] - 1.05 * SP), (5.0, ST[0]['X'] - 0.50 * SP)]
for s in ST:
    if s['ev'] and s['big']: knots += [(s['t'] - 1.8, s['X'] - 0.10 * SPE), (s['t'], s['X']), (s['t'] + 1.8, s['X'] + 0.10 * SPE)]
    else: knots.append((s['t'], s['X']))
knots.append((DUR + 1.5, ST[-1]['X'] + 0.35 * SP))
knots = sorted(set(knots)); CAM = PchipInterpolator([k[0] for k in knots], [k[1] for k in knots])
ZOOM = PchipInterpolator([0, 35, 40, 70], [1.0, 1.0, 1.05, 1.05])
FOCUS = PchipInterpolator([0, 35, 40, 70], [0.0, 0.0, 1.0, 1.0])
DOY = PchipInterpolator([ST[0]['X'] - 1.2 * SP] + [s['X'] for s in ST] + [ST[-1]['X'] + 0.5 * SP],
                        [1] + [doy(s['date']) for s in ST] + [doy(ST[-1]['date']) + 6])

# ---------------- 스프라이트 (흰 테두리 사진 + 그림자, 블러 3단계) ----------------
BORD = max(3, int(round(6 * S)))
@functools.lru_cache(maxsize=80)
def photo_img(pid):
    p = next(q for q in P if q['pid'] == pid)
    thim = ImageOps.exif_transpose(Image.open(p['th'])).convert('RGB')
    im = ImageOps.exif_transpose(Image.open(p['full'])).convert('RGB')
    if im.height > 900 * S: im = im.resize((int(im.width * 900 * S / im.height), 900 * S), Image.LANCZOS)
    fsc = im.height / thim.height
    if p['faces']:
        fb = np.array(p['faces'], np.float32) * fsc; cx = float((fb[:, 0].min() + fb[:, 2].max()) / 2)
    else: cx = im.width / 2
    ar = im.width / im.height; tgt = min(1.75, max(0.72, ar))
    if abs(ar - tgt) > 0.01:                    # 너무 긴 사진은 얼굴 중심으로 잘라 비율 제한
        nw = int(im.height * tgt); l = int(min(max(0, cx - nw / 2), im.width - nw)); im = im.crop((l, 0, l + nw, im.height))
    return im

TINT = np.array([1.03, 1.0, 0.95], np.float32)
def warm(arr):
    x = arr.astype(np.float32) / 255.0; x = x + 0.10 * (x - 0.5) * (1 - np.abs(2 * x - 1))
    g = x.mean(2, keepdims=True); x = g + (x - g) * 0.96
    return np.clip(x * TINT * 255, 0, 255).astype(np.uint8)

_SPR = {}
def sprite(pid, h):
    """반환: 블러 레벨별 RGBA 리스트 (0=선명 ... 3=아주 흐림)"""
    k = (pid, h)
    if k in _SPR: return _SPR[k]
    im = photo_img(pid); w = int(h * im.width / im.height)
    ph = np.array(im.resize((w, h), Image.LANCZOS)); ph = warm(ph)
    fr = cv2.copyMakeBorder(ph, BORD, BORD, BORD, BORD, cv2.BORDER_CONSTANT, value=(246, 243, 236))
    fh, fw = fr.shape[:2]; pad = sc(22)
    sh = np.zeros((fh + 2 * pad, fw + 2 * pad), np.float32); sh[pad + sc(7):pad + sc(7) + fh, pad:pad + fw] = 0.55
    sh = cv2.GaussianBlur(sh, (0, 0), sc(9))
    rgba = np.zeros((fh + 2 * pad, fw + 2 * pad, 4), np.uint8); rgba[..., 3] = (sh * 255).astype(np.uint8)
    rgba[pad:pad + fh, pad:pad + fw, :3] = fr; rgba[pad:pad + fh, pad:pad + fw, 3] = 255
    lv = [rgba]
    for sg in (1.6, 3.6, 7.0):
        b = cv2.GaussianBlur(rgba, (0, 0), sg * S); lv.append(b)
    _SPR[k] = lv
    if len(_SPR) > 70: _SPR.pop(next(iter(_SPR)))
    return lv

def text_sprite(txt, size, fn=XB, col=(255, 255, 255)):
    f = F(fn, size); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
    bb = d0.textbbox((0, 0), txt, font=f, anchor='lm'); w, h = bb[2] - bb[0] + sc(40), bb[3] - bb[1] + sc(40)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((w // 2 + sc(3), h // 2 + sc(4)), txt, font=f, fill=(0, 0, 0, 110), anchor='mm'); d.text((w // 2, h // 2), txt, font=f, fill=col + (255,), anchor='mm')
    a = np.array(im); return [a, cv2.GaussianBlur(a, (0, 0), 2 * S), cv2.GaussianBlur(a, (0, 0), 4 * S), cv2.GaussianBlur(a, (0, 0), 7 * S)]

# ---------------- 배경 ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
top = np.array([14, 22, 38], np.float32); bot = np.array([24, 38, 62], np.float32)
BG = (top + (bot - top) * (yy / H)[..., None])
glow = np.exp(-(((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - H * 0.47) / (H * 0.5)) ** 2)) * 14
BG = np.clip(BG + glow[..., None], 0, 255)
VIG = (1 - 0.32 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2)[..., None].astype(np.float32)
BG = (BG * VIG).astype(np.uint8)

def blit(fr, card, cx, cy, alpha=1.0, dark=0.0):
    h, w = card.shape[:2]; x, y = int(cx - w / 2), int(cy - h / 2)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0.002: return
    c = card[y0 - y:y1 - y, x0 - x:x1 - x]; a = c[..., 3:4].astype(np.float32) / 255.0 * alpha
    reg = fr[y0:y1, x0:x1].astype(np.float32); src = c[..., :3].astype(np.float32) * (1 - dark)
    fr[y0:y1, x0:x1] = (reg * (1 - a) + src * a).astype(np.uint8)

# ---------------- 깊이(다가옴/물러남) 매핑 ----------------
def depth_screen(dxw, focus):
    """복도 앞쪽 거리 dxw(픽셀) → (화면 x 오프셋, 깊이 d, 투명도). 중앙에서 1차 연속(속도 끊김 없음)."""
    if dxw >= 0:
        u = min(1.0, dxw / (0.62 * W)); d = 0.30 * (u ** 1.4) * (1 + 1.2 * focus)
        g = dxw / (1 + d); a = 1 - 0.50 * (u ** 1.2)
    else:
        m = -dxw; d = 0.42 * (1 - math.exp(-((m / (0.55 * W)) ** 1.5))) * (1 + 0.9 * focus)
        A = 0.42 * W; g = -A * (1 - math.exp(-m / A)); a = (1 - 0.5 * (1 - math.exp(-m / (0.6 * W)))) * min(1.0, max(0.0, 1 - (m - 1.4 * W) / (0.8 * W)))
    return g, d, a

ROLE = {'C': (0.64, 0.0), 'L': (0.34, 0.10), 'R': (0.34, 0.10)}
ROLE_X = {'C': 0.0, 'L': -0.43 * W, 'R': 0.43 * W}
HOR = 0.49

def build_items():
    """레이아웃: duo=큰 사진+작은 대기 사진 / two=같은 크기 2장 / four=2x2. 항상 화면 중앙 덩어리."""
    items = []; GAPX = sc(30); GAPY = sc(22)
    def wid(p, h): im = photo_img(p['pid']); return int(h * im.width / im.height) + 2 * BORD
    def add(si, s, p, cx, dy, h): items.append(dict(X=s['X'] + (cx - W / 2), dy=dy, spr=None, pid=p['pid'], h=int(h), tag=('ph', si), base=1.0))
    for si, s in enumerate(ST):
        if s['kind'] == 'gl':
            items.append(dict(X=s['X'], dy=0.0, spr=text_sprite(s['text'], 230), tag=('gl', si), base=1.0)); continue
        ph = [q[0] for q in s['photos']]
        if not ph: continue
        lay = s['layout'] if len(ph) >= (4 if s['layout'] == 'four' else 2) else 'duo'
        if lay == 'duo':
            hC = 0.58 * H; hS = 0.32 * H; wC = wid(ph[0], hC)
            if len(ph) > 1:
                wS = wid(ph[1], hS)
                while wC + GAPX + wS > W - 2 * MARGIN_PHOTO and hS > 0.2 * H: hS *= 0.94; wS = wid(ph[1], hS)
                left = (W - (wC + GAPX + wS)) / 2
                add(si, s, ph[0], left + wC / 2, 0.0, hC); add(si, s, ph[1], left + wC + GAPX + wS / 2, 0.12, hS)
            else: add(si, s, ph[0], W / 2, 0.0, hC)
        elif lay == 'two':
            h = 0.50 * H; ws = [wid(p, h) for p in ph[:2]]
            while sum(ws) + GAPX > W - 2 * MARGIN_PHOTO: h *= 0.95; ws = [wid(p, h) for p in ph[:2]]
            left = (W - sum(ws) - GAPX) / 2
            add(si, s, ph[0], left + ws[0] / 2, 0.0, h); add(si, s, ph[1], left + ws[0] + GAPX + ws[1] / 2, 0.0, h)
        else:   # four: 2x2
            h = 0.265 * H
            while True:
                ws = [wid(p, h) for p in ph[:4]]
                if max(ws[0] + ws[1], ws[2] + ws[3]) + GAPX <= W - 2 * MARGIN_PHOTO: break
                h *= 0.95
            for r in range(2):
                a_, b_ = ph[2 * r], ph[2 * r + 1]; wa, wb = ws[2 * r], ws[2 * r + 1]; left = (W - wa - wb - GAPX) / 2
                dy = (-0.5 if r == 0 else 0.5) * (h + GAPY) / H
                add(si, s, a_, left + wa / 2, dy, h); add(si, s, b_, left + wa + GAPX + wb / 2, dy, h)
    return items
MARGIN_PHOTO = sc(56)
ITEMS = build_items()

def far_numerals():
    out = []
    for si, s in enumerate(ST):
        if s['kind'] == 'gl': out.append((s['X'], text_sprite(s['text'], 420, XB, (255, 255, 255))[0]))
    mon = text_sprite('1월', 420, XB)[0]; out.insert(0, (ST[0]['X'] - 0.2 * SP, mon))
    return out
FAR = far_numerals()

# ---------------- 문구 / HUD ----------------
_TL = {}
def tlayer(txt, size, fn=BOLD, col=(255, 255, 255), track=0):
    k = (txt, size, fn, col, track)
    if k not in _TL:
        f = F(fn, size); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
        wd = [d0.textlength(c, font=f) for c in txt]; w = int(sum(wd) + track * S * (len(txt) - 1)) + sc(24); h = int(size * S * 1.6)
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = sc(12)
        for c, cw in zip(txt, wd):
            d.text((x + 1.5 * S, h / 2 + 2 * S), c, font=f, fill=(0, 0, 0, 120), anchor='lm'); d.text((x, h / 2), c, font=f, fill=col + (255,), anchor='lm'); x += cw + track * S
        _TL[k] = np.array(im)
    return _TL[k]

MARGIN = sc(64); LINE_Y = H - sc(30)
BAR_X0, BAR_X1 = MARGIN, W - MARGIN
C_TEXT2 = (159, 176, 201); C_NOW = (255, 211, 107); C_EV = (255, 138, 91)
def day_x(d): return BAR_X0 + (BAR_X1 - BAR_X0) * (d - 1) / 365.0
EVENTS = [('2026-02-27', '겨울성경학교', 0), ('2026-05-03', '어린이주일', 0), ('2026-07-31', '여름수련회', 0), ('2026-09-04', '금요기도회', 1), ('2026-09-27', '윷놀이', 0),
          ('2026-11-08', '감사트리', 0), ('2026-11-15', '추수감사', 1), ('2026-11-21', '드림스쿨', 2), ('2026-12-20', '성탄발표회', 0)]
MON_START = [datetime.date(2026, m, 1).timetuple().tm_yday for m in range(1, 13)] + [366]
def hud_static():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.line([BAR_X0, LINE_Y, BAR_X1, LINE_Y], fill=(255, 255, 255, 50), width=max(1, S))             # 트랙
    for wk in range(53):                                                                                # 주 눈금(작게)
        x = BAR_X0 + (BAR_X1 - BAR_X0) * wk / 52.0
        d.line([x, LINE_Y - sc(2), x, LINE_Y + sc(2)], fill=(159, 176, 201, 90), width=max(1, S))
    for m in range(12):                                                                                 # 월 경계 눈금(크게) + 월 이름(구간 중앙)
        x0, x1 = day_x(MON_START[m]), day_x(MON_START[m + 1])
        d.line([x0, LINE_Y - sc(5), x0, LINE_Y + sc(5)], fill=(200, 212, 230, 190), width=max(1, int(1.5 * S)))
        d.text(((x0 + x1) / 2, LINE_Y + sc(15)), f'{m + 1}월', font=F(MED, 12), fill=C_TEXT2 + (235,), anchor='mm')
    return np.array(im)
HUD0 = hud_static()
def layer_over(fr, layer, alpha=1.0):
    a = layer[..., 3:4].astype(np.float32) / 255.0 * alpha
    return (fr * (1 - a) + layer[..., :3] * a).astype(np.uint8)
def put_at(fr, lay, cx, cy, alpha=1.0): blit(fr, lay, cx, cy, alpha)
def put_left(fr, lay, x, cy, alpha=1.0): blit(fr, lay, x - sc(12) + lay.shape[1] / 2, cy, alpha)
BAND = np.clip(np.linspace(0, 1, sc(120))[:, None, None] ** 1.3 * 0.62, 0, 1).astype(np.float32)
def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

def hud(fr, d):
    h = BAND.shape[0]; fr[H - h:] = (fr[H - h:] * (1 - BAND) + np.array([8, 14, 26], np.float32) * BAND).astype(np.uint8)   # 하단 어두운 띠
    fr = layer_over(fr, HUD0, 1.0); px = day_x(d)
    cur_m = max(m for m in range(12) if MON_START[m] <= d) + 1
    cv2.line(fr, (BAR_X0, LINE_Y), (int(px), LINE_Y), C_NOW, max(2, 2 * S), cv2.LINE_AA)                    # 진행선
    for ds, nm, lvl in EVENTS:                                                                         # 행사 표식(마름모) + 이름
        e = doy(ds); x = int(day_x(e)); near = abs(d - e) <= 6; r = sc(6.5 if near else 4.5); y = LINE_Y - sc(12)
        cv2.fillConvexPoly(fr, np.array([[x, y - r], [x + r, y], [x, y + r], [x - r, y]], np.int32), C_EV, cv2.LINE_AA)
        put_at(fr, tlayer(nm, 11, BOLD if near else MED, C_EV), x, LINE_Y - sc(27) - sc(13) * lvl, 1.0 if near else 0.82)
    ring = fr.copy(); cv2.circle(ring, (int(px), LINE_Y), sc(9), C_NOW, max(1, S), cv2.LINE_AA); fr = cv2.addWeighted(ring, 0.45, fr, 0.55, 0)
    cv2.circle(fr, (int(px), LINE_Y), sc(4.5), C_NOW, -1, cv2.LINE_AA)
    put_at(fr, tlayer(f'{cur_m}월', 12, XB, (255, 255, 255)), (day_x(MON_START[cur_m - 1]) + day_x(MON_START[cur_m])) / 2, LINE_Y + sc(15), 1.0)
    return fr

def station_windows():
    w = []
    for i, st in enumerate(ST):
        tp = ST[i - 1]['t'] if i else st['t'] - 9.0; tn = ST[i + 1]['t'] if i + 1 < len(ST) else st['t'] + 9.0
        t_in = st['t'] - 0.56 * (st['t'] - tp); t_out = st['t'] + 0.56 * (tn - st['t']) - 1.8
        w.append((t_in, t_out))
    return w
WIN = station_windows()
STILL = os.environ.get('YB_STYLE', 'still') == 'still'     # still: 이동 없는 고정 무대 + 천천히 겹치는 디졸브 (눈 피로 최소)

def frame_still_items(fr, t):
    for si, st in enumerate(ST):
        t_in, t_out = WIN[si]; FL = 1.8
        a = smooth((t - t_in) / FL) * (1 - smooth((t - t_out) / FL))
        if a <= 0.004: continue
        prog = min(1.0, max(0.0, (t - t_in) / (t_out + FL - t_in))); z = 1 + (0.06 if st.get('big') else 0.04) * smooth(prog)
        for it in ITEMS:
            if it['tag'][1] != si: continue
            ox = (it['X'] - st['X']) * z; sx = W / 2 + ox; sy = H * HOR + it['dy'] * H * z
            lv = sprite(it['pid'], it['h']) if it.get('pid') is not None else it['spr']
            spr = lv[0]; nw, nh = max(2, int(spr.shape[1] * z)), max(2, int(spr.shape[0] * z))
            spr = cv2.resize(spr, (nw, nh), interpolation=cv2.INTER_LINEAR)
            delay = 0.35 if it.get('pid') is not None and ox > 0 else 0.0           # 오른쪽 작은 사진은 살짝 늦게
            aa = smooth((t - t_in - delay) / FL) * (1 - smooth((t - t_out) / FL))
            blit(fr, spr, sx, sy, aa * (0.95 if it['tag'][0] == 'gl' else 1.0))
    return fr

def frame(f):
    t = f / FPS; cam = float(CAM(t)); Z = float(ZOOM(t)); foc = float(FOCUS(t))
    fr = BG.copy(); intro = smooth((t - 5.5) / 2.5)           # 인트로(0~5초)는 글자만, 사진은 그 뒤에 서서히
    draw = []
    for it in ([] if STILL else ITEMS):
        g, d, a = depth_screen(it['X'] - cam, foc)
        a *= intro
        if a <= 0.01: continue
        sx = W / 2 + g * Z
        if sx < -0.6 * W or sx > 1.6 * W: continue
        draw.append((d, a, sx, it))
    draw.sort(key=lambda x: -x[0])
    for d, a, sx, it in draw:
        sc_ = Z / (1 + d); sy = H * HOR + it['dy'] * H * sc_
        lv = sprite(it['pid'], it['h']) if it.get('pid') is not None else it['spr']
        L = min(2.999, d * 3.6); i0 = int(L); w1 = L - i0
        spr = lv[i0] if w1 < 0.02 else cv2.addWeighted(lv[i0], 1 - w1, lv[i0 + 1], w1, 0)
        nw, nh = max(2, int(spr.shape[1] * sc_)), max(2, int(spr.shape[0] * sc_))
        spr = cv2.resize(spr, (nw, nh), interpolation=cv2.INTER_AREA if sc_ < 1 else cv2.INTER_LINEAR)
        if it['tag'][0] == 'gl': a = a * (0.95 if abs(it['X'] - cam) < 0.2 * W else 0.8)
        blit(fr, spr, sx, sy, a, dark=min(0.40, d * 0.7))
    if STILL: fr = frame_still_items(fr, t)
    # 캡션: 스테이션의 '날짜 · 이름' (사진 아래 중앙, 위치·크기 고정)
    for si, st in enumerate(ST):
        if not st['label']: continue
        t_in, t_out = WIN[si]; ca = smooth((t - t_in) / 1.8) * (1 - smooth((t - t_out) / 1.8)) if STILL else 0
        if not STILL: ca = (1 - smooth(abs(st['X'] - cam) / (0.46 * W))) * intro
        if ca > 0.01: put_at(fr, tlayer(st['label'], 20, BOLD, (255, 255, 255), 1.5), W / 2, H - sc(88), ca)
    # 행사 제목: 좌상단 (색은 흰색/회청색만)
    if foc > 0.01:
        put_left(fr, tlayer('겨울성경학교', 30, BOLD, (255, 255, 255), 1), MARGIN, sc(34), foc)
        put_left(fr, tlayer('2026. 2. 27 - 3. 1', 13, MED, C_TEXT2, 2), MARGIN, sc(60), foc)
    fr = hud(fr, float(DOY(cam)))
    if t < 6.5:                                               # 인트로
        a = smooth(t / 1.6) * (1 - smooth((t - 4.2) / 2.0))
        put_at(fr, tlayer('2026', 120, XB, (255, 255, 255), 4), W / 2, H * 0.43, a)
        put_at(fr, tlayer('유년부  ·  한 해의 기록', 20, MED, C_TEXT2, 4), W / 2, H * 0.43 + sc(84), a * smooth((t - 0.8) / 1.4))
    if t > DUR - 3.0:                                         # 끝: 어두운 남색으로
        k = smooth((t - (DUR - 3.0)) / 3.0); fr = (fr.astype(np.float32) * (1 - k) + np.array([14, 22, 38], np.float32) * k).astype(np.uint8)
    return fr

def render(out):
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', os.environ.get('YB_CRF', '17' if S > 1 else '22'), '-preset', 'slow' if S > 1 else 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(TOTAL_F):
        ff.stdin.write(np.ascontiguousarray(frame(f)).tobytes())
        if f % 300 == 0: print(f'{f}/{TOTAL_F}', file=sys.stderr, flush=True)
    ff.stdin.close(); ff.wait()
    bpm = 72; bars = int(DUR / (4 * 60 / bpm)) + 1
    def e(tm): return 0.3 if tm < 14 else 0.5 if tm < 34 else 0.7
    json.dump(dict(bpm=bpm, total_beats=int(DUR * bpm / 60), energy=[e(b * 4 * 60 / bpm) for b in range(bars)], cuts=[]), open('cues3.json', 'w'))
    json.dump([dict(t=s['t'], date=s['date'], photos=[q['full'] for q, _ in s['photos']]) for s in ST], open('selection3.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    allp = [q['pid'] for s in ST for q, _ in s['photos']]; print('사용 사진', len(allp), '중복', len(allp) - len(set(allp)), file=sys.stderr)

if __name__ == '__main__':
    render(sys.argv[1] if len(sys.argv) > 1 else 'm3_silent.mp4')
