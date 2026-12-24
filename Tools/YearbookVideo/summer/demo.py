# 여름수련회 시작 로고 시연 3종(흰 배경, 4초).   python demo.py
import os, subprocess, wave, math
import numpy as np, cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, DUR, SR = 1920, 1080, 30, 4.0, 48000

def load():
    ship = np.array(Image.open(os.path.join(HERE, 'ship.png')).convert('RGBA'))
    logo = np.array(Image.open(os.path.join(HERE, 'logo.jpg')).convert('RGB'))
    # 로고 바깥 흰 배경만 투명하게(바깥에서 이어진 부분)
    near = (logo.min(axis=2) > 236).astype(np.uint8)
    pad = cv2.copyMakeBorder(near, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=1)
    n, lab = cv2.connectedComponents(pad, connectivity=4)
    bg = (lab == lab[0, 0])[1:-1, 1:-1]
    al = cv2.GaussianBlur(np.where(bg, 0, 255).astype(np.uint8), (3, 3), 0.6)
    return ship, np.dstack([logo, al])

def prep(a, width):
    k = width / a.shape[1]
    a = cv2.resize(a, (int(width), int(round(a.shape[0] * k))), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    a[..., :3] *= a[..., 3:] / 255          # 미리 곱한 알파
    return a

def put(fr, spr, cx, cy, s=1.0, ang=0.0, alpha=1.0, sx=1.0, sy=1.0):
    h, w = spr.shape[:2]
    c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    A = np.array([[c * s * sx, -sn * s * sy], [sn * s * sx, c * s * sy]], np.float64)
    t = np.array([cx, cy]) - A @ np.array([w / 2, h / 2])
    out = cv2.warpAffine(spr, np.c_[A, t], (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    a = out[..., 3:] / 255 * alpha
    fr *= 1 - a
    fr += out[..., :3] * alpha

def clamp(x): return min(1.0, max(0.0, x))
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def ein(x): x = clamp(x); return x ** 3
def back(x): x = clamp(x); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2

def squash(t, hit):
    d = t - hit
    if d < 0: return 1.0, 1.0
    k = 0.13 * math.exp(-d * 11) * math.cos(d * 34)
    return 1 + k, 1 - k

def shake(fr, t, hits):
    dx = dy = 0.0
    for h, amp in hits:
        d = t - h
        if 0 <= d < 0.6:
            e = amp * math.exp(-d * 9)
            dx += e * math.sin(d * 95); dy += e * math.cos(d * 77)
    if abs(dx) + abs(dy) < 0.3: return fr
    return cv2.warpAffine(fr, np.float64([[1, 0, dx], [0, 1, dy]]), (W, H), borderValue=(255, 255, 255))

rng = np.random.default_rng(7)
def ring(fr, t, hit, cx, cy, col, rmax=1200):
    d = t - hit
    if not 0 <= d < 0.7: return
    p = d / 0.7; ov = fr.copy()
    for k, sc in enumerate((1.0, 0.72)):
        cv2.ellipse(ov, (int(cx * 16), int(cy * 16)), (int(rmax * sc * eout(p) * 16), int(rmax * sc * eout(p) * 0.55 * 16)), 0, 0, 360, col, max(1, int(30 * (1 - p)) - k * 8), cv2.LINE_AA, 4)
    a = 0.75 * (1 - p); fr *= 1 - a; fr += ov * a

def burst(fr, t, hit, cx, cy, pts, grav=900, star=False):
    d = t - hit
    if not 0 <= d < 1.3: return
    ov = fr.copy()
    for ang, sp, r, col in pts:
        k = (1 - math.exp(-3.2 * d)) / 3.2
        x = cx + math.cos(ang) * sp * k; y = cy + math.sin(ang) * sp * k + 0.5 * grav * d * d
        rr = r * (1 - d / 1.3)
        if rr < 1: continue
        if star:
            q = np.array([[x + math.cos(i * math.pi / 5 + d * 6) * (rr * 1.8 if i % 2 == 0 else rr * 0.7),
                           y + math.sin(i * math.pi / 5 + d * 6) * (rr * 1.8 if i % 2 == 0 else rr * 0.7)] for i in range(10)])
            cv2.fillPoly(ov, [(q * 16).astype(np.int32)], col, cv2.LINE_AA, 4)
        else:
            cv2.circle(ov, (int(x * 16), int(y * 16)), int(rr * 16), col, -1, cv2.LINE_AA, 4)
    a = 0.92 * (1 - smooth((d - 0.7) / 0.6)); fr *= 1 - a; fr += ov * a

def mk(n, colors, sp=(500, 1900), r=(6, 18), ang=(0, 2 * math.pi)):
    return [(rng.uniform(*ang), rng.uniform(*sp), rng.uniform(*r), colors[i % len(colors)]) for i in range(n)]

GOLD, RED, BLUE, PINK, SAND, SEA, SEA2 = (255, 196, 40), (232, 76, 60), (40, 120, 225), (206, 40, 130), (196, 160, 112), (70, 165, 225), (150, 210, 245)

ship0, logo0 = load()
SHIP = prep(ship0, 800); LOGO = prep(logo0, 1000)
SX, SY = 470, 560; LX, LY = 1380, 520          # 마지막 자리: 왼쪽 배, 오른쪽 로고
DUST = mk(46, [SAND, (170, 140, 100), (220, 190, 140)])
CONF = mk(60, [GOLD, RED, BLUE, PINK], sp=(700, 2400), r=(7, 15))
DROPS = mk(110, [SEA, SEA2, BLUE], sp=(500, 2000), r=(5, 17), ang=(math.pi * 1.05, math.pi * 1.95))
STARS = mk(44, [GOLD, (255, 225, 90), PINK, BLUE], sp=(800, 2600), r=(8, 18))

def bob(t, t0): return 9 * math.sin((t - t0) * 3.2) * smooth((t - t0) / 0.4)

def fa(t):   # A: 로고가 화면 앞에서 쾅 → 배가 미끄러져 들어옴
    fr = np.full((H, W, 3), 255, np.float32); HIT = 0.55
    ring(fr, t, HIT, LX, LY, GOLD, 1300)
    u = eout((t - 1.0) / 0.9)
    if t > 1.0: put(fr, SHIP, SX - 1200 * (1 - u), SY + bob(t, 1.9), ang=-7 * (1 - u) + 1.5 * math.sin(t * 2.4) * u)
    if t > 0.15:
        p = clamp((t - 0.15) / (HIT - 0.15)); s = 1 + 4.2 * (1 - ein(p)); sx, sy = squash(t, HIT)
        cx = W / 2 + (LX - W / 2) * ein(p)
        if t < HIT:
            for g, a in ((0.10, 0.18), (0.05, 0.3)):
                q = clamp((t - g - 0.15) / (HIT - 0.15)); put(fr, LOGO, cx, LY, 1 + 4.2 * (1 - ein(q)), alpha=a)
        put(fr, LOGO, cx, LY, s, ang=-10 * (1 - p), alpha=clamp(p * 3), sx=sx, sy=sy)
    burst(fr, t, HIT, LX, LY + 130, DUST, 700)
    burst(fr, t, HIT + 0.02, LX, LY, CONF, 800)
    return shake(fr, t, [(HIT, 34)]), t

def water(fr, t, a):
    if a <= 0.01: return
    ov = fr.copy()
    for k, (col, y0, amp) in enumerate(((SEA2, 935, 22), (SEA, 975, 18), (BLUE, 1020, 14))):
        xs = np.arange(-20, W + 40, 20)
        pts = [[x, y0 + (1 - a) * 260 + amp * math.sin(x / 150 + t * (3 + k) + k * 2)] for x in xs] + [[W + 40, H + 300], [-20, H + 300]]
        cv2.fillPoly(ov, [(np.array(pts) * 16).astype(np.int32)], col, cv2.LINE_AA, 4)
        fr *= 0.18; fr += ov * 0.82; ov = fr.copy()

def fb(t):   # B: 배가 파도를 타고 돌진해 쾅 → 로고가 위에서 떨어짐
    fr = np.full((H, W, 3), 255, np.float32); H1, H2 = 0.75, 1.45
    ring(fr, t, H1, SX, 880, SEA, 1100)
    ring(fr, t, H2, LX, LY + 180, GOLD, 900)
    if t > 0.1:
        p = clamp((t - 0.1) / (H1 - 0.1)); x = -600 + (SX + 600) * p ** 2; y = SY - 40 - 90 * math.sin(math.pi * p) * (1 - p)
        sx, sy = squash(t, H1); d = max(0, t - H1)
        ang = -14 * (1 - p) + 8 * math.exp(-d * 5) * math.sin(d * 16) * (t > H1)
        if t < H1:
            put(fr, SHIP, x - 170 * p, y, ang=ang, alpha=0.25)
        put(fr, SHIP, x, y + bob(t, 1.6), s=1.0 if t > H1 else 0.8 + 0.2 * p, ang=ang, sx=sx, sy=sy)
    water(fr, t, smooth((t - 0.05) / 0.4))
    if t > H2 - 0.32:
        p = clamp((t - (H2 - 0.32)) / 0.32); sx, sy = squash(t, H2)
        put(fr, LOGO, LX, -300 + (LY - 40 + 300) * ein(p) + (bob(t, 2.2) * 0.5), s=1 + 0.25 * (1 - p), sx=sx, sy=sy)
    burst(fr, t, H1, SX + 120, 900, DROPS, 1700)
    burst(fr, t, H2, LX, LY, CONF, 800)
    return shake(fr, t, [(H1, 24), (H2, 30)]), t

def fc(t):   # C: 양쪽에서 날아와 가운데서 쾅 → 번쩍, 제자리로
    fr = np.full((H, W, 3), 255, np.float32); HIT = 0.6
    ring(fr, t, HIT, W / 2, H / 2, PINK, 1500)
    ring(fr, t, HIT + 0.1, W / 2, H / 2, BLUE, 1200)
    d = t - HIT
    if d > 0:   # 햇살
        a = 0.55 * smooth(d / 0.15) * (1 - 0.6 * smooth((d - 0.4) / 1.2)); ov = fr.copy()
        for i in range(18):
            th = i * 2 * math.pi / 18 + t * 0.25
            q = np.array([[W / 2, H / 2], [W / 2 + 1500 * math.cos(th - 0.07), H / 2 + 1500 * math.sin(th - 0.07)], [W / 2 + 1500 * math.cos(th + 0.07), H / 2 + 1500 * math.sin(th + 0.07)]])
            cv2.fillPoly(ov, [(q * 16).astype(np.int32)], (255, 222, 120), cv2.LINE_AA, 4)
        fr *= 1 - a; fr += ov * a
    p = clamp((t - 0.08) / (HIT - 0.08)); q = back((t - HIT - 0.12) / 0.6); sx, sy = squash(t, HIT)
    if t < HIT:
        sh = (-450 + (W / 2 - 200 + 450) * ein(p), H / 2); lg = (W + 550 + (W / 2 + 200 - W - 550) * ein(p), H / 2)
        put(fr, SHIP, sh[0] - 150 * p, sh[1], ang=-12 * (1 - p), alpha=0.25); put(fr, LOGO, lg[0] + 150 * p, lg[1], s=0.9, alpha=0.25)
    else:
        sh = (W / 2 - 200 + (SX - W / 2 + 200) * q, H / 2 + (SY - H / 2) * q); lg = (W / 2 + 200 + (LX - W / 2 - 200) * q, H / 2 + (LY - H / 2) * q)
    put(fr, SHIP, sh[0], sh[1] + bob(t, 1.5), ang=-12 * (1 - p) + 1.5 * math.sin(t * 2.4) * (t > 1.4), sx=sx, sy=sy)
    put(fr, LOGO, lg[0], lg[1], s=0.9 + 0.1 * clamp(q), ang=8 * (1 - p), sx=sx, sy=sy)
    burst(fr, t, HIT, W / 2, H / 2, STARS, 600, star=True)
    if 0 <= d < 0.22:
        a = 1 - d / 0.22; fr += (255 - fr) * a * 0.85
    return shake(fr, t, [(HIT, 40)]), t

def sfx(path, hits, whooshes, sparkle):
    n = int(DUR * SR); x = np.zeros(n)
    def add(t0, s):
        i = int(t0 * SR); m = min(len(s), n - i); x[i:i + m] += s[:m]
    g = np.random.default_rng(3)
    for t0, amp in hits:
        t = np.arange(int(1.2 * SR)) / SR
        f = 45 + 110 * np.exp(-t * 14); ph = 2 * np.pi * np.cumsum(f) / SR
        noise = np.convolve(g.standard_normal(len(t)), np.ones(24) / 24, 'same')
        add(t0, amp * (np.sin(ph) * np.exp(-t * 4.5) + 1.6 * noise * np.exp(-t * 16) + 0.5 * noise * np.exp(-t * 4)))
    for t0, t1 in whooshes:
        m = int((t1 - t0) * SR); u = np.linspace(0, 1, m)
        noise = np.convolve(g.standard_normal(m), np.ones(8) / 8, 'same')
        add(t0, 0.55 * noise * u ** 2 * np.minimum(1, (1 - u) * 20))
    for k, fq in enumerate((1047, 1319, 1568, 2093)):
        t = np.arange(int(0.8 * SR)) / SR
        add(sparkle + 0.08 * k, 0.11 * np.sin(2 * np.pi * fq * t) * np.exp(-t * 6))
    x = np.tanh(x * 0.9); x *= 0.85 / max(1e-6, np.abs(x).max())
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())

def render(name, fn, hits, whooshes, sparkle):
    wav = os.path.join(HERE, name + '.wav'); sfx(wav, hits, whooshes, sparkle)
    out = os.path.join(HERE, name + '.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav,
                          '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', out], stdin=subprocess.PIPE)
    for f in range(int(DUR * FPS)):
        fr, _ = fn(f / FPS)
        p.stdin.write(np.clip(fr + 0.5, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait(); print(name, 'ok')

if __name__ == '__main__':
    render('수련회_A_로고쾅', fa, [(0.55, 1.0), (1.85, 0.25)], [(0.1, 0.56), (1.1, 1.75)], 0.75)
    render('수련회_B_배돌진', fb, [(0.75, 0.9), (1.45, 0.8)], [(0.1, 0.76), (1.15, 1.46)], 1.6)
    render('수련회_C_충돌번쩍', fc, [(0.6, 1.1)], [(0.05, 0.61)], 0.8)
