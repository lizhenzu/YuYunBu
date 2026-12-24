# 인트로 앞 5초 카운트다운 시안 3종:  python timer_mock.py   → timer_A_ring.mp4, timer_B_film.mp4, timer_C_stars.mp4
import numpy as np, cv2, math, subprocess, wave, os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FD = os.path.join(HERE, 'fonts')
S = int(os.environ.get('YB_SCALE', '1')); W, H, FPS, DUR = 960 * S, 540 * S, 30, 5.0; GOLD = (232, 198, 122); NAVY_T = np.array([14, 22, 38], np.float32); NAVY_B = np.array([24, 38, 62], np.float32)
def font(n, s): return ImageFont.truetype(os.path.join(FD, n), int(s * S))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG = NAVY_T + (NAVY_B - NAVY_T) * (yy / H)[..., None]; BG = BG + (np.exp(-(((xx - W / 2) / (W * .55)) ** 2 + ((yy - H * .47) / (H * .5)) ** 2)) * 14)[..., None]
BG = (np.clip(BG, 0, 255) * (1 - .32 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2)[..., None]).astype(np.uint8)
def sm(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)
def back_out(x, k=2.0): x = min(1., max(0., x)); y = x - 1; return 1 + (k + 1) * y ** 3 + k * y ** 2
def text_layer(txt, fn, size, col):
    f = font(fn, size); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4))); bb = d0.textbbox((0, 0), txt, font=f, anchor='mm'); w, h = bb[2] - bb[0] + 60 * S, bb[3] - bb[1] + 60 * S
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(im).text((w // 2, h // 2), txt, font=f, fill=col + (255,), anchor='mm'); return np.array(im)
def put(fr, lay, cx, cy, a=1.0, sc=1.0):
    h, w = lay.shape[:2]
    if abs(sc - 1) > 1e-3: lay = cv2.resize(lay, (max(1, int(w * sc)), max(1, int(h * sc))), interpolation=cv2.INTER_LINEAR); h, w = lay.shape[:2]
    x, y = int(round(cx - w / 2)), int(round(cy - h / 2)); x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or a <= .002: return
    c = lay[y0 - y:y1 - y, x0 - x:x1 - x]; al = c[..., 3:4].astype(np.float32) / 255 * a; reg = fr[y0:y1, x0:x1].astype(np.float32); fr[y0:y1, x0:x1] = (reg * (1 - al) + c[..., :3] * al).astype(np.uint8)
FOOT = text_layer('잠실새내교회 유년부', 'Pretendard-Medium.otf', 17, (200, 210, 228))
def footer(fr, t):
    if not os.environ.get('YB_NOFOOT'): put(fr, FOOT, W - 100 * S, H - 26 * S, .85 * sm(t / .6))
def arc(fr, c, r, a0, a1, col, th, al=1.0):
    ov = fr.copy(); cv2.ellipse(ov, (int(c[0] * 16), int(c[1] * 16)), (int(r * 16), int(r * 16)), 0, a0, a1, col, th, cv2.LINE_AA, 4); return cv2.addWeighted(ov, al, fr, 1 - al, 0)
def circ(fr, c, r, col, th, al=1.0):
    ov = fr.copy(); cv2.circle(ov, (int(c[0] * 16), int(c[1] * 16)), int(r * 16), col, th, cv2.LINE_AA, 4); return cv2.addWeighted(ov, al, fr, 1 - al, 0)
NUM = {n: text_layer(str(n), 'Pretendard-ExtraBold.otf', 170, (255, 255, 255)) for n in range(1, 6)}
NUMG = {n: text_layer(str(n), 'Pretendard-ExtraBold.otf', 170, GOLD) for n in range(1, 6)}
def cnt(t): return 5 - min(4, int(t)), t - int(t)          # 남은 숫자, 그 초 안에서의 진행(0~1)
# ---- A: 금빛 링 (인트로와 같은 남색·금색, 차분) ----
def frameA(t):
    fr = BG.copy(); n, u = cnt(t); c = (W / 2, H * .47); R = 120 * S
    fr = circ(fr, c, R, (60, 78, 108), 2 * S, .9); fr = arc(fr, c, R, -90, -90 + 360 * sm(u * 1.0) if u < 1 else 270, GOLD, 4 * S)
    ang = math.radians(-90 + 360 * sm(u)); hx, hy = c[0] + R * math.cos(ang), c[1] + R * math.sin(ang)
    for rr, aa in ((14 * S, .10), (9 * S, .18), (5 * S, .35)): ov = fr.copy(); cv2.circle(ov, (int(hx * 16), int(hy * 16)), int(rr * 16), GOLD, -1, cv2.LINE_AA, 4); fr = cv2.addWeighted(ov, aa, fr, 1 - aa, 0)
    a = sm(u / .22) * (1 - sm((u - .8) / .2)); put(fr, NUM[n], c[0], c[1] + 4 * S, a, 1.18 - .18 * sm(u / .3))
    put(fr, text_layer('곧 시작해요', 'Pretendard-Bold.otf', 22, GOLD), W / 2, H * .87, .9 * sm(t / .8)); footer(fr, t); return fr
# ---- B: 필름 리더 (시계 방향으로 쓸고 지나가는 빛, 십자선) ----
ANG = (np.degrees(np.arctan2(yy - H * .47, xx - W / 2)) + 90) % 360
def frameB(t):
    fr = BG.copy(); n, u = cnt(t); c = (W / 2, H * .47); th = 360 * u
    m = np.clip((th - ANG) / 2.0 + .5, 0, 1) * (ANG < th + 2)       # 이미 쓸고 지나간 부분 살짝 밝게
    wed = (np.clip((th - ANG) / 1.5, 0, 1) * (1 - np.clip((th - ANG - 1) / 40, 0, 1)))[..., None] if u > 0 else 0
    fr = np.clip(fr.astype(np.float32) + (m[..., None] * 9 if u > 0 else 0) + (np.array([20, 18, 10], np.float32) * wed if u > 0 else 0), 0, 255).astype(np.uint8)
    cv2.line(fr, (0, int(c[1])), (W, int(c[1])), (70, 88, 118), 1, cv2.LINE_AA); cv2.line(fr, (int(c[0]), 0), (int(c[0]), H), (70, 88, 118), 1, cv2.LINE_AA)
    fr = circ(fr, c, 150, (210, 218, 232), 3); fr = circ(fr, c, 138, (210, 218, 232), 1)
    ang = math.radians(-90 + th); cv2.line(fr, (int(c[0]), int(c[1])), (int(c[0] + 150 * math.cos(ang)), int(c[1] + 150 * math.sin(ang))), GOLD, 2, cv2.LINE_AA)
    a = sm(u / .12) * (1 - sm((u - .88) / .12)); put(fr, NUM[n], c[0], c[1] + 4, a, 1.0)
    footer(fr, t); return fr
# ---- C: 별 카운트다운 (아이들용: 통 튀는 숫자 + 꺼지는 별 5개 + 출렁이는 파도) ----
PAL = {5: (255, 140, 120), 4: (255, 190, 90), 3: (120, 210, 150), 2: (110, 190, 255), 1: (190, 150, 255)}
def star(fr, c, r, col, al):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * .45; a_ = math.radians(-90 + i * 36); pts.append((int((c[0] + rr * math.cos(a_)) * 16), int((c[1] + rr * math.sin(a_)) * 16)))
    ov = fr.copy(); cv2.fillPoly(ov, [np.array(pts, np.int32)], col, cv2.LINE_AA, 4); return cv2.addWeighted(ov, al, fr, 1 - al, 0)
def frameC(t):
    fr = BG.copy(); n, u = cnt(t)
    for k, (amp, ph, col, al) in enumerate(((16, 0, (46, 70, 110), .55), (12, 1.7, (36, 58, 96), .8))):
        ys = H * (.80 + .03 * k) + amp * np.sin(xx[0] / 70 + t * 1.6 + ph); ov = fr.copy(); poly = np.vstack([np.stack([np.arange(W), ys], 1), [[W, H], [0, H]]]).astype(np.int32); cv2.fillPoly(ov, [poly], col, cv2.LINE_AA); fr = cv2.addWeighted(ov, al, fr, 1 - al, 0)
    for i in range(5):                                   # 별 5개: 지나간 숫자의 별은 어두워짐
        sx = W / 2 + (i - 2) * 70; on = (i + 1) <= n; pulse = 1 + (.12 * math.sin(u * math.pi) if i + 1 == n else 0)
        fr = star(fr, (sx, H * .76), 20 * pulse, (255, 214, 90) if on else (70, 84, 110), 1.0 if on else .8)
    c = (W / 2, H * .38); e = back_out(u / .35); r = 105 * (0.4 + .6 * e); col = PAL[n]
    a = sm(u / .12) * (1 - sm((u - .86) / .14)); ov = fr.copy(); cv2.circle(ov, (int(c[0] * 16), int(c[1] * 16)), int(r * 16), col, -1, cv2.LINE_AA, 4); fr = cv2.addWeighted(ov, .92 * a, fr, 1 - .92 * a, 0)
    put(fr, NUM[n], c[0], c[1] + 3, a, (0.4 + .6 * e) * 0.78); footer(fr, t); return fr
# ---- 소리: 초마다 '톡', 마지막 1에서 한 음 높게 ----
def sfx():
    SR = 44100; y = np.zeros(int(SR * DUR), np.float32)
    for i in range(5):
        f = 880 if i < 4 else 1320; n = int(SR * .12); tt = np.arange(n) / SR; s = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 38) * .55 + np.sin(2 * np.pi * f * 2 * tt) * np.exp(-tt * 60) * .15
        o = int(i * SR); y[o:o + n] += s.astype(np.float32)
    w = wave.open(os.path.join(HERE, 'tick.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767 * .8).astype(np.int16).tobytes()); w.close()
def render(fn, name):
    out = os.path.join(HERE, name); ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', os.path.join(HERE, 'tick.wav'),
        '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', out], stdin=subprocess.PIPE)
    for f in range(int(DUR * FPS)): ff.stdin.write(np.ascontiguousarray(fn(f / FPS)).tobytes())
    ff.stdin.close(); ff.wait(); print(name)
if __name__ == '__main__':
    sfx(); render(frameA, 'timer_A_링.mp4'); render(frameB, 'timer_B_필름.mp4'); render(frameC, 'timer_C_별.mp4')
