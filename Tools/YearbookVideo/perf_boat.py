# v11: 은하의 얼굴들이 '믿음의 배'가 되고, 얼굴이 갈라져 나와 "믿음의 항해 2026" 글자가 된다 (시안 1안 '분열')
import os, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
W_, H_, END = 1920, 1080, 6.5                     # END: 퍼포먼스 길이(초). 이어서 2초 동안 빨려든다
_C = {}
def _poly(pts):
    m = np.zeros((H_, W_), np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 255); return m
def _grid(mask, sp):
    out = []; row = 0; y = sp / 2
    while y < H_:
        x = sp / 2 + (sp / 2 if row % 2 else 0)
        while x < W_:
            if mask[int(y), int(x)] > 127: out.append((x, y))
            x += sp
        y += sp * 0.866; row += 1
    return np.array(out, np.float32)
def setup(E, t_ref):
    """t_ref: 배치를 정할 때 쓰는 은하 시각(te)"""
    N = E.N
    ship = _poly([(430, 640), (1500, 640), (1340, 860), (600, 860)]) | _poly([(940, 110), (940, 590), (520, 590)]) | _poly([(1000, 180), (1000, 590), (1380, 590)])
    k = 0.68; ship = cv2.warpAffine(ship, np.float32([[k, 0, 960 * (1 - k)], [0, k, 890 - 860 * k]]), (W_, H_), flags=cv2.INTER_NEAREST)
    ys, xs = np.nonzero(ship); g = np.random.default_rng(1); idx = g.choice(len(xs), min(14000, len(xs)), replace=False); cv2.setRNGSeed(1)
    _, _, c = cv2.kmeans(np.stack([xs[idx], ys[idx]], 1).astype(np.float32), N, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 0.3), 3, cv2.KMEANS_PP_CENTERS)
    start = np.array([_galaxy(E, i, t_ref)[:2] for i in range(N)], np.float32); cost = ((start[:, None, :] - c[None, :, :]) ** 2).sum(2)
    boat = np.zeros_like(c); used = set(); got = set()
    for q in np.argsort(cost, axis=None):
        i, j = divmod(int(q), N)
        if i in used or j in got: continue
        boat[i] = c[j]; used.add(i); got.add(j)
        if len(used) == N: break
    font = os.path.join(HERE, 'fonts', 'Pretendard-Bold.otf'); txt = '믿음의 항해 2026'; sz = 240; tr = 6      # tr: 글자 사이
    while ImageFont.truetype(font, sz).getlength(txt) + tr * len(txt) > 1780: sz -= 2
    im = Image.new('L', (W_, H_), 0); dr = ImageDraw.Draw(im); ft = ImageFont.truetype(font, sz); cx = 960 - (ft.getlength(txt) + tr * (len(txt) - 1)) / 2
    for ch in txt: dr.text((cx, 190), ch, font=ft, fill=255, anchor='lm'); cx += ft.getlength(ch) + tr
    tm = np.array(im)
    TP = _grid(tm, 10.0); order = np.argsort(boat[:, 0]); rank = np.argsort(np.argsort(TP[:, 0], kind='stable'), kind='stable'); par = order[(rank * N) // len(TP)]
    halo = (cv2.GaussianBlur(tm, (0, 0), 9).astype(np.float32) / 255)[..., None] * np.array((80, 60, 24), np.float32)
    rs = np.random.RandomState(5)
    _C.update(boat=boat, TP=TP, par=par, JT=np.random.RandomState(11).rand(len(TP)), halo=halo, STAR=rs.rand(160, 4))
def _galaxy(E, i, t):
    p = E.pres(i, t)
    if p is not None: return p
    x, y = E.pos(i, t); return x, y, E.rad(i), 0.0
def _glow(layer, fr, blur=9, k=1.3): return np.clip(fr.astype(np.float32) + layer + cv2.GaussianBlur(layer, (0, 0), blur) * k, 0, 255).astype(np.uint8)
def _waves(E, fr, u, a):
    sm = E.sm; lay = np.zeros_like(fr)
    for k, (y, amp, sp, col) in enumerate(((850, 16, 120, (90, 190, 255)), (905, 22, 180, (60, 140, 230)), (970, 28, 250, (40, 100, 200)))):
        xs = np.arange(-20, W_ + 20, 12); ys = y + amp * np.sin((xs + u * sp) / 90 + k * 2) + 8 * np.sin((xs - u * sp * 0.6) / 37)
        cv2.polylines(lay, [np.stack([xs, ys], 1).astype(np.int32)], False, tuple(int(c * a) for c in col), 5, cv2.LINE_AA)
    for x, y, p, q in _C['STAR']:
        xx = (x * W_ - u * (140 + 260 * p)) % W_; yy = y * 780
        cv2.line(lay, (int(xx), int(yy)), (int(xx + 10 + 40 * p), int(yy)), (int(170 * a * q), int(200 * a * q), int(255 * a * q)), 2, cv2.LINE_AA)
    out = _glow(lay, np.zeros_like(fr))
    if 'keep' not in _C:
        yy_, xx_ = np.mgrid[0:H_, 0:W_].astype(np.float32)
        cut = np.clip((xx_ - 1600) / 130, 0, 1) * np.clip((yy_ - 915) / 40, 0, 1)
        _C['keep'] = (1 - cut)[..., None].astype(np.float32)
    return np.clip(fr.astype(np.float32) + out * _C['keep'], 0, 255).astype(np.uint8)
def _boat_xf(x, y, u, on):
    ang = math.radians(3.0 * math.sin(u * 2.4) * on); dx, dy = x - 960, y - 800
    return 960 + dx * math.cos(ang) - dy * math.sin(ang), 800 + dx * math.sin(ang) + dy * math.cos(ang) + 10 * math.sin(u * 4.8) * on
def scene(E, night, u, te0):
    """u: 퍼포먼스 시작부터의 초, te0: 시작 시각. → (배경 프레임, [(x,y,r,alpha,얼굴번호)])"""
    sm = E.sm; on = sm((u - 1.6) / 0.8); fr = night.copy()
    if on > 0: fr = _waves(E, fr, u, on)
    th = sm((u - 3.0) / 0.9)
    if th > 0: fr = np.clip(fr.astype(np.float32) + _C['halo'] * th * (0.85 + 0.15 * math.sin(u * 5)), 0, 255).astype(np.uint8)
    boat, TP, par, JT = _C['boat'], _C['TP'], _C['par'], _C['JT']; pos = []
    for i in range(E.N):                                              # 은하의 얼굴 → 배
        x0, y0, r0, al = _galaxy(E, i, te0 + min(u, 1.6)); tx, ty = boat[i]; e = sm((u - 0.4 - (i % 9) * 0.03) / 1.1)
        x, y = x0 + (tx - x0) * e, y0 + (ty - y0) * e - 70 * math.sin(math.pi * e); x, y = _boat_xf(x, y, u, on)
        r = (r0 + (21 - r0) * e) * (1 - 0.28 * math.exp(-((u - 2.05) / 0.22) ** 2))        # 갈라질 때 줄었다가 다시 커짐
        pos.append((x, y, r, al + (1 - al) * e, i))
    for j, (tx, ty) in enumerate(TP):                                 # 갈라져 나온 얼굴 → 글자
        st = 1.95 + JT[j] * 0.6
        if u < st: continue
        i = par[j]; e = sm((u - st) / 1.1); sx, sy = _boat_xf(*boat[i], u, on); arc = (JT[j] - 0.5) * 260
        pos.append((sx + (tx - sx) * e + arc * math.sin(math.pi * e), sy + (ty - sy) * e + 2.5 * math.sin(u * 5 - tx / 110) * th, 21 + (5.6 - 21) * sm(e * 1.6), min(1, e * 4), i))
    return fr, pos
def frame(E, night, te, te0):
    fr, pos = scene(E, night, te - te0, te0)
    for x, y, r, al, i in pos: E.put(fr, E.SP[i], x, y, r, al)
    return fr
def swirl(E, night, te, te0):
    """배와 글자 전체가 돌면서 가운데로 빨려든다"""
    sm = E.sm; v = te - (te0 + END); bg, pos = scene(E, night, END, te0); w = sm(v / 0.6)
    fr = cv2.addWeighted(night, w, bg, 1 - w, 0)                       # 파도·후광은 서서히 사라짐
    for k in (1, 0):
        p = min(1.0, max(0.0, (v - k * 0.07) / 2.0)); tmp = fr.copy()
        for x, y, r, al, i in pos:
            ex, ey = (x - 960) / 1.7, (y - 540) / 0.95; d = math.hypot(ex, ey) * (1 - p ** 2.4); an = math.atan2(ey, ex) + 5.0 * p ** 2.2
            E.put(tmp, E.SP[i], 960 + 1.7 * d * math.cos(an), 540 + 0.95 * d * math.sin(an), r * (1 - 0.85 * p ** 1.6), al * (1 - sm((p - 0.9) * 10)))
        a = 1.0 if k == 0 else 0.25 * sm(p * 2); fr = cv2.addWeighted(tmp, a, fr, 1 - a, 0)
    core = sm((v - 0.8) / 1.2)
    if core > 0.01: fr = E.glow(fr, 960, 540, (40 + 80 * core), 0.7 * core)
    return fr
