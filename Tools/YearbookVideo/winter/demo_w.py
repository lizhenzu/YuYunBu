# 겨울성경학교 시작 시연 3종(흰 배경, 4초). 표지에서 로켓을 따로 따내 날아오게.   python demo_w.py
import os, sys, math
import numpy as np, cv2
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'summer'))
import demo as D
W, H = D.W, D.H

# ---- 로켓 따내기 (확대 6배 좌표 → 원본 좌표) ----
Z = [(190,185),(275,195),(365,225),(430,262),(525,325),(615,420),(695,480),(740,542),(685,585),(690,620),(768,660),(900,642),(862,698),(905,722),(860,742),(892,785),(838,800),(858,842),(838,862),
     (1005,1050),(1235,1345),(1150,1350),(900,1062),(800,925),(752,925),(722,905),(692,968),(662,938),(624,985),(608,950),(570,955),(570,868),(586,815),(556,732),(512,725),(438,775),(374,690),(355,618),(274,510),(222,432),(188,300)]
im = np.array(Image.open(os.path.join(HERE, 'cover.jpg')).convert('RGB'))
poly = np.array([(370 + x / 6, 40 + y / 6) for x, y in Z])
UP = 3
big = cv2.resize(im, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
mk = np.zeros(big.shape[:2], np.uint8); cv2.fillPoly(mk, [(poly * UP).astype(np.int32)], 255, cv2.LINE_AA)
al = cv2.GaussianBlur(cv2.erode(mk, np.ones((3, 3), np.uint8)), (3, 3), 0.8)
x0, y0, w, h = cv2.boundingRect(mk)
rgb = big.astype(np.float32)
green = np.sqrt(((rgb - (12, 178, 142)) ** 2).sum(2)) < 75
low = np.arange(big.shape[0])[:, None] > 150 * UP                        # 불꽃 쪽
other = low & (((rgb[..., 2] > rgb[..., 0] + 25) & (rgb[..., 2] > 90)) | (rgb[..., 1] > rgb[..., 0] + 35))
edge = cv2.erode(mk, np.ones((19, 19), np.uint8)) < 200                 # 가장자리와 불꽃만(창문은 그대로)
al = np.where((green & (edge | low)) | other, 0, al).astype(np.uint8)
al = cv2.GaussianBlur(cv2.erode(al, np.ones((3, 3), np.uint8)), (3, 3), 0.8)
rocket = np.dstack([big, al])[y0 - 4:y0 + h + 4, x0 - 4:x0 + w + 4]
RC = ((x0 + w / 2) / UP, (y0 + h / 2) / UP)          # 원본에서 로켓 중심
# 로켓 자리 메우기: 원 테두리를 따라(극좌표) 양옆 색을 이어 붙임
extra = np.array([(432, 100), (462, 112), (505, 150), (545, 225), (590, 268), (590, 292), (555, 282), (500, 215), (470, 195)], np.int32)
hole = cv2.resize(mk, (660, 660), interpolation=cv2.INTER_AREA); cv2.fillPoly(hole, [extra], 255)
hole = (cv2.dilate(hole, np.ones((13, 13), np.uint8)) > 10).astype(np.uint8)
g = cv2.HoughCircles(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), cv2.HOUGH_GRADIENT, dp=1, minDist=500, param1=80, param2=20, minRadius=170, maxRadius=240)
ccx, ccy, cr = g[0][0]; print('circle', ccx, ccy, cr)
NA, NR = 1440, 420
pol = cv2.warpPolar(im, (NR, NA), (float(ccx), float(ccy)), NR, cv2.WARP_POLAR_LINEAR + cv2.INTER_CUBIC).astype(np.float32)
ph = cv2.warpPolar(hole * 255, (NR, NA), (float(ccx), float(ccy)), NR, cv2.WARP_POLAR_LINEAR + cv2.INTER_NEAREST) > 0
ang = np.arange(NA)
for r in range(NR):
    bad = ph[:, r]
    if bad.any() and not bad.all():
        for c in range(3):
            pol[bad, r, c] = np.interp(ang[bad], ang[~bad], pol[~bad, r, c], period=NA)
