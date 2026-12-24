import os, sys, glob, math, subprocess, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ending_sketch as ES
W, H, FPS, S = ES.W, ES.H, 30, ES.S
T = 30.0; GOLD = (255, 211, 107)
fs = sorted(glob.glob(r'D:\Photo\2026_Temp_movie\FaceCrop\*.jp*g') + glob.glob(r'D:\Photo\2026_Temp_movie\FaceCrop\*.png'))
rs = np.random.RandomState(7); order = rs.permutation(len(fs)); fs = [fs[i] for i in order]
N = len(fs); R0 = 44
def mk(f):
    a = ES.avatar(f, R0); rgb = np.ascontiguousarray(a[..., :3]); cv2.circle(rgb, (R0, R0), R0 - 2, GOLD[::-1][::-1], 2, cv2.LINE_AA); a = a.copy(); a[..., :3] = rgb; return a
SP = [mk(f) for f in fs]
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def put(fr, sp, cx, cy, r, alpha):
    d = max(3, int(round(2 * r)))
    if alpha <= 0.003: return
    s = cv2.resize(sp, (d, d), interpolation=cv2.INTER_AREA); xt, yt = cx - d / 2.0, cy - d / 2.0; ix, iy = int(math.floor(xt)), int(math.floor(yt)); fx, fy = xt - ix, yt - iy
    big = cv2.copyMakeBorder(s, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0)); M = np.float32([[1, 0, fx], [0, 1, fy]])
    big = cv2.warpAffine(big, M, (d + 4, d + 4), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0)); ES.blit(fr, big, ix - 2 + (d + 4) / 2.0 + 0.001, iy - 2 + (d + 4) / 2.0 + 0.001, alpha)
SPK = np.random.RandomState(3).rand(70, 5)
def sparkles(fr, t, a=1.0):
    ov = fr.copy()
    for x, y, p, sp_, ph in SPK:
        al = (0.5 + 0.5 * math.sin(t * (0.6 + sp_) + ph * 6.28)) * 0.55 * a; cx = x * W + 12 * math.sin(t * 0.3 + ph * 9); cy = ((y + t * 0.012 * (0.4 + p)) % 1.0) * H
        cv2.circle(ov, (int(cx * 8), int(cy * 8)), int((1.0 + 1.6 * p) * 8 * S / 2 * 2), (255, 232, 175), -1, cv2.LINE_AA, 3); fr = cv2.addWeighted(ov, al * 0.6, fr, 1 - al * 0.6, 0); ov = fr.copy()
    return fr
def finale(fr, t, t0):
    a = sm((t - t0) / 1.4) * (1 - sm((t - (T - 1.8)) / 1.4))
    if a > 0.003:
        ES.blit(fr, ES.tlayer('같이 있어서 행복했어요.', 40, ES.XB, (255, 255, 255), 2), W / 2, H * 0.47, a)
        ES.blit(fr, ES.tlayer('2026 유년부', 20, ES.MED, ES.C_TEXT2, 4), W / 2, H * 0.47 + ES.sc(56), a * sm((t - t0 - 0.6) / 1.0))
    return fr
def base(t): return ES.BG.copy()
def fadeout(fr, t):
    k = sm((t - (T - 1.4)) / 1.4); return (fr.astype(np.float32) * (1 - k) + ES.BG.astype(np.float32) * k).astype(np.uint8) if k > 0 else fr
# ---------- A: 은하 소용돌이 ----------
def A_pos(i, t):
    r = 24 * S * math.sqrt(i + 1.5); ang = i * 2.39996 + 0.04 * t; return W / 2 + r * math.cos(ang) * 1.7, H / 2 + r * math.sin(ang) * 0.88
def frameA(t):
    fr = base(t); fr = sparkles(fr, t); dim = 1 - 0.68 * sm((t - 21.0) / 2.0)
    for i in range(N):
        u = (t - (1.0 + i * 0.16)) / 0.9
        if u <= 0: continue
        x, y = A_pos(i, t); r = (10 + 10 * math.sqrt(i) / 10.4) * S; put(fr, SP[i], x, y, r * (0.5 + 0.5 * sm(u)), sm(u) * dim)
    return fadeout(finale(fr, t, 23.0), t)
