# 마무리(5단계 배포판): 본문 상단 줄의 작은 얼굴 36명이 내려와 은하의 안쪽을 먼저 만들고, 나머지 얼굴이 이어서 합류 → 빛으로 모임 → 문구
#   body 의 마지막 LEAD 초와 겹쳐서 이어진다. te = 0 은 얼굴 36명이 자리 잡는 순간(내려오기가 끝나는 때).
import os, sys, glob, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ending_sketch as ES
W, H, S = ES.W, ES.H, ES.S; sm = ES.smooth; GOLD = (255, 211, 107)
LEAD = 3.2                      # 본문과 겹치는 내려오기 구간(초)
TEND = 38.0                     # te 기준 마무리 길이
CX, CY = W / 2, H / 2
SP = []; N = 0; START = []; NB = 36
def setup(body_files, slots):
    global SP, N, START
    rest = sorted(f for f in glob.glob(r'D:\Photo\2026_Temp_movie\FaceCrop\*.jp*g') + glob.glob(r'D:\Photo\2026_Temp_movie\FaceCrop\*.png') if f not in set(body_files) and ES.has_original(f))
    rs = np.random.RandomState(7); rest = [rest[i] for i in rs.permutation(len(rest))]; fs = list(body_files) + rest; R0 = 44
    def mk(f):
        a = ES.avatar(f, R0); rgb = np.ascontiguousarray(a[..., :3]); cv2.circle(rgb, (R0, R0), R0 - 2, GOLD, 2, cv2.LINE_AA); a = a.copy(); a[..., :3] = rgb; return a
    SP = [mk(f) for f in fs]; N = len(SP); START = list(slots)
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
def pos(i, t):
    r = 24.5 * S * math.sqrt(i + 1.5); ang = i * 2.39996 + 0.04 * t; return CX + r * math.cos(ang) * 1.7, CY + r * math.sin(ang) * 0.95
def rad(i): return (13 + 9 * math.sqrt(i) / 10.4) * S
FLY0, FLY_STAG, FLY_DUR = -LEAD + 0.30, 0.045, 1.55           # 내려오기: 얼굴마다 조금씩 늦게 출발
def fly_t0(i): return FLY0 + FLY_STAG * i
def fly_end(i): return fly_t0(i) + FLY_DUR
def build_t0(i): return 0.9 + (i - NB) * 0.12                  # 나머지 얼굴은 이어서 하나씩 합류
def pres(i, t):
    """(x, y, r, alpha) — 얼굴 i 가 t(te)에 있는 모양"""
    if i < NB:
        t0 = fly_t0(i)
        if t < t0: x, y = START[i]; return x, y, sc_(7.5), 1.0
        u = (t - t0) / FLY_DUR
        if u < 1.0:
            e = sm(u); x0, y0 = START[i]; x1, y1 = pos(i, fly_end(i)); cx_ = (x0 + x1) / 2 + (x0 - CX) * 0.25; cy_ = (y0 + y1) / 2 - 20 * S
            x = (1 - e) ** 2 * x0 + 2 * (1 - e) * e * cx_ + e * e * x1; y = (1 - e) ** 2 * y0 + 2 * (1 - e) * e * cy_ + e * e * y1
            return x, y, sc_(7.5) + (rad(i) - sc_(7.5)) * e, 1.0
        x, y = pos(i, t); return x, y, rad(i), 1.0
    a = sm((t - build_t0(i)) / 0.9)
    if a <= 0: return None
    x, y = pos(i, t); return x, y, rad(i) * (0.5 + 0.5 * a), a
