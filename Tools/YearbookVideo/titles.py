import os
import sys, math, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ending_sketch as ES
W, H, S, FPS = ES.W, ES.H, ES.S, 30; TT = 6.0; CX, CY = W / 2, H / 2; GOLD = (255, 211, 107)
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
L1 = ES.tlayer('믿음의 항해', 74, ES.XB, (255, 255, 255), 3); L2 = ES.tlayer('2026', 46, ES.XB, GOLD, 12)
Y1, Y2 = H * 0.43, H * 0.43 + ES.sc(82)
def place(mask_rgba, cx, cy):
    m = np.zeros((H, W), np.uint8); h, w = mask_rgba.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h); m[ya:yb, xa:xb] = mask_rgba[ya - y0:yb - y0, xa - x0:xb - x0, 3]; return m
MASK = np.maximum(place(L1, W / 2, Y1), place(L2, W / 2, Y2))
ys, xs = np.nonzero(MASK > 110); rs = np.random.RandomState(11); K = 7000; j = rs.choice(len(xs), K, replace=len(xs) < K); TX, TY = xs[j].astype(np.float32), ys[j].astype(np.float32)
R_ = rs.rand(K).astype(np.float32); N_ = rs.randn(K).astype(np.float32); N2 = rs.randn(K).astype(np.float32); DL = (rs.rand(K) * 0.55).astype(np.float32); PH = (rs.rand(K) * 6.28).astype(np.float32)
def put_text(fr, a, blur=0.0, y1=0, y2=0, a2=None):
    for lay, cy, aa in ((L1, Y1 + y1, a), (L2, Y2 + y2, a if a2 is None else a2)):
        if aa <= 0.003: continue
        l = lay
        if blur > 0.5: l = cv2.copyMakeBorder(lay, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0)); l = cv2.GaussianBlur(l, (0, 0), blur)
        ES.blit(fr, l, W / 2, cy, aa)
    return fr
def particles(fr, x, y, a, tcol):
    A, C = ES.bsplat(x, y, np.full(len(x), a, np.float32), tcol.astype(np.float32)); A = np.clip(A, 0, 1)
    return np.clip(fr.astype(np.float32) * (1 - A[..., None]) + C, 0, 255).astype(np.uint8)
def gather_in(fr, t, t0, dur, amp=26, src=None):
    sx, sy = (CX + N_ * 4, CY + N2 * 4) if src is None else src
    e = np.array([sm((t - t0 - d) / dur) for d in DL]); mv = e > 0
    if not mv.any(): return fr
    em = e[mv]; sw = np.sin(np.pi * em); x = sx[mv] + (TX[mv] - sx[mv]) * em + amp * S * sw * np.sin(PH[mv] + 4 * em); y = sy[mv] + (TY[mv] - sy[mv]) * em + amp * S * sw * np.cos(PH[mv] + 3 * em)
    k = em[:, None]; col = np.array([255, 226, 160], np.float32) * (1 - k) + np.array([255, 255, 255], np.float32) * k
    return particles(fr, x, y, 0.85 * (1 - sm((t - t0 - dur - 0.7) / 0.5)), col)
def gather_out(fr, t, t0, dur):
    e = np.array([sm((t - t0 - d) / dur) for d in DL]); mv = e > 0
    if not mv.any(): return fr
    em = e[mv]; sw = np.sin(np.pi * em); x = TX[mv] + (CX - TX[mv]) * em + 22 * S * sw * np.sin(PH[mv] + 4 * em); y = TY[mv] + (CY - TY[mv]) * em + 22 * S * sw * np.cos(PH[mv] + 3 * em)
    k = em[:, None]; col = np.array([255, 255, 255], np.float32) * (1 - k) + np.array([255, 226, 160], np.float32) * k
    return particles(fr, x, y, 0.85 * sm(0.1 + 1.0) * (1 - sm((t - t0 - dur - 0.7) / 0.5)), col)
def end_dot(fr, t, t0):
    a = sm((t - t0) / 0.6); return ES.dot(fr, CX, CY, 2.4 * S + 3.6 * S * sm((t - t0) / 0.8), a) if a > 0.003 else fr
def stars(fr, t): return ES.__dict__.get('sparkles', lambda f, tt: f)(fr, t) if False else fr
# ---- 1: 점이 글자가 된다 ----
def f1(t):
    fr = ES.BG.copy()
    d0 = sm((t - 0.1) / 0.7) * (1 - sm((t - 1.0) / 0.5))
    if d0 > 0.003: fr = ES.dot(fr, CX, CY, 2.4 * S + 3 * S * sm(t / 0.8), d0)
    fr = gather_in(fr, t, 0.8, 1.9)
    ta = sm((t - 2.4) / 1.0) * (1 - sm((t - 4.3) / 0.5)); fr = put_text(fr, ta)
    fr = gather_out(fr, t, 4.3, 1.3); fr = end_dot(fr, t, 5.2); return fr
