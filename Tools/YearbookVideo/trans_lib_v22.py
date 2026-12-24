# 장면 전환(변신) 효과 라이브러리 — 22종. 번쩍임·흔들림 없음, 전부 부드러운 이징. 입력 a(이전), b(다음): uint8 HxWx3, u: 0~1
import math
import numpy as np, cv2

def make(W, H, S, xx, yy, smooth):
    cxm, cym = W / 2.0, H / 2.0
    def Z(img, z): return cv2.warpAffine(img, np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    def mix(a, b, m): return np.clip(a.astype(np.float32) * (1 - m) + b.astype(np.float32) * m, 0, 255).astype(np.uint8)
    def M3(m): return m[..., None] if m.ndim == 2 else m
    ANG = np.arctan2(yy - cym, xx - cxm)
    DIST = np.hypot(xx - cxm, yy - cym)
    RMAX = math.hypot(cxm, cym)
    rs = np.random.RandomState(11)
    FE = 34 * S
    E = {}
    def iris(a, b, u, c=None):
        e = smooth(u); cx, cy = c or (cxm, cym); R = math.hypot(max(cx, W - cx), max(cy, H - cy)); d = np.hypot(xx - cx, yy - cy)
        return mix(Z(a, 1 + 0.04 * e), b, M3(np.clip((e * (R + FE) - d) / FE, 0, 1)))
    E['iris'] = iris
    def star(a, b, u, c=None):
        e = smooth(u); lim = (0.75 + 0.25 * np.cos(5 * (ANG + math.pi / 2))) * e * (RMAX * 2.3)
        return mix(a, b, M3(np.clip((lim - DIST) / FE, 0, 1)))
    E['star'] = star
    def heart(a, b, u, c=None):
        e = smooth(u); s = max(1.0, e * RMAX * 1.25); X = (xx - cxm) / s; Y = -(yy - cym - 0.10 * s) / s
        val = (X * X + Y * Y - 1) ** 3 - X * X * Y ** 3
        return mix(a, b, M3(np.clip(-val * s / (FE * 1.2) * 0.9, 0, 1)))
    E['heart'] = heart
    def push(dirn):
        def f(a, b, u, c=None):
            e = smooth(u)
            if dirn == 'l': cv_ = np.concatenate([a, b], 1); o = int(e * W); return cv_[:, o:o + W].copy()
            if dirn == 'r': cv_ = np.concatenate([b, a], 1); o = int((1 - e) * W); return cv_[:, o:o + W].copy()
            if dirn == 'u': cv_ = np.concatenate([a, b], 0); o = int(e * H); return cv_[o:o + H].copy()
            cv_ = np.concatenate([b, a], 0); o = int((1 - e) * H); return cv_[o:o + H].copy()
        return f
    for k in 'lrud': E['push_' + k] = push(k)
    def blinds(vert, n):
        def f(a, b, u, c=None):
            L = W if vert else H; sw = L / n; m1 = np.zeros(L, np.float32)
            for k in range(n):
                p = smooth(min(1, max(0, u * 1.7 - 0.7 * k / (n - 1)))); x0 = int(k * sw); x1 = int((k + 1) * sw); m1[x0:x1] = (np.arange(x1 - x0) < p * sw)
            m = np.broadcast_to(m1[None, :], (H, W)) if vert else np.broadcast_to(m1[:, None], (H, W))
            return mix(a, b, M3(m.astype(np.float32)))
        return f
    E['blinds_v'] = blinds(True, 8); E['blinds_h'] = blinds(False, 6)
    def diag(sign):
        def f(a, b, u, c=None):
            e = smooth(u); fe = 160 * S; pos = e * (W + H * 0.6 + fe); x_ = xx if sign > 0 else (W - xx)
            return mix(a, b, M3(np.clip((pos - (x_ + yy * 0.6)) / fe, 0, 1)))
        return f
    E['diag_a'] = diag(1); E['diag_b'] = diag(-1)
    def crosszoom(a, b, u, c=None):
        e = smooth(u); return np.clip(Z(a, 1 + 0.22 * e).astype(np.float32) * (1 - e) + Z(b, 1.14 - 0.14 * e).astype(np.float32) * e, 0, 255).astype(np.uint8)
    E['crosszoom'] = crosszoom
    def clock(a, b, u, c=None):
        e = smooth(u); th = (ANG + math.pi / 2) % (2 * math.pi); lim = e * 2 * math.pi * 1.02
        return mix(a, b, M3(np.clip((lim - th) / 0.06, 0, 1)))
    E['clock'] = clock
    GX, GY = 12, 7; TR = rs.rand(GY, GX).astype(np.float32)
    gx_, gy_ = np.meshgrid(np.arange(GX), np.arange(GY)); TD = np.hypot(gx_ - (GX - 1) / 2, gy_ - (GY - 1) / 2); TD = TD / TD.max()
    def tiles(a, b, u, c=None):
        p = np.clip((u * 1.6 - (0.55 * TD + 0.25 * TR)) / 0.45, 0, 1); p = p * p * (3 - 2 * p)
        m = cv2.resize(p, (W, H), interpolation=cv2.INTER_NEAREST); return mix(a, b, M3(m))
    E['tiles'] = tiles
    def door(a, b, u, c=None):
        e = smooth(u); o = int(e * W / 2); out = b.copy()
        if o < W // 2: out[:, :W // 2 - o] = a[:, o:W // 2]; out[:, W // 2 + o:] = a[:, W // 2:W - o]
        return out
    E['door'] = door
    def zoomthru(a, b, u, c=None):
        e = smooth(u); za = Z(a, 1 + 1.3 * e); zb = Z(b, 0.65 + 0.35 * e); m = np.clip((e - 0.25) / 0.5, 0, 1)
        return mix(za, zb, M3(np.full((H, W), m, np.float32)))
    E['zoomthru'] = zoomthru
    def pix(img, blk):
        blk = max(1, int(blk)); sm_ = cv2.resize(img, (max(1, W // blk), max(1, H // blk)), interpolation=cv2.INTER_AREA); return cv2.resize(sm_, (W, H), interpolation=cv2.INTER_NEAREST)
    def pixelate(a, b, u, c=None):
        if u < 0.5: return pix(a, 1 + 70 * S * smooth(u * 2) ** 1.5)
        return pix(b, 1 + 70 * S * (1 - smooth((u - 0.5) * 2)) ** 1.5)
    E['pixelate'] = pixelate
    def swirl(a, b, u, c=None):
        e = smooth(u); k = math.sin(math.pi * e); R = RMAX * 0.8; ang = k * 2.6 * np.exp(-(DIST / R) ** 2)
        mx = (cxm + (xx - cxm) * np.cos(ang) - (yy - cym) * np.sin(ang)).astype(np.float32); my = (cym + (xx - cxm) * np.sin(ang) + (yy - cym) * np.cos(ang)).astype(np.float32)
        wa = cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); wb = cv2.remap(b, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return mix(wa, wb, M3(np.full((H, W), e, np.float32)))
    E['swirl'] = swirl
    def ripple(a, b, u, c=None):
        e = smooth(u); k = math.sin(math.pi * e) * 14 * S; ph = DIST / (26 * S) - u * 14
        dx = (np.cos(ANG) * np.sin(ph) * k).astype(np.float32); dy = (np.sin(ANG) * np.sin(ph) * k).astype(np.float32)
        mx, my = (xx + dx).astype(np.float32), (yy + dy).astype(np.float32)
        wa = cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); wb = cv2.remap(b, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return mix(wa, wb, M3(np.full((H, W), e, np.float32)))
    E['ripple'] = ripple
    def fold(a, b, u, c=None):
        e = smooth(u); src, s = (a, 1 - 2 * e) if e < 0.5 else (b, 2 * e - 1)
        out = np.zeros_like(a); out[:] = (np.array([14, 22, 38]) * 0.8).astype(np.uint8); s = max(s, 0.02); wnew = max(2, int(W * s)); x0 = (W - wnew) // 2
        out[:, x0:x0 + wnew] = (cv2.resize(src, (wnew, H), interpolation=cv2.INTER_AREA).astype(np.float32) * (0.55 + 0.45 * s)).astype(np.uint8); return out
    E['fold'] = fold
    def dream(a, b, u, c=None):
        e = smooth(u); k = math.sin(math.pi * e); sg = 1 + 22 * S * k; ba = cv2.GaussianBlur(a, (0, 0), sg); bb = cv2.GaussianBlur(b, (0, 0), sg)
        return mix(ba, bb, M3(np.full((H, W), e, np.float32)))
    E['dream'] = dream
    def curtain(a, b, u, c=None):
        n = 9; hh = H / n; rows = np.arange(H); idx = (rows // hh).astype(int); cen = abs(idx - (n - 1) / 2) / ((n - 1) / 2)
        p = np.clip((smooth(u) * 1.5 - 0.5 * (1 - cen)) / 0.5, 0, 1); m = np.zeros((H, W), np.float32); wid = (p * W / 2).astype(int)
        for y in range(H):
            w_ = wid[y]
            if w_ > 0: m[y, W // 2 - w_:W // 2 + w_] = 1
        return mix(a, b, M3(m))
    E['curtain'] = curtain
    return E

NAMES = ['iris', 'star', 'heart', 'push_l', 'push_r', 'push_u', 'push_d', 'blinds_v', 'blinds_h', 'diag_a', 'diag_b', 'crosszoom', 'clock', 'tiles', 'door', 'zoomthru',
         'pixelate', 'swirl', 'ripple', 'fold', 'dream', 'curtain']

def schedule(n, seed=5):
    """n번의 전환에 쓸 효과 이름: 22종을 한 바퀴 섞어 쓰고, 연속·인접 반복 없음"""
    rs = np.random.RandomState(seed); out = []
    while len(out) < n:
        p = list(NAMES); rs.shuffle(p)
        if out and p[0] == out[-1]: p[0], p[-1] = p[-1], p[0]
        out += p
    return out[:n]
