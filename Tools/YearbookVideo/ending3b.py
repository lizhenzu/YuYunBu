import os
import sys, math, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ending3 as E
from ending3 import ES, W, H, S, N, SP, put, sm, sparkles, GOLD
T = 38.0; FPS = 30; CX, CY = W / 2, H / 2
def pos(i, t):
    r = 24.5 * S * math.sqrt(i + 1.5); ang = i * 2.39996 + 0.04 * t; return CX + r * math.cos(ang) * 1.7, CY + r * math.sin(ang) * 0.95
def rad(i): return (13 + 9 * math.sqrt(i) / 10.4) * S          # 이전보다 조금 크게
def build_alpha(i, t): return sm((t - (1.0 + i * 0.13)) / 0.9)
def build_scale(i, t): return 0.5 + 0.5 * sm((t - (1.0 + i * 0.13)) / 0.9)
def glow(fr, cx, cy, sigma, strength, col=(255, 226, 160)):
    s = int(sigma * 3.2) * 2 + 1; y, x = np.mgrid[0:s, 0:s].astype(np.float32); d2 = ((x - s // 2) ** 2 + (y - s // 2) ** 2) / (sigma ** 2); g = np.exp(-d2) * strength
    x0, y0 = int(cx - s // 2), int(cy - s // 2); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + s), min(H, y0 + s)
    if xb <= xa or yb <= ya: return fr
    gg = g[ya - y0:yb - y0, xa - x0:xb - x0, None]; reg = fr[ya:yb, xa:xb].astype(np.float32); fr[ya:yb, xa:xb] = np.clip(reg + gg * np.array(col, np.float32), 0, 255).astype(np.uint8); return fr
def line(fr, t, ts, te, txt, size=40, col=(255, 255, 255), y=0.47, band=False):
    a = sm((t - ts) / 0.9) * (1 - sm((t - te) / 0.9))
    if a > 0.003:
        if band:
            ov = fr.copy(); cv2.rectangle(ov, (0, int(H * y - ES.sc(54))), (W, int(H * y + ES.sc(54))), (8, 14, 26), -1); k = 0.62 * a; fr = cv2.addWeighted(ov, k, fr, 1 - k, 0)
        ES.blit(fr, ES.tlayer(txt, size, ES.XB, col, 2), W / 2, H * y, a)
    return fr
LINES = [('같이 있어서 행복했어요.', 24.6, 27.4), ('우리 이야기는 계속돼요.', 28.3, 30.8), ('2027년에 또 만나요!', 31.7, 33.6), ('끝까지 봐 줘서 고마워요.', 34.5, 36.9)]
def fade_end(fr, t):
    k = sm((t - (T - 1.2)) / 1.2); return (fr.astype(np.float32) * (1 - k) + ES.BG.astype(np.float32) * k).astype(np.uint8) if k > 0 else fr
def faces_normal(fr, t):
    for i in range(N):
        a = build_alpha(i, t)
        if a <= 0: continue
        x, y = pos(i, t); put(fr, SP[i], x, y, rad(i) * build_scale(i, t), a)
    return fr
# ---- 1: 빛으로 모인다 ----
def frame1(t):
    fr = ES.BG.copy(); fr = sparkles(fr, t)
    T0 = 19.0
    for i in range(N):
        a = build_alpha(i, t)
        if a <= 0: continue
        x, y = pos(i, t); e = sm((t - T0 - (1 - i / N) * 1.4) / 2.8); x += (CX - x) * e; y += (CY - y) * e; r = rad(i) * build_scale(i, t) * (1 - 0.8 * e)
        put(fr, SP[i], x, y, r, a * (1 - sm((e - 0.9) / 0.1)))
    og = sm((t - 20.5) / 3.5) * (1 - sm((t - 25.5) / 2.0))
    if og > 0.003: fr = glow(fr, CX, CY, 20 * S + 60 * S * sm((t - 21) / 4), 0.9 * og); fr = ES.dot(fr, CX, CY, 6 * S, og)
    for tx, ts, te in LINES: fr = line(fr, t, ts, te, tx, 40 if '2027' not in tx else 46, (255, 255, 255) if '2027' not in tx else (255, 211, 107))
    return fade_end(fr, t)
# ---- 2: 별처럼 하늘로 떠오른다 ----
def frame2(t):
    fr = ES.BG.copy(); fr = sparkles(fr, t, 1.0 + 0.6 * sm((t - 21) / 4)); T0 = 19.0
    for i in range(N):
        a = build_alpha(i, t)
        if a <= 0: continue
        x, y = pos(i, t); u = (t - T0 - i * 0.03) / 3.5; e = sm(u)
        y -= 70 * S * e * e; x += 8 * S * math.sin(i + t * 0.5) * e; r = rad(i) * build_scale(i, t) * (1 - 0.55 * e)
        put(fr, SP[i], x, y, r, a * (1 - e))
        if 0 < u < 1.0: fr = glow(fr, x, y, 5 * S, 0.25 * math.sin(math.pi * u))
    for tx, ts, te in LINES: fr = line(fr, t, ts, te, tx, 40 if '2027' not in tx else 48, (255, 255, 255) if '2027' not in tx else (255, 211, 107))
    return fade_end(fr, t)
# ---- 3: 얼굴은 그대로, 글자가 띠로 나오고 마지막에 물결처럼 환하게 ----
def frame3(t):
    fr = ES.BG.copy(); fr = sparkles(fr, t); gl = sm((t - 19) / 4) * (1 - 0.4 * sm((t - 33) / 2))
    if gl > 0.003: fr = glow(fr, CX, CY, 260 * S, 0.22 * gl, (255, 226, 160))
    for i in range(N):
        a = build_alpha(i, t)
        if a <= 0: continue
        x, y = pos(i, t); w = 1.0 + 0.16 * math.sin(math.pi * min(1, max(0, (t - 33.2 - i * 0.012) / 1.3))); put(fr, SP[i], x, y, rad(i) * build_scale(i, t) * w, a)
    for tx, ts, te in LINES: fr = line(fr, t, ts, te, tx, 40 if '2027' not in tx else 46, (255, 255, 255) if '2027' not in tx else (255, 211, 107), band=True)
    return fade_end(fr, t)
FR = {'1': frame1, '2': frame2, '3': frame3}
if __name__ == '__main__':
    for k in sys.argv[1]:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', f'end4_{k}_silent.mp4'], stdin=subprocess.PIPE)
        for f in range(int(T * FPS)): p.stdin.write(np.ascontiguousarray(FR[k](f / FPS)).tobytes())
        p.stdin.close(); p.wait(); print('done', k, file=sys.stderr)