# ---- 2: 파도 위를 배가 지나가며 ----
def wave_y(x, t): return H * 0.70 + 9 * S * math.sin(2 * math.pi * (x / W * 1.4) - t * 0.9) + 4 * S * math.sin(2 * math.pi * (x / W * 3.1) + t * 0.5)
def boat(fr, x, y, ang, a):
    ov = fr.copy(); c, s_ = math.cos(ang), math.sin(ang); u = 11 * S
    def tp(px, py): return (int((x + (px * c - py * s_) * u) * 8), int((y + (px * s_ + py * c) * u) * 8))
    cv2.fillPoly(ov, [np.array([tp(-1.5, 0), tp(1.5, 0), tp(1.0, 0.7), tp(-1.0, 0.7)], np.int32)], (232, 198, 122), cv2.LINE_AA, 3)
    cv2.fillPoly(ov, [np.array([tp(-0.1, -0.2), tp(-0.1, -2.6), tp(1.2, -0.3)], np.int32)], (255, 255, 255), cv2.LINE_AA, 3)
    cv2.fillPoly(ov, [np.array([tp(-0.3, -0.2), tp(-0.3, -2.0), tp(-1.2, -0.3)], np.int32)], (255, 244, 214), cv2.LINE_AA, 3)
    return cv2.addWeighted(ov, a, fr, 1 - a, 0)
def f2(t):
    fr = ES.BG.copy(); wa = sm(t / 0.6) * (1 - sm((t - 4.6) / 0.9)); we = W * sm((t - 0.2) / 1.7)
    if wa > 0.003:
        xs_ = np.arange(0, int(we), 3); pts = np.array([[x * 8, wave_y(x, t) * 8] for x in xs_], np.int32)
        if len(pts) > 1:
            ov = fr.copy(); cv2.polylines(ov, [pts.reshape(-1, 1, 2)], False, GOLD[::-1][::-1], max(1, int(2 * S)), cv2.LINE_AA, 3); fr = cv2.addWeighted(ov, 0.8 * wa, fr, 1 - 0.8 * wa, 0)
        bx = W * (0.08 + 0.80 * sm((t - 0.9) / 4.2)); by = wave_y(bx, t); sl = (wave_y(bx + 4, t) - wave_y(bx - 4, t)) / 8.0
        if t > 0.9: fr = boat(fr, bx, by - 6 * S, math.atan(sl) * 0.8, wa * sm((t - 0.9) / 0.6))
    ta = sm((t - 1.4) / 1.6) * (1 - sm((t - 4.5) / 0.6)); fr = put_text(fr, ta, blur=14 * S * (1 - sm((t - 1.4) / 1.6)), a2=ta * sm((t - 2.6) / 1.0))
    fr = gather_out(fr, t, 4.5, 1.2); fr = end_dot(fr, t, 5.2); return fr
# ---- 3: 빛의 점이 글자를 써 내려간다 ----
def f3(t):
    fr = ES.BG.copy(); h1, w1 = L1.shape[:2]; x0 = W / 2 - w1 / 2 + ES.sc(18); x1 = W / 2 + w1 / 2 + ES.sc(30); ex = x0 + (x1 - x0) * sm((t - 0.5) / 2.4)
    ta = 1 - sm((t - 4.4) / 0.5)
    if t > 0.4 and ta > 0.003:
        lay = L1.copy(); cols = np.arange(w1, dtype=np.float32) + (W / 2 - w1 / 2); mk = np.clip((ex - cols) / 36.0, 0, 1)[None, :]; lay[..., 3] = (lay[..., 3].astype(np.float32) * mk).astype(np.uint8); ES.blit(fr, lay, W / 2, Y1, ta)
        da = sm((t - 0.4) / 0.4) * (1 - sm((t - 2.9) / 0.5))
        if da > 0.003: fr = ES.dot(fr, ex, Y1 + 8 * S * math.sin(t * 5), 4.2 * S, da, 1.3)
    for k, ch in enumerate('2026'):
        a = sm((t - (3.0 + 0.22 * k)) / 0.7) * ta
        if a > 0.003:
            lay = ES.tlayer(ch, 46, ES.XB, GOLD, 0); wch = lay.shape[1] - ES.sc(24); xs_ = W / 2 + (k - 1.5) * ES.sc(40); ES.blit(fr, lay, xs_, Y2, a)
    fr = gather_out(fr, t, 4.4, 1.2); fr = end_dot(fr, t, 5.2); return fr
FR = {'1': f1, '2': f2, '3': f3}
if __name__ == '__main__':
    for k in sys.argv[1]:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', f'title_{k}.mp4'], stdin=subprocess.PIPE)
        for f in range(int(TT * FPS)): p.stdin.write(np.ascontiguousarray(FR[k](f / FPS)).tobytes())
        p.stdin.close(); p.wait(); print('done', k, file=sys.stderr)
