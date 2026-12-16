# 김연준 선생님 군대 응원 영상 v2 (얼굴 이어 붙이기 + 박자 편집 + 입체 사진 + 군대 콘셉트)
# 사용: python3 v2.py W H FPS OUT [video|board] [crf] [preset]
import numpy as np, cv2, math, subprocess, sys, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
OUT = sys.argv[4]; MODE = sys.argv[5] if len(sys.argv) > 5 else 'video'
CRF = sys.argv[6] if len(sys.argv) > 6 else '25'; PRESET = sys.argv[7] if len(sys.argv) > 7 else 'medium'
DRAFT = W < 1920
K = W / 960
def S(x): return max(1, int(round(x * K)))
MAXSRC = 1600 if DRAFT else 4200          # 원본을 이 크기로 줄여서 사용

FJ, FG = 'fonts/Jua-Regular.ttf', 'fonts/Gaegu-Bold.ttf'
CREAM = (255, 248, 231); YEL = (255, 209, 102); CORAL = (255, 123, 107)
MINT = (108, 212, 192); NAVY = (34, 50, 90); WHITE = (255, 255, 255); RED = (214, 48, 49)
OLIVE = (85, 96, 62)
PAL = [YEL, CORAL, MINT, NAVY]
NAME = '김연준'

def mix(a, b, t): return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))
def cl(x): return max(0., min(1., x))
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def ei(x): x = cl(x); return x ** 3
def eio(x): x = cl(x); return x * x * (3 - 2 * x)
def eob(x):
    x = cl(x); c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, t): return a + (b - a) * t

_fc = {}
def fnt(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s)
    return _fc[(p, s)]
def mk(im):
    a = np.asarray(im.convert('RGBA')).astype(np.float32)
    a[..., 3] /= 255; a[..., :3] *= a[..., 3:]
    return a
_cc = {}
def cached(key, fn):
    if key not in _cc: _cc[key] = fn()
    return _cc[key]