back = cv2.warpPolar(np.clip(pol, 0, 255).astype(np.uint8), (660, 660), (float(ccx), float(ccy)), NR, cv2.WARP_POLAR_LINEAR + cv2.WARP_INVERSE_MAP + cv2.INTER_LINEAR + cv2.WARP_FILL_OUTLIERS)
soft = cv2.GaussianBlur(hole.astype(np.float32), (5, 5), 1)[..., None]
clean = np.clip(im * (1 - soft) + back * soft, 0, 255).astype(np.uint8)
white_ = im.min(axis=2) > 235
white_[:, 80:584] = False                                                  # 표지 바깥 흰 여백만 되돌림
clean[white_] = im[white_]

cols = np.where((im.min(axis=2) < 235).mean(axis=0) > 0.5)[0]; CX0, CX1 = int(cols[0]), int(cols[-1]) + 1
CH = 1020; K = CH / 660; CW = int(round((CX1 - CX0) * K))

def premul(a):
    a = a.astype(np.float32); a[..., :3] *= a[..., 3:] / 255; return a
card = cv2.resize(clean[:, CX0:CX1], (CW, CH), interpolation=cv2.INTER_LANCZOS4)
CARD = premul(np.dstack([card, np.full((CH, CW), 255, np.uint8)]))
def rk(width):
    k = width / rocket.shape[1]
    return premul(cv2.resize(rocket, (int(width), int(rocket.shape[0] * k)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LANCZOS4))
R_ON = rk(rocket.shape[1] / UP * K)                  # 표지 위 원래 크기
R_BIG = rk(760)

def card_pt(cx, cy, pt):                             # 원본 좌표 → 화면 좌표
    return cx + (pt[0] - CX0) * K - CW / 2, cy + pt[1] * K - CH / 2

rng = np.random.default_rng(11)
FIRE = D.mk(70, [(255, 170, 40), (255, 215, 90), (240, 100, 40)], sp=(400, 1600), r=(7, 20))

def smoke(fr, t, path, t0, t1, size=26):
    ov = fr.copy(); any_ = False
    for i in range(46):
        tk = t0 + (t1 - t0) * i / 45
        age = t - tk
        if not 0 <= age < 0.7: continue
        x, y = path(tk); j = ((i * 37) % 11 - 5) * 4
        x += 70 + j; y += 80 - j * 0.6
        cv2.circle(ov, (int(x * 16), int(y * 16)), int(size * (0.5 + age * 1.6) * 16), (214, 222, 232) if i % 3 else (255, 205, 130), -1, cv2.LINE_AA, 4); any_ = True
    if any_: fr *= 0.35; fr += ov * 0.65

def white(): return np.full((H, W, 3), 255, np.float32)

def fa(t):   # A: 표지가 쾅 박히고, 로켓이 날아와 제자리에 도착
    fr = white(); HIT, H2 = 0.55, 1.95; cx, cy = W / 2, H / 2
    D.ring(fr, t, HIT, cx, cy, D.GOLD, 1300)
    if t > 0.15:
        p = D.clamp((t - 0.15) / (HIT - 0.15)); sx, sy = D.squash(t, HIT)
        if t < HIT:
            for g, a in ((0.10, 0.18), (0.05, 0.3)):
                D.put(fr, CARD, cx, cy, 1 + 3 * (1 - D.ein((t - g - 0.15) / (HIT - 0.15))), alpha=a)
        D.put(fr, CARD, cx, cy, 1 + 3 * (1 - D.ein(p)), ang=-8 * (1 - p), alpha=D.clamp(p * 3), sx=sx, sy=sy)
    ex, ey = card_pt(cx, cy, RC)
    path = lambda u: (2250 + (ex - 2250) * D.eout((u - 1.0) / (H2 - 1.0)), 1350 + (ey - 1350) * D.eout((u - 1.0) / (H2 - 1.0)) - 120 * math.sin(math.pi * D.clamp((u - 1.0) / (H2 - 1.0))))
    D.ring(fr, t, H2, ex, ey, (255, 140, 40), 650)
    if t > 1.0:
        smoke(fr, t, path, 1.0, H2)
        x, y = path(t); p = D.clamp((t - 1.0) / (H2 - 1.0)); sx, sy = D.squash(t, H2)
        D.put(fr, R_ON, x, y + (D.bob(t, H2) * 0.7 if t > H2 else 0), s=1 + 1.2 * (1 - p), sx=sx, sy=sy)
    D.burst(fr, t, HIT, cx, cy + 250, D.DUST, 700)
    D.burst(fr, t, HIT + 0.02, cx, cy, D.CONF, 800)
    D.burst(fr, t, H2, ex, ey, FIRE, 300, star=True)
    return D.shake(fr, t, [(HIT, 34), (H2, 20)])

def fb(t):   # B: 여름과 같은 구성 — 큰 로켓이 돌진해 쾅, 표지가 위에서 떨어짐
    fr = white(); H1, H2 = 1.0, 1.9; RX, RY = 520, 540; LX, LY = 1420, 540
    D.ring(fr, t, H1, RX, RY, (255, 150, 50), 1100)
    D.ring(fr, t, H2, LX, LY + 250, D.GOLD, 900)
    path = lambda u: (2350 + (RX - 2350) * D.clamp((u - 0.1) / (H1 - 0.1)) ** 1.7, 1500 + (RY - 1500) * D.clamp((u - 0.1) / (H1 - 0.1)) ** 1.7)
    if t > 0.1:
        smoke(fr, t, path, 0.1, H1, 56)
        x, y = path(t); sx, sy = D.squash(t, H1); d = max(0.0, t - H1)
        D.put(fr, R_BIG, x, y + D.bob(t, 1.6), ang=6 * math.exp(-d * 5) * math.sin(d * 16), sx=sx, sy=sy)
    if t > H2 - 0.36:
        p = D.clamp((t - (H2 - 0.36)) / 0.36); sx, sy = D.squash(t, H2)
        D.put(fr, CARD, LX, -620 + (LY + 620) * D.ein(p), s=0.93 * (1 + 0.2 * (1 - p)), sx=sx, sy=sy)
    D.burst(fr, t, H1, RX + 130, RY + 150, FIRE, 900)
    D.burst(fr, t, H2, LX, LY, D.CONF, 800)
    return D.shake(fr, t, [(H1, 28), (H2, 30)])

def fc(t):   # C: 로켓이 화면을 가로질러 번쩍 → 표지가 터지듯 등장 → 로켓이 돌아와 안착
    fr = white(); HIT, H2 = 0.75, 2.3; cx, cy = W / 2, H / 2
    d = t - HIT
    if d > 0:
        a = 0.55 * D.smooth(d / 0.15) * (1 - 0.6 * D.smooth((d - 0.4) / 1.2)); ov = fr.copy()
        for i in range(18):
            th = i * 2 * math.pi / 18 + t * 0.25
            q = np.array([[cx, cy], [cx + 1500 * math.cos(th - 0.07), cy + 1500 * math.sin(th - 0.07)], [cx + 1500 * math.cos(th + 0.07), cy + 1500 * math.sin(th + 0.07)]])
            cv2.fillPoly(ov, [(q * 16).astype(np.int32)], (255, 222, 120), cv2.LINE_AA, 4)
        fr *= 1 - a; fr += ov * a
    D.ring(fr, t, HIT, cx, cy, D.PINK, 1500); D.ring(fr, t, HIT + 0.1, cx, cy, D.BLUE, 1200)
    p1 = lambda u: (2350 + (-450 - 2350) * D.clamp((u - 0.1) / 1.25), 1350 + (-270 - 1350) * D.clamp((u - 0.1) / 1.25))
    if t >= HIT:
        q = D.back((t - HIT) / 0.5); sx, sy = D.squash(t, HIT + 0.25)
        D.put(fr, CARD, cx, cy, s=0.2 + 0.8 * q, ang=10 * (1 - D.clamp(q)), sx=sx, sy=sy)
    if 0.1 < t < 1.35:
        smoke(fr, t, p1, 0.1, 1.35, 50); D.put(fr, R_BIG, *p1(t), s=0.9)
    ex, ey = card_pt(cx, cy, RC)
    path = lambda u: (2200 + (ex - 2200) * D.eout((u - 1.55) / (H2 - 1.55)), 900 + (ey - 900) * D.eout((u - 1.55) / (H2 - 1.55)) - 160 * math.sin(math.pi * D.clamp((u - 1.55) / (H2 - 1.55))))
    D.ring(fr, t, H2, ex, ey, (255, 140, 40), 650)
    if t > 1.55:
        smoke(fr, t, path, 1.55, H2)
        x, y = path(t); sx, sy = D.squash(t, H2)
        D.put(fr, R_ON, x, y + (D.bob(t, H2) * 0.7 if t > H2 else 0), s=1 + 1.0 * (1 - D.clamp((t - 1.55) / (H2 - 1.55))), sx=sx, sy=sy)
    D.burst(fr, t, HIT, cx, cy, D.STARS, 600, star=True)
    D.burst(fr, t, H2, ex, ey, FIRE, 300, star=True)
    if 0 <= d < 0.22:
        a = 1 - d / 0.22; fr += (255 - fr) * a * 0.85
    return D.shake(fr, t, [(HIT, 40), (H2, 18)])

# ---- 로켓 분사음(슈우웅): 낮게 우르릉 + 거센 바람 + 올라가는 음 ----
FLY = []
_sfx = D.sfx
def sfx_rocket(path, *a):
    import wave
    _sfx(path, *a)
    with wave.open(path) as w: x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    g = np.random.default_rng(5)
    for t0, t1, amp in FLY:
        m = int((t1 - t0 + 0.35) * D.SR); u = np.arange(m) / D.SR; L = t1 - t0
        env = np.minimum(1, u / 0.12) * (0.35 + 0.65 * np.clip(u / L, 0, 1) ** 1.5) * np.exp(-np.maximum(0, u - L) * 9)
        hiss = np.convolve(g.standard_normal(m), np.ones(5) / 5, 'same')
        rumble = np.convolve(g.standard_normal(m), np.ones(90) / 90, 'same') * 6
        whistle = np.sin(2 * np.pi * np.cumsum(220 + 900 * np.clip(u / L, 0, 1) ** 2) / D.SR)
        s_ = env * (0.55 * hiss + 0.55 * rumble + 0.16 * whistle) * amp
        i = int(t0 * D.SR); k = min(m, len(x) - i); x[i:i + k] += s_[:k]
    x = np.tanh(x * 1.1); x *= 0.9 / max(1e-6, np.abs(x).max())
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(D.SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
D.sfx = sfx_rocket
if __name__ == '__main__':
    D.HERE = HERE
    FLY[:] = [(1.0, 1.95, 0.9)]
    D.render('겨울_A_표지쾅', lambda t: (fa(t), t), [(0.55, 1.0), (1.95, 0.6)], [(0.1, 0.56), (1.0, 1.95)], 2.0)
    FLY[:] = [(0.1, 1.0, 1.0)]
    D.render('겨울_B_로켓돌진', lambda t: (fb(t), t), [(1.0, 0.9), (1.9, 0.8)], [(0.1, 1.01), (1.55, 1.91)], 2.05)
    FLY[:] = [(0.1, 1.35, 0.9), (1.55, 2.3, 0.7)]
    D.render('겨울_C_로켓번쩍', lambda t: (fc(t), t), [(0.75, 1.1), (2.3, 0.5)], [(0.1, 0.76), (1.55, 2.3)], 0.95)
