import os, subprocess, glob, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
os.chdir(r'D:\Photo\2026_Temp_movie\최종_5단계')
W, H, FPS, SR = 1920, 1080, 30, 48000
FD = os.path.dirname(glob.glob('**/Pretendard-ExtraBold.otf', recursive=True)[0])
def font(n, s): return ImageFont.truetype(os.path.join(FD, n), s)
def ff_raw(args): return subprocess.run(['ffmpeg', '-v', 'error'] + args + ['-'], capture_output=True, check=True).stdout
V7 = 'out/유년부_1년회고_5단계_v7_1080p.mp4'
def grab(t): return np.frombuffer(ff_raw(['-ss', str(t), '-i', V7, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24']), np.uint8).reshape(H, W, 3).astype(np.float32)
EV = [('겨울성경학교', '2월 27일 – 3월 1일', (150, 215, 255), 60.3, 66.3, r'D:\Photo\mp3\mp3_ccm\2024_내가바로교회에요.mp3', 2.5, 0.75),
      ('여름수련회', '7월 31일 – 8월 2일', (255, 205, 70), 189.9, 196.0, r'C:\Users\USER\Downloads\2026 여름성경학교 유초등부 주제곡 [LLrGPCuzcUs].mp3', 10.0, 1.0)]
BEFORE, TITLE = 0.7, 3.2; HIT = BEFORE + 0.75; END = BEFORE + TITLE; LEN = END + 2.0
def layer(text, size, color, stroke=0, weight='Pretendard-ExtraBold.otf'):
    f = font(weight, size); l, t, r, b = f.getbbox(text, stroke_width=stroke); p = 30
    im = Image.new('RGBA', (r - l + 2 * p, b - t + 2 * p), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((p - l, p - t), text, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=(30, 30, 45, 255))
    return np.asarray(im).astype(np.float32)
def put(fr, L, cx, cy, sc=1.0, a=1.0, ang=0.0):
    if a <= 0.003 or sc <= 0.01: return
    h, w = L.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, sc); M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    x0, y0 = max(0, int(cx - w * sc * 0.75)), max(0, int(cy - max(h, w * 0.3) * sc * 0.9)); x1, y1 = min(W, int(cx + w * sc * 0.75) + 1), min(H, int(cy + max(h, w * 0.3) * sc * 0.9) + 1)
    if x1 <= x0 or y1 <= y0: return
    M[0, 2] -= x0; M[1, 2] -= y0
    o = cv2.warpAffine(L, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
    al = o[..., 3:] / 255 * a; fr[y0:y1, x0:x1] = fr[y0:y1, x0:x1] * (1 - al) + o[..., :3] * al
def clamp(x): return max(0.0, min(1.0, x))
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x): x = clamp(x) - 1; return 1 + 2.7 * x ** 3 + 1.7 * x ** 2
def glow_add(fr, pts, blur):
    g = np.zeros((H // 4, W // 4, 3), np.float32)
    for x, y, r, c in pts: cv2.circle(g, (int(x / 4), int(y / 4)), max(1, int(r / 4)), [float(v) for v in c], -1, cv2.LINE_AA)
    if blur: g = g + cv2.GaussianBlur(g, (0, 0), blur) * 1.6
    fr += cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
rng = np.random.default_rng(7)
PART = [(rng.uniform(0, 2 * math.pi), rng.uniform(300, 1500), rng.uniform(4, 12), rng.uniform(0.6, 1.4)) for _ in range(150)]
def burst(fr, u, col, cy):
    if not 0 <= u < 1.4: return
    pts = []
    for i, (an, v, r, life) in enumerate(PART):
        if u > life: continue
        d = v * (1 - math.exp(-3 * u)) / 3 * 1.6; c = col if i % 3 else (255, 255, 255)
        pts.append((W / 2 + math.cos(an) * d * 1.3, cy + math.sin(an) * d * 0.75 + 220 * u * u, r * (1 - u / life), c))
    glow_add(fr, pts, 1.5)
def title_frame(style, ev, u):
    name, date, col = ev[:3]; h = u - 0.75; fr = np.zeros((H, W, 3), np.float32); cy = H * 0.45
    if style == 'A':   # 쾅: 앞에서 날아와 박힘 + 흔들림, 섬광, 충격파
        big = layer_cache(name, col)
        if h < 0:
            x = clamp((u - 0.15) / 0.60)
            for k, al in ((0.10, 0.12), (0.05, 0.25), (0.0, 1.0)):
                xx = clamp(x - k); put(fr, big, W / 2, cy, 1 + 7 * (1 - xx ** 3), al * smooth(x * 3), -8 * (1 - xx))
        else:
            sq = math.exp(-9 * h) * math.cos(28 * h)
            put(fr, big, W / 2, cy, 1 - 0.09 * sq)
            rr = 1500 * (1 - math.exp(-4 * h))
            if h < 0.8:
                ring = np.zeros((H // 4, W // 4, 3), np.float32)
                cv2.ellipse(ring, (W // 8, int(cy // 4)), (int(rr / 4) + 1, int(rr / 7) + 1), 0, 0, 360, [float(v) * (1 - h / 0.8) for v in col], max(1, int(10 * (1 - h))), cv2.LINE_AA)
                fr += cv2.resize(cv2.GaussianBlur(ring, (0, 0), 1.2), (W, H))
            burst(fr, h, col, cy)
    elif style == 'B':   # 휙: 글자가 하나씩 날아와 붙음 + 잔상, 빛줄기
        f = font('Pretendard-ExtraBold.otf', 210); widths = [f.getlength(c) for c in name]; tot = sum(widths) + 8 * (len(name) - 1); x = (W - tot) / 2
        pts = []
        for i, c in enumerate(name):
            tx = x + widths[i] / 2; x += widths[i] + 8
            t1 = 0.75 - 0.06 * (len(name) - 1 - i); q = clamp((u - (t1 - 0.32)) / 0.32)
            if u < t1 - 0.32: continue
            L = layer_cache(c, col, 210); side = -1 if i % 2 == 0 else 1
            sx, sy = tx + side * 1300, cy + (-520 if i % 3 == 0 else 520 if i % 3 == 1 else 0)
            for k, al in ((0.24, 0.10), (0.16, 0.2), (0.08, 0.35), (0.0, 1.0)):
                e = clamp(q - k) ** 2; 
                if k and q >= 1: continue
                put(fr, L, sx + (tx - sx) * e, sy + (cy - sy) * e, 1 + 0.18 * math.exp(-12 * max(0, u - t1)) * (q >= 1), al, side * 40 * (1 - e))
            s = u - t1
            if 0 <= s < 0.35:
                for k in range(10):
                    an = k * 0.628 + i; d = 90 + 420 * s
                    pts.append((tx + math.cos(an) * d, cy + math.sin(an) * d, 9 * (1 - s / 0.35), (255, 255, 255) if k % 2 else col))
        if pts: glow_add(fr, pts, 1.2)
        if 0.15 < h < 0.85:   # 글자 위를 훑는 빛
            xs = -300 + (W + 600) * (h - 0.15) / 0.7; gx = np.exp(-((np.arange(W)[None, :] + (np.arange(H)[:, None] - cy) * 0.5 - xs) / 60.0) ** 2)
            lum = np.clip(fr.max(axis=2) / 200, 0, 1); fr += (gx * lum * 180)[..., None]
    else:   # 모아짐: 빛 조각이 모여 글자가 되고 터짐
        L = layer_cache(name, col); lh, lw = L.shape[:2]
        ys, xs = np.nonzero(L[..., 3] > 128); idx = np.random.default_rng(3).choice(len(ys), 1300, replace=False); g = np.random.default_rng(5)
        if h < 0.12:
            q = smooth(u / 0.75); pts = []
            sa = g.uniform(0, 2 * math.pi, len(idx)); sr = g.uniform(500, 1300, len(idx))
            for k, i in enumerate(idx):
                tx, ty = W / 2 - lw / 2 + xs[i], cy - lh / 2 + ys[i]; an = sa[k] + 2.5 * (1 - q); d = sr[k] * (1 - q) ** 1.5
                pts.append((tx + math.cos(an) * d, ty + math.sin(an) * d, 5 + 3 * (1 - q), col if k % 4 else (255, 255, 255)))
            glow_add(fr, pts, 0.8); fr *= 1 - smooth(h / 0.12)
        if h >= 0:
            a = smooth(h / 0.1); put(fr, L, W / 2, cy, 1 + 0.12 * math.exp(-8 * h) + 0.015 * h, a)
            halo = cv2.GaussianBlur(cv2.resize(fr, (W // 4, H // 4)), (0, 0), 12)
            fr += cv2.resize(halo, (W, H)) * (2.2 * math.exp(-4 * h) + 0.35)
            burst(fr, h, col, cy)
    if h >= 0:
        p = back((h - 0.18) / 0.35)
        put(fr, layer_cache(date, (235, 238, 248), 64, 'Pretendard-Bold.otf'), W / 2, H * 0.66 + 40 * (1 - p), 1.0, smooth((h - 0.18) / 0.25))
        lw = int(360 * smooth((h - 0.1) / 0.4))
        if lw: cv2.rectangle(fr, (W // 2 - lw, int(H * 0.595)), (W // 2 + lw, int(H * 0.595) + 6), [float(v) for v in col], -1)
        k = math.exp(-14 * h); fr += 255 * 0.85 * k
        if style == 'A' and h < 0.5:
            amp = 38 * math.exp(-8 * h); M = np.float32([[1, 0, amp * math.sin(95 * h)], [0, 1, amp * math.cos(77 * h)]]); fr = cv2.warpAffine(fr, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    return fr
_C = {}
def layer_cache(t, col, size=250, weight='Pretendard-ExtraBold.otf'):
    k = (t, col, size, weight)
    if k not in _C: _C[k] = layer(t, size, col, 6 if size > 100 else 0, weight)
    return _C[k]
def sfx(style, total):
    a = np.zeros(int(total * SR), np.float32); g = np.random.default_rng(1)
    def add(t, x):
        i = int(t * SR); n = min(len(x), len(a) - i); a[i:i + n] += x[:n]
    def whoosh(dur, amp):
        n = int(dur * SR); x = g.standard_normal(n).astype(np.float32); x = np.convolve(x, np.ones(12) / 12, 'same'); env = np.linspace(0, 1, n) ** 2.5; return (x * env * amp).astype(np.float32)
    t = np.arange(int(1.1 * SR)) / SR
    boom = (np.sin(2 * math.pi * (45 * t + 40 * (1 - np.exp(-12 * t)) / 12)) * np.exp(-4 * t) * 0.85 + g.standard_normal(len(t)) * np.exp(-35 * t) * 0.35).astype(np.float32)
    if style == 'A': add(HIT - 0.6, whoosh(0.6, 0.9)); add(HIT, boom)
    elif style == 'B':
        for i in range(5):
            th = HIT - 0.06 * (4 - i); add(th - 0.25, whoosh(0.25, 0.45))
            tt = np.arange(int(0.12 * SR)) / SR; add(th, (np.sin(2 * math.pi * (380 + 70 * i) * tt) * np.exp(-40 * tt) * 0.4).astype(np.float32))
        add(HIT, boom * 0.7)
    else:
        n = int(0.75 * SR); tt = np.arange(n) / SR; add(HIT - 0.75, (np.sin(2 * math.pi * (300 * tt + 600 * tt ** 2)) * (tt / 0.75) ** 2 * 0.25).astype(np.float32) + whoosh(0.75, 0.4)); add(HIT, boom * 0.8)
        for k, f0 in enumerate((1047, 1319, 1568, 2093)):
            tt = np.arange(int(0.9 * SR)) / SR; add(HIT + 0.05 * k, (np.sin(2 * math.pi * f0 * tt) * np.exp(-5 * tt) * 0.13).astype(np.float32))
    return a
def music(ev):
    path, ss, gain = ev[5:8]; dur = LEN - HIT
    x = np.frombuffer(ff_raw(['-ss', str(ss), '-i', path, '-t', str(dur), '-ac', '2', '-ar', str(SR), '-f', 'f32le']), np.float32).reshape(-1, 2).copy()
    x *= 0.16 / (np.sqrt((x ** 2).mean()) + 1e-9) * gain
    n = int(0.02 * SR); x[:n] *= np.linspace(0, 1, n)[:, None]; n = int(0.5 * SR); x[-n:] *= np.linspace(1, 0, n)[:, None]
    return x
NAMES = {'A': 'A_쾅', 'B': 'B_휙', 'C': 'C_모아짐'}
pics = [(grab(e[3]), grab(e[4])) for e in EV]
for style in 'ABC':
    out = f'out/시안/행사시작_{NAMES[style]}.mp4'; tmp_a = f'out/시안/_{style}.f32'
    au = []
    for ev in EV:
        a = np.repeat(sfx(style, LEN)[:, None], 2, axis=1); m = music(ev); i = int(HIT * SR); m = m[:len(a) - i]; a[i:i + len(m)] += m; au.append(a)
    a = np.concatenate(au); a *= min(1.0, 0.89 / np.abs(a).max()); a.astype(np.float32).tofile(tmp_a)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', tmp_a,
                          '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for k, ev in enumerate(EV):
        before, after = pics[k]
        for i in range(int(round(LEN * FPS))):
            t = i / FPS
            if t < BEFORE: fr = before * (1 - smooth((t - 0.35) / 0.35))
            elif t < END:
                u = t - BEFORE; fr = title_frame(style, ev, u)
                if u > TITLE - 0.25:
                    q = smooth((u - (TITLE - 0.25)) / 0.25); M = cv2.getRotationMatrix2D((W / 2, H * 0.45), 0, 1 + 1.5 * q); fr = cv2.warpAffine(fr, M, (W, H)) * (1 - q)
            else:
                q = smooth((t - END) / 0.3); M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1.06 - 0.06 * q); fr = cv2.warpAffine(after, M, (W, H)) * q
            p.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
            if k == 1 and i == int((HIT + 0.6) * FPS): cv2.imwrite(os.path.join(os.path.dirname(__file__), f'ts_{style}.png'), cv2.cvtColor(np.clip(fr, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
            if k == 1 and i == int((HIT - 0.15) * FPS): cv2.imwrite(os.path.join(os.path.dirname(__file__), f'tf_{style}.png'), cv2.cvtColor(np.clip(fr, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
    p.stdin.close(); p.wait(); os.remove(tmp_a); print(out, p.returncode)
ims = [cv2.resize(cv2.imread(os.path.join(os.path.dirname(__file__), f'{p}_{s}.png')), (640, 360)) for s in 'ABC' for p in ('tf', 'ts')]
cv2.imwrite(os.path.join(os.path.dirname(__file__), 'ts_grid.png'), np.vstack([np.hstack(ims[i:i + 2]) for i in (0, 2, 4)]))