def put(c, spr, cx, cy, sc=1., ang=0., op=1.):
    if op <= 0.003 or sc <= 0.01: return
    h, w = spr.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, sc)
    M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    pts = M @ np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float64).T
    x0 = max(0, int(math.floor(pts[0].min())) - 1); x1 = min(W, int(math.ceil(pts[0].max())) + 1)
    y0 = max(0, int(math.floor(pts[1].min())) - 1); y1 = min(H, int(math.ceil(pts[1].max())) + 1)
    if x1 <= x0 or y1 <= y0: return
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    wp = cv2.warpAffine(spr, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = wp[..., 3:4] * op
    roi = c[y0:y1, x0:x1]
    roi *= (1 - a); roi += wp[..., :3] * op

def bake(img, s, path, size, color, cx, cy, spacing=0.3, anchor='c'):
    d = ImageDraw.Draw(img); f = fnt(path, size); sp = int(size * spacing)
    bb = d.multiline_textbbox((0, 0), s, font=f, spacing=sp, align='center' if anchor == 'c' else 'left')
    x = cx - (bb[0] + bb[2]) / 2 if anchor == 'c' else cx - bb[0]
    d.multiline_text((x, cy - (bb[1] + bb[3]) / 2), s, font=f, fill=color, spacing=sp,
                     align='center' if anchor == 'c' else 'left')

def txt(s, path, size, color, stroke=0, scol=WHITE):
    def f():
        fo = fnt(path, size); d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
        sp = int(size * 0.25)
        bb = d.multiline_textbbox((0, 0), s, font=fo, stroke_width=stroke, spacing=sp, align='center')
        pad = 4 + stroke
        im = Image.new('RGBA', (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
        ImageDraw.Draw(im).multiline_text((pad - bb[0], pad - bb[1]), s, font=fo, fill=color, stroke_width=stroke,
                                          stroke_fill=scol, spacing=sp, align='center')
        return mk(im)
    return cached(('txt', s, path, size, color, stroke, scol), f)

def shadowed(card, rad=0, blur=6, a=85):
    pad = S(18); w, h = card.size
    im = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((pad + S(3), pad + S(6), pad + w + S(3), pad + h + S(6)), radius=rad, fill=(30, 20, 10, a))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(S(blur)))); im.alpha_composite(card, (pad, pad)); return im

def pill(s, bgc, fg, size, path=FJ, alpha=255):
    def f():
        fo = fnt(path, size); d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
        bb = d.textbbox((0, 0), s, font=fo); tw = bb[2] - bb[0]
        h = int(size * 1.7); w = tw + 2 * int(size * 0.75)
        im = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((2, 2, w + 2, h + 2), radius=h // 2, fill=bgc + (alpha,))
        dd.text((w / 2 + 2, h / 2 + 2), s, font=fo, fill=fg, anchor='mm')
        return mk(im)
    return cached(('pill', s, bgc, fg, size, path, alpha), f)

def rect(w, h, col, a=1.):
    return cached(('rect', w, h, col, a), lambda: mk(Image.new('RGBA', (w, h), col + (int(255 * a),))))

# ---------- 배경 ----------
_bg = Image.new('RGB', (W, H), CREAM); _d = ImageDraw.Draw(_bg); step = S(48)
for yy in range(0, H + step, step):
    for xx in range(0, W + step, step):
        ox = step // 2 if (yy // step) % 2 else 0; r = S(2.2)
        _d.ellipse((xx + ox - r, yy - r, xx + ox + r, yy + r), fill=mix(CREAM, [YEL, MINT, CORAL][(xx // step + yy // step) % 3], 0.35))
BG = np.asarray(_bg).astype(np.float32)

rng = np.random.default_rng(7)
CONF = [dict(x=rng.uniform(0, 960), y=rng.uniform(-40, 560), vy=rng.uniform(35, 85), amp=rng.uniform(6, 22),
             fr=rng.uniform(0.6, 1.6), rot=rng.uniform(-200, 200), col=PAL[i % 3] if i % 7 else NAVY,
             w=rng.uniform(6, 11), h=rng.uniform(3, 6)) for i in range(46)]
def confetti(c, t, op=1.):
    for p in CONF:
        y = (p['y'] + p['vy'] * t) % 600 - 30; x = p['x'] + p['amp'] * math.sin(p['fr'] * t + p['x'])
        put(c, rect(S(p['w']), S(p['h']), p['col']), x * K, y * K, 1, p['rot'] * t, 0.85 * op)

# ---------- 사진 ----------
FOUND = {r['no']: r for r in json.load(open('keep.json'))}
_g = json.load(open('group.json'))
for _i in (1, 2, 3):
    FOUND[100 + _i] = dict(no=100 + _i, f=f'g{_i}.jpg', album='단체 사진', at='', name='', box=_g[str(_i)]['box'],
                           W=_g[str(_i)]['W'], H=_g[str(_i)]['H'], cls='ok', sim=_g[str(_i)]['sim'])
def label_of(r):
    if r['album'] == '단체 사진': return '유년부 선생님들'
    d = r['at'][:10].replace('-', '.')
    if '성경학교' in r['album']: return f'{d}  겨울성경학교'
    if '추수' in r['album']: return f'{d}  추수감사주일'
    return f'{d}  주일 예배'

def photo(no):
    """(float32 RGB 이미지, 얼굴 박스) - 원본을 MAXSRC로 줄여 캐시"""
    def f():
        r = FOUND[no]; im = cv2.imread('orig/' + r['f'])
        s = min(1., MAXSRC / max(im.shape[:2]))
        if s < 1: im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32)
        sx = im.shape[1] / r['W']
        return im, [v * sx for v in r['box']]
    return cached(('ph', no), f)

def view(img, cx, cy, s, ang=0.):
    """원본 좌표 (cx,cy)가 화면 중앙에 오도록, 배율 s(화면px/원본px)로 렌더."""
    M = cv2.getRotationMatrix2D((cx, cy), ang, s); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR if s > 0.6 else cv2.INTER_AREA,
                          borderMode=cv2.BORDER_REFLECT)

def soft_bg(no):
    def f():
        img, _ = photo(no); s = max(W / img.shape[1], H / img.shape[0]) * 1.1
        b = cv2.resize(img, (int(img.shape[1] * s) + 1, int(img.shape[0] * s) + 1), interpolation=cv2.INTER_AREA)
        y0, x0 = (b.shape[0] - H) // 2, (b.shape[1] - W) // 2
        return cv2.GaussianBlur(b[y0:y0 + H, x0:x0 + W], (0, 0), S(22)) * 0.6
    return cached(('soft', no), f)

def viewf(no, img, cx, cy, s, ang=0.):
    """가장자리 밖은 흐린 배경으로 채움(거울 반사 방지)."""
    M = cv2.getRotationMatrix2D((cx, cy), ang, s); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    fl = cv2.INTER_LINEAR if s > 0.6 else cv2.INTER_AREA
    fr = cv2.warpAffine(img, M, (W, H), flags=fl, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    m = cv2.warpAffine(np.ones(img.shape[:2], np.float32), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if m.min() > 0.999: return fr
    m = m[..., None]; return fr + soft_bg(no) * (1 - m)

FACE_H = 0.30            # 얼굴 이어 붙이기 기준: 얼굴 높이 = 화면의 30%
MAX_UP = 1.8 * W / 960   # 최대 확대(화면px/원본px), 저해상 원본 기준
def views(no):
    img, b = photo(no); h, w = img.shape[:2]
    fx, fy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; fh = b[3] - b[1]
    s_cover = max(W / w, H / h)
    r = w / FOUND[no]['W']                       # 줄인 비율
    s_face = max(s_cover, min(FACE_H * H / fh, (1.3 * W / 1920) / r))
    return img, (fx, fy), s_cover, s_face

def clampc(img, cx, cy, s):
    h, w = img.shape[:2]; hw, hh = W / (2 * s), H / (2 * s)
    cx = min(max(cx, hw), w - hw) if w > 2 * hw else w / 2
    cy = min(max(cy, hh), h - hh) if h > 2 * hh else h / 2
    return cx, cy

def face_state(no, p):
    """p=0: 얼굴 클로즈업(얼굴 중앙), p=1: 전체(커버)."""
    img, (fx, fy), sc, sf = views(no)
    s = math.exp(lerp(math.log(sf), math.log(sc * 1.04), p))
    ccx, ccy = clampc(img, fx, fy, sc * 1.04)
    cx, cy = lerp(fx, ccx, eio(p)), lerp(fy, ccy, eio(p))
    if p > 0: cx, cy = clampc(img, cx, cy, s)
    return img, cx, cy, s

def cross(d, x, y, h, col):
    w = max(2, int(h * 0.26)); d.rounded_rectangle((x - w / 2, y - h / 2, x + w / 2, y + h / 2), radius=1, fill=col)
    d.rounded_rectangle((x - h * 0.3, y - h * 0.22, x + h * 0.3, y - h * 0.22 + w), radius=1, fill=col)

def badge():
    def f():
        fo = fnt(FJ, S(17)); st = '잠실새내교회 유년부'
        tw = ImageDraw.Draw(Image.new('RGBA', (1, 1))).textbbox((0, 0), st, font=fo)[2]
        h = S(34); w = tw + S(48); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=NAVY + (205,))
        cross(d, S(17), h / 2, S(16), YEL); d.text((S(30), h / 2), st, font=fo, fill=WHITE, anchor='lm'); return mk(im)
    return cached('badge', f)

# ---------- 섹션: 오프닝 (입영 통지서) ----------
def notice_card():
    def f():
        w, h = S(560), S(400); im = Image.new('RGBA', (w, h), (252, 249, 240, 255)); d = ImageDraw.Draw(im)
        d.rectangle((S(10), S(10), w - S(10), h - S(10)), outline=NAVY + (255,), width=S(3))
        d.rectangle((S(16), S(16), w - S(16), h - S(16)), outline=NAVY + (120,), width=S(1))
        bake(im, '입 영 통 지 서', FJ, S(44), NAVY, w / 2, S(64))
        d.line((S(60), S(104), w - S(60), S(104)), fill=NAVY + (180,), width=S(2))
        rows = [('성    명', f'{NAME} 선생님'), ('소    속', '유년부 교사'), ('입 영 일', '2026년 12월 21일'), ('임    무', '건강하게 다녀오기!')]
        for i, (a, b) in enumerate(rows):
            y = S(150) + i * S(54)
            bake(im, a, FJ, S(26), mix(NAVY, WHITE, 0.25), S(70), y, anchor='l')
            bake(im, b, FG, S(34), NAVY, S(220), y, anchor='l')
            d.line((S(210), y + S(22), w - S(60), y + S(22)), fill=NAVY + (60,), width=max(1, S(1.5)))
        return mk(shadowed(im, S(4)))
    return cached('notice', f)

def stamp():
    def f():
        SS = 3; r = S(70); im = Image.new('RGBA', (2 * r * SS + 8, 2 * r * SS + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        c0 = r * SS + 4
        d.ellipse((4, 4, 4 + 2 * r * SS, 4 + 2 * r * SS), outline=RED + (235,), width=S(7) * SS)
        d.ellipse((4 + S(13) * SS, 4 + S(13) * SS, 4 + 2 * r * SS - S(13) * SS, 4 + 2 * r * SS - S(13) * SS), outline=RED + (200,), width=S(2) * SS)
        d.text((c0, c0 - S(4) * SS), '응원', font=fnt(FJ, S(40) * SS), fill=RED + (235,), anchor='mm')
        d.text((c0, c0 + S(32) * SS), '유년부', font=fnt(FJ, S(15) * SS), fill=RED + (220,), anchor='mm')
        im = im.resize((2 * r + 3, 2 * r + 3), Image.LANCZOS)
        a = np.asarray(im).copy(); n = np.random.default_rng(3).random(a.shape[:2]) > 0.12   # 도장 질감
        a[..., 3] = (a[..., 3] * n).astype(np.uint8); return mk(Image.fromarray(a))
    return cached('stamp', f)

def s_open(c, t, d):
    shake = 0
    if 2.6 <= t < 3.0: shake = math.sin(t * 90) * S(6) * (1 - (t - 2.6) / 0.4)
    out = ei((t - 4.6) / 0.6)
    p = eo(t / 0.7)
    cx, cy = W / 2 + shake, S(270) + (1 - p) * S(420) - out * S(600)
    put(c, notice_card(), cx, cy, 1, -2 + 2 * (1 - p), 1)
    ps = (t - 2.4) / 0.22
    if ps > 0: put(c, stamp(), cx + S(185), cy + S(110) - out * 0, 2.2 - 1.2 * eo(ps), -14, cl(ps * 2))
    # 타이틀 (A안: 작전명 제목 카드)
    q = t - 5.0
    if q > 0:
        confetti(c, q, cl(q / 0.5))
        p = eo(q / 0.5); put(c, pill('잠실새내교회 유년부 응원 영상', MINT, NAVY, S(24)), W / 2, S(120) + S(14) * (1 - p), 1, 0, p)
        p = eo((q - 0.3) / 0.5); put(c, txt('작전명:', FJ, S(48), CORAL), W / 2, S(190) + S(14) * (1 - p), 1, 0, p)
        p = (q - 0.55) / 0.6
        put(c, txt(f'{NAME} 임무 완수', FJ, S(92), NAVY, S(5), WHITE), W / 2, S(285), 0.55 + 0.45 * eob(p), 0, cl(p * 3))
        p = eo((q - 1.2) / 0.4); put(c, rect(S(430), S(8), YEL), W / 2, S(345), p, -1.5, p)
        p = eo((q - 1.5) / 0.5); put(c, txt('군대 잘 다녀오세요!', FG, S(40), CORAL), W / 2, S(400) + S(12) * (1 - p), 1, 0, p)
        ps = (q - 2.0) / 0.25
        if ps > 0: put(c, stamp(), S(810), S(150), 2.2 - 1.2 * eo(ps), -14, cl(ps * 2) * 0.95)

# ---------- 섹션: 얼굴 이어 붙이기 몽타주 ----------
SEG = 3.9; XF = 0.55
def montage_dur(nos): return len(nos) * SEG + XF
def montage_frame(no, lt, last_out):
    """한 장의 사진: 얼굴 → 전체 → (끝) 얼굴."""
    if lt < 1.3: p = eio((lt - 0.15) / 1.15)
    elif lt < SEG - 0.9: p = 1.0
    else: p = 1 - eio((lt - (SEG - 0.9)) / 0.9) if last_out else 1.0
    img, cx, cy, s = face_state(no, p)
    if p >= 1:  # 천천히 흐르는 켄번스
        k = (lt - 1.3) / (SEG - 2.2)
        s *= 1 + 0.03 * k
        cx, cy = clampc(img, cx + S(8) / s * k, cy, s)
    return viewf(no, img, cx, cy, s)

def caption(c, no, lt, dur=SEG):
    op = cl((lt - 1.2) / 0.4) * (1 - cl((lt - (dur - 0.8)) / 0.3))
    if op <= 0: return
    sp = pill(label_of(FOUND[no]), NAVY, WHITE, S(20), FG, 200)
    put(c, sp, W - S(40) - sp.shape[1] / 2, H - S(42), 1, 0, op)

def ring(r, col, wd):
    def f():
        SS = 3; im = Image.new('RGBA', (2 * r * SS + 6, 2 * r * SS + 6), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse((3, 3, 3 + 2 * r * SS, 3 + 2 * r * SS), outline=col + (255,), width=wd * SS)
        return mk(im.resize((2 * r + 2, 2 * r + 2), Image.LANCZOS))
    return cached(('ring', r, col, wd), f)

def framed_bg(no):
    return cached(('fbg', no), lambda: soft_bg(no) / 0.6 * 0.5 + np.array(CREAM, np.float32) * 0.5)

def is_framed(no, idx):
    """세로 사진은 짝수 번째, 가로 사진은 홀수 번째를 액자로 -> 화면 가득/액자가 번갈아 나옴."""
    r = FOUND[no]; portrait = r['W'] < r['H']
    return (idx % 2 == 0) == portrait

def card_rgba(no, pw, ph, e, s, cx, cy, label=None, lab_op=1.):
    """사진 영역 pw x ph, 테두리(e=0이면 없음)가 있는 폴라로이드 + 그림자. 사진 중심 (cx,cy), 배율 s."""
    img, _ = photo(no)
    if s < 0.5:
        g = max(s * 2, 0.25); img = cv2.resize(img, None, fx=g, fy=g, interpolation=cv2.INTER_AREA); cx, cy, s = cx * g, cy * g, s / g
    pwi, phi = max(2, int(round(pw))), max(2, int(round(ph)))
    M = np.float32([[s, 0, pwi / 2 - s * cx], [0, s, phi / 2 - s * cy]])
    pimg = cv2.warpAffine(img, M, (pwi, phi), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    m = int(round(S(12) * e)); bt = int(round(S(46) * e)); Wc, Hc = pwi + 2 * m, phi + m + bt
    card = np.empty((Hc, Wc, 4), np.float32); card[..., :3] = 255; card[..., 3] = 1
    card[m:m + phi, m:m + pwi, :3] = pimg
    if label and lab_op > 0 and bt > 0:
        t = txt(label, FG, S(26), NAVY); th, tw = t.shape[:2]
        if tw < Wc - 4:
            x0 = (Wc - tw) // 2; y0 = phi + m + (bt - th) // 2
            if 0 <= y0 and y0 + th <= Hc:
                roi = card[y0:y0 + th, x0:x0 + tw]
                roi[..., :3] = roi[..., :3] * (1 - t[..., 3:4] * lab_op) + t[..., :3] * lab_op
    pad = S(14); out = np.zeros((Hc + 2 * pad, Wc + 2 * pad, 4), np.float32)
    a = np.zeros(out.shape[:2], np.float32); a[pad + S(5):pad + S(5) + Hc, pad + S(3):pad + S(3) + Wc] = 0.45 * e
    a = cv2.GaussianBlur(a, (0, 0), S(6)); out[..., 3] = a; out[..., :3] = np.array([30, 20, 10], np.float32) * a[..., None]
    out[pad:pad + Hc, pad:pad + Wc] = card
    return out, pad, Hc, Wc, m

def framed_frame(no, lt, tilt, label=True):
    """얼굴 클로즈업(화면 가득) -> 사진이 작아지며 액자로 변신 -> 다시 얼굴로 확대."""
    if lt < 1.3: e = eio((lt - 0.15) / 1.15)
    elif lt < SEG - 0.9: e = 1.0
    else: e = 1 - eio((lt - (SEG - 0.9)) / 0.9)
    img, (fx, fy), sc, sf = views(no); h, w = img.shape[:2]
    k = min(W * 0.64 / w, H * 0.70 / h)
    pw, ph = lerp(W, w * k, e), lerp(H, h * k, e)
    s = math.exp(lerp(math.log(sf), math.log(max(pw / w, ph / h)), e))
    cx, cy = lerp(fx, w / 2, e), lerp(fy, h / 2, e)
    if e > 0:
        hw, hh = pw / (2 * s), ph / (2 * s)
        cx = min(max(cx, hw), w - hw) if w > 2 * hw else w / 2
        cy = min(max(cy, hh), h - hh) if h > 2 * hh else h / 2
    out, pad, Hc, Wc, m = card_rgba(no, pw, ph, e, s, cx, cy, label_of(FOUND[no]), cl((e - 0.8) / 0.2))
    c = framed_bg(no).copy()
    drift = 0.025 * cl((lt - 1.3) / (SEG - 2.2)) if e >= 1 else 0
    put(c, out, W / 2, H / 2 - S(10) * e, 1 + drift, tilt * e, 1.)
    return c

def s_montage(c, t, d, nos, title=None):
    i = min(int(t // SEG), len(nos) - 1); lt = t - i * SEG
    def mf(j, l):
        return framed_frame(nos[j], l, [-3, 3][j % 2]) if is_framed(nos[j], j) else montage_frame(nos[j], l, True)
    fr = mf(i, lt)
    if i + 1 < len(nos) and lt > SEG - XF:
        a = eio((lt - (SEG - XF)) / XF); fr = fr * (1 - a) + mf(i + 1, lt - SEG) * a
    c[:] = fr
    if not is_framed(nos[i], i): caption(c, nos[i], lt)
    if title and t < 2.4:
        op = eo(t / 0.4) * (1 - cl((t - 1.9) / 0.5))
        put(c, pill(title, YEL, NAVY, S(30)), W / 2, S(60), 1, 0, op)

# ---------- 섹션: 입체 사진 (패럴랙스) ----------
def px_layers(no):
    def f():
        bg = cv2.cvtColor(cv2.imread(f'px_{no}_bg.jpg'), cv2.COLOR_BGR2RGB).astype(np.float32)
        fg = np.asarray(Image.open(f'px_{no}_fg.png')).astype(np.float32)
        fg[..., 3] /= 255; fg[..., :3] *= fg[..., 3:]
        return bg, fg
    return cached(('px', no), f)

def s_parallax(c, t, d, nos):
    seg = d / len(nos); i = min(int(t // seg), len(nos) - 1); lt = t - i * seg
    no = nos[i]; bg, fg = px_layers(no); h, w = bg.shape[:2]
    _, b = photo(no); sx = w / photo(no)[0].shape[1]
    fx, fy = (b[0] + b[2]) / 2 * sx, (b[1] + b[3]) / 2 * sx
    q = eio(lt / seg); s0 = max(W / w, H / h)
    dirx = 1 if i % 2 == 0 else -1
    sb = s0 * (1.08 + 0.04 * q); sf = s0 * (1.10 + 0.10 * q)      # 층 사이 확대 차이를 절반으로
    cx, cy = lerp(w / 2, fx, 0.35), lerp(h / 2, fy, 0.25)
    bx = cx + dirx * (q - 0.5) * S(15) / sb; fx2 = cx + dirx * (q - 0.5) * S(55) / sf      # 이동 거리를 절반으로
    c[:] = view(bg, bx, cy, sb)
    M = cv2.getRotationMatrix2D((fx2, cy), 0, sf); M[0, 2] += W / 2 - fx2; M[1, 2] += H / 2 - cy
    wp = cv2.warpAffine(fg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    c *= (1 - wp[..., 3:4]); c += wp[..., :3]
    # 장 사이 플래시 전환
    if i > 0 and lt < 0.25: c += (255 - c) * (1 - lt / 0.25) * 0.8
    if lt > 0.6:
        op = cl((lt - 0.6) / 0.4) * (1 - cl((lt - (seg - 0.6)) / 0.4))
        put(c, pill('그날의 주인공 ★', YEL, NAVY, S(24)), W - S(150), S(56), 1, 4, op)
    caption(c, no, lt, seg)

# ---------- 섹션: 박자 편집 ----------
BPM = 120; BEAT = 60 / BPM
WORDS = ['웃고', '뛰고', '기도하고', '함께했던', '우리 선생님']
def s_beats(c, t, d, nos):
    i = min(int(t // BEAT), len(nos) * 2 - 1); lt = t - i * BEAT; no = nos[(i // 2) % len(nos)]
    img, (fx, fy), sc, sf = views(no)
    if i % 2 == 0:   # 전체 → 펀치 인
        s = sc * (1.18 - 0.14 * eo(lt / BEAT)); cx, cy = clampc(img, fx, fy, s)
    else:            # 얼굴 쪽 펀치
        s = lerp(sc * 1.25, min(sf, sc * 2.2), eo(lt / BEAT * 1.4)); cx, cy = clampc(img, fx, fy, s)
    sh = (math.sin(t * 70) * S(5) * (1 - cl(lt / 0.18)))
    c[:] = viewf(no, img, cx + sh / s, cy, s, ang=(1 - cl(lt / 0.2)) * (2 if i % 2 else -2))
    if lt < 0.09: c += (255 - c) * (1 - lt / 0.09) * 0.7
    c *= 0.82
    w = WORDS[(i // 2) % len(WORDS)]
    fys = (fy - cy) * s + H / 2
    wy = H * 0.76 if fys < H * 0.5 else H * 0.24
    put(c, txt(w, FJ, S(96), WHITE, S(6), NAVY), W / 2, wy, 1.25 - 0.25 * eo(lt / 0.2) if i % 2 == 0 else 1.0, 0, 1)
    put(c, pill('함께한 2026', CORAL, WHITE, S(20)), S(110), S(40), 1, 0, 0.95)


# ---------- 섹션: 단체 사진 (선생님 표시) ----------
GR = [101, 102, 103]
def group_card(no):
    def f():
        img, b = photo(no); h, w = img.shape[:2]; k = min(W * 0.72 / w, H * 0.74 / h)
        out, pad, Hc, Wc, m = card_rgba(no, w * k, h * k, 1.0, k, w / 2, h / 2, '유년부 선생님들')
        return out, pad, Hc, Wc, m, k, b
    return cached(('gc', no), f)

def s_group(c, t, d):
    seg = d / 3; i = min(int(t // seg), 2); lt = t - i * seg; no = GR[i]
    out, pad, Hc, Wc, m, k, b = group_card(no)
    c[:] = framed_bg(no)
    if i == 2 and lt > 0.4: confetti(c, lt - 0.4, cl((lt - 0.4) / 0.5))
    sc = 0.78 + 0.22 * eob(lt / 0.5) + 0.05 * lt / seg; ang = [-2.0, 2.0, -1.5][i] * (1 - 0.5 * eo(lt / 0.5))
    cx, cy = W / 2, H / 2 - S(10)
    put(c, out, cx, cy, sc, ang, cl(lt / 0.2))
    fx, fy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    dx = pad + m + fx * k - (Wc + 2 * pad) / 2; dy = pad + m + fy * k - (Hc + 2 * pad) / 2
    a = math.radians(ang); px = cx + (dx * math.cos(a) + dy * math.sin(a)) * sc; py = cy + (-dx * math.sin(a) + dy * math.cos(a)) * sc
    r = int(max(b[2] - b[0], b[3] - b[1]) * k * sc * 0.95) + S(4)
    q = (lt - (0.9 if i == 0 else 0.5)) / 0.5
    if q > 0:
        pu = (lt * 1.4) % 1.0
        put(c, ring(r, CORAL, S(3)), px, py, 0.4 + 0.6 * eob(q), 0, cl(q * 3))
        put(c, ring(r, CORAL, S(2)), px, py, 1 + 0.5 * pu, 0, 0.6 * (1 - pu) * cl(q * 3))
        lab = pill('김연준 선생님', CORAL, WHITE, S(20))
        put(c, lab, px, max(S(28), py - r - S(24)), eob(q - 0.25), 0, cl((q - 0.25) * 3))
    if lt < 0.15: c += (255 - c) * (1 - lt / 0.15) * 0.75
    if i == 0 and lt < 2.4:
        put(c, pill('이 사람, 우리 김연준 선생님!', YEL, NAVY, S(26)), W / 2, S(46), 1, 0, eo(lt / 0.4) * (1 - cl((lt - 1.9) / 0.5)) if lt > 1.0 else 0)


# ---------- 섹션: 변신 v14 (사복 -> 카모 전환 -> 긴 머리 -> 짧은 머리 -> 모자 낙하 -> 구름 시차) ----------
REAL = 24                       # 사복 사진 번호 (정면, 몽타주 2에도 나옴)
PH = int(H * 0.80); PW = int(PH * 880 / 1168); BD = S(11); G = PW / 880.
OX, OY = int(round(W / 2 - PW / 2)), int(round(H / 2 - PH / 2))
def _pil(k): return Image.open(f'orig/h{k}.png').convert('RGB')
def base_arr(k):                # k=1 긴 머리, 2 짧은 머리, 3 모자
    return cached(('ba', k), lambda: np.asarray(_pil(k).resize((PW, PH), Image.LANCZOS)).astype(np.float32))
def real_inner(z):
    img, bx = photo(REAL); fcx, fcy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2; sc = 280 / (bx[3] - bx[1]) * G * z
    M = np.float32([[sc, 0, PW * 0.477 - sc * fcx], [0, sc, PH * 0.287 - sc * fcy]])
    return cv2.warpAffine(img, M, (PW, PH), flags=cv2.INTER_AREA if sc < 0.6 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def zoom_arr(a, z):
    M = cv2.getRotationMatrix2D((PW / 2, PH * 0.3), 0, z); return cv2.warpAffine(a, M, (PW, PH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def blank_card():
    def f():
        card = Image.new('RGBA', (PW + 2 * BD, PH + 2 * BD), WHITE + (255,)); return mk(shadowed(card, 0, 8, 100))
    return cached('blank', f)
def bgk(k):
    def f():
        img = real_inner(1.0) if k == 0 else base_arr(k)
        s = max(W / img.shape[1], H / img.shape[0]); sz = (max(W, int(math.ceil(img.shape[1] * s))), max(H, int(math.ceil(img.shape[0] * s))))
        b_ = cv2.resize(img, sz, interpolation=cv2.INTER_AREA); y0, x0 = (b_.shape[0] - H) // 2, (b_.shape[1] - W) // 2
        b_ = cv2.GaussianBlur(b_[y0:y0 + H, x0:x0 + W], (0, 0), S(14)); return b_ * 0.45 + np.array(CREAM, np.float32) * 0.55
    return cached(('bgk', k), f)
def px14(k):
    def f():
        fg = np.asarray(Image.open(f'px_h{k}_fg.png')).astype(np.float32); fg[..., 3] /= 255; fg[..., :3] *= fg[..., 3:]
        bg = np.asarray(Image.open(f'px_h{k}_bg.png').convert('RGB')).astype(np.float32); return bg, fg
    return cached(('px14', k), f)
def px_inner(k, q):
    bg, fg = px14(k); s0 = PW / 1760.; fx, fy = 0.48 * 1760, 0.30 * 2336
    sb = s0 * (1 + 0.025 * q); sf = s0 * (1 + 0.075 * q)
    Mb = np.float32([[sb, 0, s0 * 880 - sb * 880 + q * 0.018 * PW], [0, sb, s0 * 1168 - sb * 1168]])
    Mf = np.float32([[sf, 0, s0 * fx - sf * fx], [0, sf, s0 * fy - sf * fy]])
    ob = cv2.warpAffine(bg, Mb, (PW, PH), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
    of = cv2.warpAffine(fg, Mf, (PW, PH), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return ob * (1 - of[..., 3:4]) + of[..., :3], sf / s0, s0 * fx - sf * fx, s0 * fy - sf * fy
def frame14(k, t, dx=0, dy=0, inner=None):
    c = bgk(k).copy(); put(c, blank_card(), W / 2 + dx, H / 2 + dy, 1)
    if inner is None:
        inner = real_inner(1 + 0.05 * cl(t / 2.6)) if k == 0 else zoom_arr(base_arr(k), 1.03 - 0.03 * cl(t / 2.0)) if k == 1 else base_arr(k)
    x0, y0 = OX + int(dx), OY + int(dy); c[y0:y0 + PH, x0:x0 + PW] = inner
    return c
_cr = np.random.default_rng(11)
CAMO = np.array([(74, 84, 52), (122, 104, 72), (58, 60, 44), (150, 132, 98), (42, 46, 34), (96, 98, 62)], np.float32)
CC = 16; CBS = (PW + 2 * BD) / CC; CR = int(math.ceil((PH + 2 * BD) / CBS))
_rr = _cr.random((CR, CC)); CT = (0.65 * _rr + 0.35 * (np.add.outer(np.arange(CR) / CR, np.arange(CC) / CC) / 2)) * 0.55
CCOL = CAMO[_cr.integers(0, len(CAMO), (CR, CC))]
def camo_trans(A, B, p):
    out = A * (1 - p) + B * p
    cw, ch = PW + 2 * BD, PH + 2 * BD; x0, y0 = int(round(W / 2 - cw / 2)), int(round(H / 2 - ch / 2))
    def up(m, ch3=False):
        r = cv2.resize(m.astype(np.float32), (CC * 8, CR * 8), interpolation=cv2.INTER_NEAREST)
        r = cv2.resize(r, (cw, ch), interpolation=cv2.INTER_NEAREST); return r[..., None] if not ch3 else r
    mA = up(p < CT); mC = up((p >= CT) & (p < CT + 0.45)); mB = 1 - mA - mC
    col = cv2.resize(CCOL, (cw, ch), interpolation=cv2.INTER_NEAREST)
    y1, x1 = min(H, y0 + ch), min(W, x0 + cw)
    sl = (slice(y0, y1), slice(x0, x1)); m = (slice(0, y1 - y0), slice(0, x1 - x0))
    out[sl] = A[sl] * mA[m] + col[m] * mC[m] + B[sl] * mB[m]
    return out
_hr = np.random.default_rng(7)
HAIR = [(_hr.uniform(0.30, 0.70), _hr.uniform(0, 0.5), _hr.uniform(-60, 60), _hr.uniform(2, 5)) for _ in range(46)]
def cap_spr():
    def f():
        a = np.asarray(Image.open('cap_full.png')).astype(np.float32); ys, xs = (a[..., 3] > 10).nonzero()
        x0, x1, y0, y1 = max(0, xs.min() - 4), min(880, xs.max() + 5), max(0, ys.min() - 4), min(1168, ys.max() + 5)
        im = Image.fromarray(a[y0:y1, x0:x1].astype(np.uint8), 'RGBA'); return mk(im), ((x0 + x1) / 2, (y0 + y1) / 2)
    return cached('cap', f)
T_RE, C0, C1 = 2.6, 2.6, 3.9; W1, W2 = 5.9, 6.8; D0, LAND = 8.6, 9.3
def s_morph(c, t, d):
    sh = 0.0
    if W1 - 0.2 < t < W2 + 0.1: sh = S(7) * math.sin(t * 70) * (1 - abs(t - (W1 + W2) / 2) / 0.7)
    q = cl((t - D0) / (d - D0))
    if t < C0: c[:] = frame14(0, t)
    elif t < C1: c[:] = camo_trans(frame14(0, C0), frame14(1, 0), eio((t - C0) / (C1 - C0)))
    elif t < W1: c[:] = frame14(1, t - C1, sh)
    elif t < W2:
        c[:] = frame14(1, t - C1, sh)
        y = int(H * eio((t - W1) / (W2 - W1)))
        if y > 0: c[:y] = frame14(2, 0, sh)[:y]
        yy = max(0, min(H - 1, y)); c[max(0, yy - S(3)):yy + S(3)] = (255, 255, 255)
        for (x, y0, vx, g) in HAIR:
            p = t - W1 - y0 * (W2 - W1)
            if p < 0: continue
            put(c, rect(S(5), S(9), (28, 22, 22)), W / 2 + (x - 0.5) * W * 0.5 + vx * p * K, H * 0.16 + S(300) * p * p * g / 3, 1, 200 * p, cl(1 - p / 1.1))
    elif t < D0: c[:] = frame14(2, t - W2)
    else:
        landed = t >= LAND; k = 3 if landed else 2
        inner, zf, tx, ty = px_inner(k, q)
        c[:] = frame14(k, 0, 0, 0, inner)
        spr, (xc, yc) = cap_spr()
        if not landed:
            u = (t - D0) / (LAND - D0); fall = 1 - u * u
            cx = OX + zf * G * (xc - 0.48 * 880) + G * 0.48 * 880; cy = OY + zf * G * (yc - 0.30 * 1168) + G * 0.30 * 1168
            put(c, spr, cx, cy - fall * H * 0.95, G * zf, -35 * fall, 1)
        else:
            lt = t - LAND
            if lt < 0.9: c += (255 - c) * 0.6 * (1 - cl(lt / 0.25))
            if lt < 1.4:
                put(c, txt('착!', FJ, S(70), RED, 5, WHITE), W / 2 + PW * 0.38, OY + PH * 0.1, 0.4 + 0.6 * eob(lt / 0.35), -8, cl(1 - (lt - 0.9) / 0.5))
    def lab(s_, a_, b_):
        if t < a_ or t > b_: return
        op = eo((t - a_) / 0.35) * (1 - cl((t - (b_ - 0.3)) / 0.3))
        put(c, pill(s_, YEL, NAVY, S(30)), W / 2, H - S(52), 0.85 + 0.15 * eob((t - a_) / 0.5), 0, op)
    lab('평소의 김연준 선생님', 0.5, C0 + 0.3)
    lab('먼저 머리부터!', C1 + 0.2, W1 + 0.1)
    lab('짠! 12월 21일 입대', W2 + 0.2, D0 + 0.4)
    lab('다녀오겠습니다!', LAND + 0.9, d)
    if t > LAND + 0.4: confetti(c, t - LAND, eo((t - LAND - 0.4) / 0.6) * 0.8)
    put(c, txt('AI로 그린 상상 속 모습', FJ, S(14), (120, 110, 95)), W - S(110), S(22), 1, 0, 0.8)

# ---------- 섹션: 응원 메시지 ----------
def note(k):
    def f():
        if k == 1:
            w, h = S(760), S(350); im = Image.new('RGBA', (w, h), NAVY + (255,))
            bake(im, '내가 네게 명한 것이 아니냐\n마음을 강하게 하고 담대히 하라\n두려워하지 말며 놀라지 말라\n네가 어디로 가든지\n네 하나님 여호와가 너와 함께 하느니라.',
                 FJ, S(31), CREAM, w / 2, h * 0.44, 0.42)
            bake(im, '여호수아 1:9', FG, S(30), YEL, w / 2, h * 0.89)
        else:
            w, h = S(640), S(250); im = Image.new('RGBA', (w, h), WHITE + (255,)); d = ImageDraw.Draw(im)
            d.rectangle((0, 0, w, S(16)), fill=MINT + (255,))
            for yy in range(S(70), h - S(20), S(44)):
                d.line((S(30), yy, w - S(30), yy), fill=mix(MINT, WHITE, 0.6) + (255,), width=max(1, S(1.5)))
            bake(im, '우리 선생님이 최고예요!\n건강하게 다녀오세요!', FG, S(48), NAVY, w / 2, h * 0.52, 0.35)
        return mk(shadowed(im, S(6)))
    return cached(('note', k), f)
def sticky(j):
    def f():
        w, h = S(130), S(105); col = [YEL, MINT, CORAL, YEL][j]
        im = Image.new('RGBA', (w, h), mix(col, WHITE, 0.25) + (255,))
        bake(im, '아이 메시지\n자리', FG, S(24), NAVY, w / 2, h / 2)
        return mk(shadowed(im, S(2)))
    return cached(('sticky', j), f)
STK = []   # 아이 메시지 쪽지: 사용자 결정으로 뺌 (받으면 다시 채운다)

def blur_bg(no):
    def f():
        img, _ = photo(no); s = max(W / img.shape[1], H / img.shape[0])
        b = cv2.resize(img, (int(img.shape[1] * s), int(img.shape[0] * s)), interpolation=cv2.INTER_AREA)
        y0, x0 = (b.shape[0] - H) // 2, (b.shape[1] - W) // 2; b = b[y0:y0 + H, x0:x0 + W]
        b = cv2.GaussianBlur(b, (0, 0), S(14)); return b * 0.35 + np.array(CREAM, np.float32) * 0.65
    return cached(('blur', no), f)

def s_msg(c, t, d):
    c[:] = blur_bg(36)
    segs = [(0, 6.2), (6.2, d)]
    for k, (a, b) in enumerate(segs):
        lt, sd = t - a, b - a
        if lt < 0 or lt > sd: continue
        op = eo(lt / 0.5) * (1 - cl((lt - (sd - 0.45)) / 0.45))
        put(c, note(k), W / 2, H / 2 + S(6) * math.sin(t), 0.85 + 0.15 * eob(lt / 0.6), (1 - eo(lt / 0.6)) * (6 if k else -6) + (-1.5 if k == 0 else 0), op)
        if k == 0:
            for j, (x, y, ang) in enumerate(STK):
                p = (lt - 1.0 - 0.3 * j) / 0.5
                put(c, sticky(j), S(x), S(y) + S(4) * math.sin(t * 2 + j), 0.5 + 0.5 * eob(p), ang + 2 * math.sin(t * 1.5 + j), cl(p * 3) * op)

# ---------- 섹션: 엔딩 (군번줄 + 단체 사진) ----------
def dogtag(lines, w, h):
    SS = 2; im = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    g = np.linspace(0, 1, h * SS)[:, None]
    metal = (np.array([228, 232, 236]) * (1 - g) + np.array([150, 158, 166]) * g)[:, None, :].repeat(w * SS, 1)
    mask = Image.new('L', (w * SS, h * SS), 0); md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=int(h * SS * 0.28), fill=255)
    hr = int(h * SS * 0.07); md.ellipse((int(w * SS * 0.09) - hr, h * SS // 2 - hr, int(w * SS * 0.09) + hr, h * SS // 2 + hr), fill=0)
    im = Image.fromarray(np.dstack([metal.astype(np.uint8), np.asarray(mask)]))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((S(6) * SS, S(6) * SS, w * SS - S(6) * SS, h * SS - S(6) * SS), radius=int(h * SS * 0.22),
                        outline=(120, 128, 136, 200), width=S(2) * SS)
    fy = h * SS * 0.27
    for j, (s, sz) in enumerate(lines):
        f = fnt(FJ, S(sz) * SS)
        d.text((w * SS * 0.2 + SS, fy + SS), s, font=f, fill=(255, 255, 255, 170))   # 각인 하이라이트
        d.text((w * SS * 0.2, fy), s, font=f, fill=(60, 66, 74, 255))
        fy += S(sz) * SS * 1.35
    return shadowed(im.resize((w, h), Image.LANCZOS), S(14), 5, 110)

def tags():
    def f():
        a = mk(dogtag([(f'{NAME}', 34), ('유년부 교사', 22), ('작전명: 임무 완수', 22)], S(340), S(190)))
        b = mk(dogtag([('기다릴게요', 30), ('유년부 일동', 22), ('2026 겨울', 22)], S(340), S(190)))
        return a, b
    return cached('tags', f)

def chain(c, x0, y0, x1, y1, op):
    n = 26
    for k in range(n + 1):
        t = k / n; x = lerp(x0, x1, t); y = lerp(y0, y1, t) + math.sin(t * math.pi) * S(30)
        put(c, cached(('bead',), lambda: mk(_bead())), x, y, 1, 0, op)
def _bead():
    r = S(5); im = Image.new('RGBA', (2 * r * 3 + 4, 2 * r * 3 + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((2, 2, 2 + 2 * r * 3, 2 + 2 * r * 3), fill=(170, 176, 184, 255), outline=(110, 116, 124, 255), width=3)
    d.ellipse((2 + r, 2 + r, 2 + r * 2.4, 2 + r * 2.4), fill=(240, 242, 245, 255))
    return im.resize((2 * r + 2, 2 * r + 2), Image.LANCZOS)

BURST = 1.0       # 단체 사진 한 장이 머무는 시간(초). 처음엔 0.5초였음 (1.0초 = 음악 2박)

def end_photo(q):
    """엔딩 단체 사진 3장을 연속 촬영처럼 BURST 초 간격으로 넘김 (1.0초 = 음악 2박). 마지막은 3번에서 멈춤."""
    if q < 0.9: return 101
    k = int((q - 0.9) / BURST)
    return [102, 103, 101, 102, 103][k] if k < 5 else 103

def s_end(c, t, d):
    c[:] = BG
    a, b = tags()
    if t < 6.0:
        op = cl(t / 0.4) * (1 - cl((t - 5.4) / 0.6))
        sw = math.sin(t * 2.2) * 4 * math.exp(-t * 0.25)
        chain(c, S(140), S(40), S(820), S(40), op)
        pa, pb = eob(t / 0.8), eob((t - 0.5) / 0.8)
        put(c, a, S(330), S(220) - (1 - pa) * S(300), 1, -8 + sw, op * cl(t / 0.3))
        put(c, b, S(630), S(250) - (1 - pb) * S(300), 1, 7 - sw, op * cl((t - 0.5) / 0.3))
        p = eo((t - 1.8) / 0.6)
        put(c, txt('작전명: 김연준 선생님 임무 완수', FJ, S(38), NAVY), W / 2, S(450) + S(14) * (1 - p), 1, 0, p * op)
        return
    q = t - 6.0
    confetti(c, q)
    no = end_photo(q); img, fb = photo(no); ph_h = S(330); s = ph_h / img.shape[0]; ph_w = int(img.shape[1] * s)
    def card():
        p = cv2.resize(img, (ph_w, ph_h), interpolation=cv2.INTER_AREA).astype(np.uint8)
        m = S(12); bt = S(46); cd = Image.new('RGBA', (ph_w + 2 * m, ph_h + m + bt), WHITE + (255,))
        cd.paste(Image.fromarray(p), (m, m)); bake(cd, '사랑하는 유년부와 함께', FG, S(28), NAVY, cd.width / 2, ph_h + m + bt / 2)
        return mk(shadowed(cd, S(3)))
    sp = cached(('endcard', no), card)
    if 0.9 <= q < 0.9 + 5 * BURST and (q - 0.9) % BURST < 0.06:      # 연속 촬영 느낌: 컷이 바뀔 때 번쩍
        c += (255 - c) * (1 - ((q - 0.9) % BURST) / 0.06) * 0.3
    put(c, sp, W / 2, S(200), 0.8 + 0.2 * eob(q / 0.8), -2, cl(q / 0.3))
    q2 = (q - 0.9) / 0.5
    if q2 > 0:   # 선생님 표시: 원 + 이름표
        spw, sph = sp.shape[1], sp.shape[0]; fx, fy = (fb[0] + fb[2]) / 2, (fb[1] + fb[3]) / 2
        dx = S(18) + S(12) + fx * s - spw / 2; dy = S(18) + S(12) + fy * s - sph / 2; a = math.radians(-2)
        px = W / 2 + dx * math.cos(a) + dy * math.sin(a); py = S(200) + (-dx * math.sin(a) + dy * math.cos(a))
        r = int(max(fb[2] - fb[0], fb[3] - fb[1]) * s * 0.95) + S(4); pu = (q * 1.4) % 1.0
        put(c, ring(r, CORAL, S(3)), px, py, 0.4 + 0.6 * eob(q2), 0, cl(q2 * 3))
        put(c, ring(r, CORAL, S(2)), px, py, 1 + 0.5 * pu, 0, 0.6 * (1 - pu) * cl(q2 * 3))
        put(c, pill('김연준 선생님', CORAL, WHITE, S(20)), px, max(S(28), py - r - S(24)), eob(q2 - 0.25), 0, cl((q2 - 0.25) * 3))
    p = (q - 1.2) / 0.6
    put(c, txt('건강히 다녀오세요, 기다릴게요!', FJ, S(46), CORAL, S(4)), W / 2, S(452), 0.6 + 0.4 * eob(p), 0, cl(p * 3))
    p = eo((q - 2.2) / 0.6)
    put(c, txt('- 잠실새내교회 유년부 일동 -', FG, S(32), NAVY), W / 2, S(505) + S(10) * (1 - p), 1, 0, p)

# ---------- 구성 ----------
M1 = [9, 13, 12, 18, 20]
M2 = [24, 27, 29, 31, 34]
PX = [17]
BT = [10, 16, 36, 37, 38]
SEC = [('오프닝: 입영 통지서', s_open, 8.8, {}),
       ('얼굴 이어 붙이기 1', s_montage, montage_dur(M1), dict(nos=M1, title='함께한 2026')),
       ('입체 사진', s_parallax, 6.0, dict(nos=PX)),
       ('얼굴 이어 붙이기 2', s_montage, montage_dur(M2), dict(nos=M2)),
       ('박자 편집', s_beats, len(BT) * 2 * BEAT, dict(nos=BT)),
       ('변신: 긴 머리→짧은 머리→모자', s_morph, 13.0, {}),
       ('응원 메시지', s_msg, 13.0, {}),
       ('엔딩: 군번줄 + 단체 사진', s_end, 14.0, {})]
STARTS = np.cumsum([0] + [s[2] for s in SEC]); TOTAL = float(STARTS[-1])

def render(t):
    i = min(int(np.searchsorted(STARTS, t, 'right')) - 1, len(SEC) - 1)
    _, fn, d, kw = SEC[i]; lt = t - STARTS[i]
    c = BG.copy(); fn(c, lt, d, **kw)
    if i in (1, 2, 3, 4): put(c, badge(), S(24) + badge().shape[1] / 2, H - S(42))
    fi = 0.6 if i == 0 else 0.3; fo_ = 0.3
    f = min(1., lt / fi, 1. if i == len(SEC) - 1 else (d - lt) / fo_)
    if f < 1:   # 섹션 사이: 짧게 어두워졌다 밝아짐
        c *= (0.15 + 0.85 * max(f, 0))
    if i == len(SEC) - 1: c *= cl((TOTAL - t) / 1.6)
    if DRAFT: put(c, txt('시안', FJ, S(18), (190, 175, 150)), S(30), S(22), 1, 0, 0.7)
    return np.clip(c, 0, 255).astype(np.uint8)

if MODE == 'board':
    picks = [(0, 1.8, '입영 통지서'), (0, 8.0, '타이틀: 작전명 + 교회명'), (1, 0.4, '얼굴 클로즈업에서 시작'),
             (1, 2.8, '액자로 변신해 장면 공개'), (1, SEG + 2.8, '화면 가득 사진(번갈아)'), (1, 2 * SEG + 2.8, '다시 액자'),
             (2, 2.5, '입체 사진'), (3, 2.8, '몽타주 2: 액자'), (3, SEG + 2.8, '몽타주 2: 화면 가득'),
             (3, 2 * SEG + 2.8, '몽타주 2: 액자'), (4, 1.2, '박자 편집'), (5, 1.8, '사복(실사)'), (5, 3.2, '카모 블록 전환'), (5, 5.0, '긴 머리'), (5, 6.3, '머리 스캔'), (5, 7.8, '짧은 머리'), (5, 9.0, '모자 낙하'), (5, 10.0, '착! 링'), (5, 12.0, '구름 시차'),
             (6, 3.0, '응원 메시지'), (7, 3.0, '군번줄'), (7, 9.0, '엔딩: 단체 사진'), (7, 12.5, '엔딩 마무리')]
    tw, th, cols = 480, 270, 3; rows = (len(picks) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (tw + 24) + 24, 90 + rows * (th + 64)), (250, 244, 230)); d = ImageDraw.Draw(sheet)
    d.text((24, 30), f'스토리보드 v14 (시안) - 전체 약 {int(TOTAL // 60)}분 {int(TOTAL % 60)}초', font=fnt(FJ, 34), fill=NAVY)
    for n, (si, lt, lab) in enumerate(picks):
        t = STARTS[si] + lt; im = Image.fromarray(render(t)).resize((tw, th), Image.LANCZOS)
        x = 24 + (n % cols) * (tw + 24); y = 90 + (n // cols) * (th + 64); sheet.paste(im, (x, y))
        d.text((x, y + th + 10), f'{n + 1}. {int(t // 60)}:{int(t % 60):02d}  {lab}', font=fnt(FJ, 22), fill=NAVY)
    sheet.save(OUT, quality=88); print('board', OUT, TOTAL)
else:
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', CRF, '-preset', PRESET,
                          '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    for f in range(int(TOTAL * FPS)):
        p.stdin.write(render(f / FPS).tobytes())
    p.stdin.close(); p.wait(); print('video', OUT, TOTAL)