def sc_(v): return v * S
def glow(fr, cx, cy, sigma, strength, col=(255, 226, 160)):
    s = int(sigma * 3.2) * 2 + 1; y, x = np.mgrid[0:s, 0:s].astype(np.float32); d2 = ((x - s // 2) ** 2 + (y - s // 2) ** 2) / (sigma ** 2); g = np.exp(-d2) * strength
    x0, y0 = int(cx - s // 2), int(cy - s // 2); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + s), min(H, y0 + s)
    if xb <= xa or yb <= ya: return fr
    gg = g[ya - y0:yb - y0, xa - x0:xb - x0, None]; reg = fr[ya:yb, xa:xb].astype(np.float32); fr[ya:yb, xa:xb] = np.clip(reg + gg * np.array(col, np.float32), 0, 255).astype(np.uint8); return fr
def line(fr, t, ts, te_, txt, size=40, col=(255, 255, 255), y=0.47):
    a = sm((t - ts) / 0.9) * (1 - sm((t - te_) / 0.9))
    if a > 0.003: ES.blit(fr, ES.tlayer(txt, size, ES.XB, col, 2), W / 2, H * y, a)
    return fr
LINES = [('같이 있어서 행복했어요.', 24.6, 27.4), ('우리 이야기는 계속돼요.', 28.3, 30.8), ('2027년에 또 만나요!', 31.7, 33.6), ('끝까지 봐 줘서 고마워요.', 34.5, 36.9)]
TG0 = 19.0
PERF = None                      # v11: (모듈, 시작 te)
SWEND = None                     # v9: 이 시각(te)에 얼굴이 가운데로 다 빨려 들어간다
def swirl(fr, te):
    """돌면서 가운데로 빨려들기 (잔상 3겹 + 가운데 빛)"""
    u = te - (SWEND - 2.0); ps = [(i, pres(i, te)) for i in range(N)]
    for k in (3, 2, 1, 0):
        p = min(1.0, max(0.0, (u - k * 0.05) / 2.0)); tmp = fr.copy()
        for i, q in ps:
            if q is None: continue
            x, y, r, a = q; ex, ey = (x - CX) / 1.7, (y - CY) / 0.95; d = math.hypot(ex, ey) * (1 - p ** 2.4); an = math.atan2(ey, ex) + 5.0 * p ** 2.2
            put(tmp, SP[i], CX + 1.7 * d * math.cos(an), CY + 0.95 * d * math.sin(an), r * (1 - 0.85 * p ** 1.6), a * (1 - sm((p - 0.9) * 10)))
        al = 1.0 if k == 0 else 0.22 * sm(p * 2); fr = cv2.addWeighted(tmp, al, fr, 1 - al, 0)
    core = sm((u - 0.8) / 1.2)
    if core > 0.01: fr = glow(fr, CX, CY, (20 + 40 * core) * S, 0.7 * core)
    return fr
def frame(te, base=None, w=1.0):
    """te: 마무리 시간(초). base: 본문 프레임(겹치는 구간에서만), w: 마무리 배경이 본문을 덮는 정도"""
    night = ES.BG.copy(); night = sparkles(night, te + LEAD, w)
    fr = night if base is None or w >= 0.999 else np.clip(base.astype(np.float32) * (1 - w) + night.astype(np.float32) * w, 0, 255).astype(np.uint8)
    if PERF is not None and te >= PERF[1]:
        me = sys.modules[__name__]
        return PERF[0].swirl(me, fr, te, PERF[1]) if te > SWEND - 2.0 else PERF[0].frame(me, fr, te, PERF[1])
    if SWEND is not None and te > SWEND - 2.0: return swirl(fr, te)
    for i in range(N):
        p = pres(i, te)
        if p is None: continue
        x, y, r, a = p
        if te > TG0:                                          # 빛으로 모인다
            e = sm((te - TG0 - (1 - i / N) * 1.4) / 2.8); x += (CX - x) * e; y += (CY - y) * e; r = r * (1 - 0.8 * e); a = a * (1 - sm((e - 0.9) / 0.1))
        put(fr, SP[i], x, y, r, a)
    og = sm((te - 20.5) / 3.5) * (1 - sm((te - 25.5) / 2.0))
    if og > 0.003: fr = glow(fr, CX, CY, 20 * S + 60 * S * sm((te - 21) / 4), 0.9 * og); fr = ES.dot(fr, CX, CY, 6 * S, og)
    for tx, ts, te_ in LINES: fr = line(fr, te, ts, te_, tx, 40 if '2027' not in tx else 46, (255, 255, 255) if '2027' not in tx else (255, 211, 107))
    k = sm((te - (TEND - 1.2)) / 1.2)
    if k > 0: fr = (fr.astype(np.float32) * (1 - k) + ES.BG.astype(np.float32) * k).astype(np.uint8)
    return fr