# ---------- B: 하트 ----------
def heart_pts():
    sc_ = 14.0 * S; cx, cy = W / 2, H * 0.46
    def inside(x, y):
        X, Y = x / 16.0, -(y - 0) / 16.0     # Y 위로 +
        return (X * X + Y * Y - 1) ** 3 - X * X * Y ** 3 <= 0
    best = None
    for s in np.arange(70, 30, -0.5):
        pts = []; sp = s * S / 1.0
        for row in range(-30, 31):
            for col in range(-30, 31):
                x = (col + 0.5 * (row % 2)) * sp; y = row * sp * 0.866
                u, v = x / (sc_ * 1.0), y / (sc_ * 1.0)
                if inside(u * 1.0, v * 1.0 * 0 + (-v)): pass
        break
    # 간단하고 확실한 방식: 하트 매개곡선 안쪽을 격자로 채움
    def hx(x, y):
        k_ = 165.0 * S; X = x / k_; Y = -y / k_ + 0.135
        return (X * X + Y * Y - 1) ** 3 - X * X * Y ** 3 <= 0
    for s in np.arange(72, 30, -0.5):
        sp = s * S / 1.2; pts = []
        for row in range(-12, 13):
            for col in range(-14, 15):
                x = (col + 0.5 * (row % 2)) * sp; y = row * sp * 0.866
                if hx(x, y): pts.append((cx + x, cy + y))
        if len(pts) >= N: best = (pts, sp); break
    pts, sp = best; pts = sorted(pts, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)[:N]; return pts, sp
HP, HSP = heart_pts()
HORD = sorted(range(N), key=lambda i: -HP[i][1] + np.random.RandomState(i).rand() * 14)
HRANK = {i: k for k, i in enumerate(HORD)}
def frameB(t):
    fr = base(t); fr = sparkles(fr, t); dim = 1 - 0.55 * sm((t - 21.0) / 2.0)
    gl = 0.5 + 0.5 * sm((t - 12) / 8)
    for i in range(N):
        u = (t - (1.0 + HRANK[i] * 0.15)) / 0.9
        if u <= 0: continue
        x, y = HP[i]; put(fr, SP[i], x, y, HSP * 0.46 * (0.5 + 0.5 * sm(u)), sm(u) * dim)
    return fadeout(finale(fr, t, 23.0), t)
# ---------- C: 얼굴 격자 + 빛이 훑고 지나감 ----------
COLS, ROWS = 14, 8; CELL = min(W / COLS, H / ROWS) * 0.98
def frameC(t):
    fr = base(t); fr = sparkles(fr, t); dim = 1 - 0.7 * sm((t - 21.0) / 2.0); k = 0
    for row in range(ROWS):
        for col in range(COLS):
            idx = row * COLS + col; x = W / 2 + (col - (COLS - 1) / 2) * CELL; y = H / 2 + (row - (ROWS - 1) / 2) * CELL
            tt = 1.0 + (col * 0.55 + row * 0.9) * 0.62; u = (t - tt) / 1.0
            if idx >= N:
                if u > 0: ov = fr.copy(); cv2.circle(ov, (int(x * 8), int(y * 8)), int(3 * S * 8), GOLD[::-1][::-1], -1, cv2.LINE_AA, 3); fr = cv2.addWeighted(ov, 0.5 * sm(u) * dim, fr, 1 - 0.5 * sm(u) * dim, 0)
                continue
            if u <= 0: continue
            bright = 1.0
            sw = (t - 11.0) / 7.0
            if 0 <= sw <= 1.0: d = abs((col / COLS + row / ROWS * 0.5) / 1.5 - sw * 1.1 + 0.1); bright = 1.0 + 0.0
            put(fr, SP[idx], x, y, CELL * 0.43 * (0.6 + 0.4 * sm(u)), sm(u) * dim)
    # 빛 띠
    sw = (t - 11.0) / 7.0
    if 0 <= sw <= 1.0:
        bx = W * (-0.2 + 1.4 * sw); band = np.exp(-((np.arange(W, dtype=np.float32) - bx) / (W * 0.10)) ** 2)[None, :, None] * 0.22 * np.sin(np.pi * sw)
        fr = np.clip(fr.astype(np.float32) + band * np.array([255, 226, 160], np.float32), 0, 255).astype(np.uint8)
    return fadeout(finale(fr, t, 23.0), t)
FR = {'A': frameA, 'B': frameB, 'C': frameC}
if __name__ == '__main__':
    for k in sys.argv[1]:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', f'end3_{k}_silent.mp4'], stdin=subprocess.PIPE)
        for f in range(int(T * FPS)): p.stdin.write(np.ascontiguousarray(FR[k](f / FPS)).tobytes())
        p.stdin.close(); p.wait(); print('done', k, N, file=sys.stderr)
