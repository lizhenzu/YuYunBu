# 장면 전환(변신) 효과 라이브러리 — 36종. 번쩍임·흔들림 없음, 전부 부드러운 이징. 입력 a(이전), b(다음): uint8 HxWx3, u: 0~1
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

    # ================= 추가 효과 (부드럽고 눈이 편한 것만: 번쩍임·깜빡임·급격한 색 변화 없음) =================
    BG_ = (np.array([14, 22, 38]) * 0.8).astype(np.uint8)
    def flip(vertical):
        def f(a, b, u, c=None):
            e = smooth(u); th = e * math.pi; first = e < 0.5; src = a if first else b; ct = abs(math.cos(th)); sn = math.sin(th)
            out = np.zeros_like(a); out[:] = BG_; k = 0.10 * sn; ct = max(ct, 0.02)
            if not vertical:
                hw = W / 2 * ct; sgn = 1 if first else -1; hl = H / 2 * (1 + sgn * k); hr = H / 2 * (1 - sgn * k)
                dst = np.float32([[cxm - hw, cym - hl], [cxm + hw, cym - hr], [cxm + hw, cym + hr], [cxm - hw, cym + hl]])
            else:
                hh = H / 2 * ct; sgn = 1 if first else -1; wl = W / 2 * (1 + sgn * k); wr = W / 2 * (1 - sgn * k)
                dst = np.float32([[cxm - wl, cym - hh], [cxm + wl, cym - hh], [cxm + wr, cym + hh], [cxm - wr, cym + hh]])
            srcq = np.float32([[0, 0], [W, 0], [W, H], [0, H]]); M = cv2.getPerspectiveTransform(srcq, dst)
            warped = cv2.warpPerspective((src.astype(np.float32) * (0.55 + 0.45 * ct)).astype(np.uint8), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=tuple(int(x) for x in BG_))
            return warped
        return f
    E['flip_h'] = flip(False); E['flip_v'] = flip(True)
    NRM = np.float32([1, 1]) / math.sqrt(2); DIAG = (W + H) / math.sqrt(2)
    def pagecurl(a, b, u, c=None):
        e = smooth(u); tdist = ((W - xx) + (H - yy)) / math.sqrt(2)           # 오른쪽 아래 모서리로부터의 거리
        pos = e * (DIAG + 130 * S) - 0; w = 110 * S * math.sin(math.pi * min(1, e * 1.0 + 0.0)) + 6 * S           # 말려 올라간 폭
        # a가 보이는 영역: tdist > pos ; 말린 띠: pos - w < tdist <= pos (a의 뒷면, 반사 좌표)
        out = b.astype(np.float32).copy()
        vis = tdist > pos; out[vis] = a[vis]
        band = (tdist <= pos) & (tdist > pos - w)
        if band.any():
            ref = 2 * pos - tdist                                             # 접힌 선에 대한 반사 거리
            dd = (ref - tdist) / math.sqrt(2)                                 # 이동량(대각선 방향)
            mx = np.clip(xx + dd, 0, W - 1).astype(np.float32); my = np.clip(yy + dd, 0, H - 1).astype(np.float32)
            samp = cv2.remap(a, mx, my, cv2.INTER_LINEAR).astype(np.float32)
            shade = (0.78 + 0.22 * np.clip((pos - tdist) / max(w, 1), 0, 1))[..., None]; samp = np.clip(samp * shade + 18, 0, 255)
            out[band] = samp[band]
        # 접힌 선 앞(b 위)의 그림자
        sh = np.clip(1 - (pos - w - tdist) / (46 * S), 0, 1) * (tdist <= pos - w) * 0.35 * (e < 0.98)
        out = out * (1 - sh[..., None])
        return np.clip(out, 0, 255).astype(np.uint8)
    E['pagecurl'] = pagecurl
    def split(horizontal):
        def f(a, b, u, c=None):
            e = smooth(u); out = b.copy()
            if horizontal:
                o = int(e * (W / 2 + 4)); h2 = H // 2
                if W - o > 0: out[:h2, :max(0, W - 0 - 0)] = b[:h2]
                top = np.zeros_like(a); top[:h2] = a[:h2]; bot = np.zeros_like(a); bot[h2:] = a[h2:]
                tm = np.zeros((H, W), bool); tm[:h2] = True; bm = ~tm
                def shift(img, m, dx):
                    M = np.float32([[1, 0, dx], [0, 1, 0]]); im2 = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0)); m2 = cv2.warpAffine(m.astype(np.uint8) * 255, M, (W, H)) > 127; return im2, m2
                t2, tm2 = shift(top, tm, -o); b2, bm2 = shift(bot, bm, o); out = out.astype(np.float32); sh = np.clip(1 - 0.0, 0, 1)
                out[tm2] = t2[tm2]; out[bm2] = b2[bm2]
            else:
                o = int(e * (H / 2 + 4)); w2 = W // 2
                left = np.zeros_like(a); left[:, :w2] = a[:, :w2]; right = np.zeros_like(a); right[:, w2:] = a[:, w2:]
                lm = np.zeros((H, W), bool); lm[:, :w2] = True; rm = ~lm
                def shift(img, m, dy):
                    M = np.float32([[1, 0, 0], [0, 1, dy]]); im2 = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0)); m2 = cv2.warpAffine(m.astype(np.uint8) * 255, M, (W, H)) > 127; return im2, m2
                l2, lm2 = shift(left, lm, -o); r2, rm2 = shift(right, rm, o); out = out.astype(np.float32); out[lm2] = l2[lm2]; out[rm2] = r2[rm2]
            return np.clip(out, 0, 255).astype(np.uint8)
        return f
    E['split_h'] = split(True); E['split_v'] = split(False)
    def spinzoom(a, b, u, c=None):
        e = smooth(u); M1 = cv2.getRotationMatrix2D((cxm, cym), 7 * e, 1 + 0.30 * e); M2 = cv2.getRotationMatrix2D((cxm, cym), -7 * (1 - e), 1.22 - 0.22 * e)
        wa = cv2.warpAffine(a, M1, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); wb = cv2.warpAffine(b, M2, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        m = np.clip((e - 0.25) / 0.5, 0, 1); m = m * m * (3 - 2 * m); return np.clip(wa.astype(np.float32) * (1 - m) + wb.astype(np.float32) * m, 0, 255).astype(np.uint8)
    E['spinzoom'] = spinzoom
    TH_ = (ANG + math.pi) / (2 * math.pi)
    def radial_blinds(a, b, u, c=None):
        e = smooth(u); n = 10; ph = (TH_ * n) % 1.0; m = np.clip((e * 1.25 - ph * 0.25 - 0.0) / 0.25 * 1.0, 0, 1) if False else np.clip((e * 1.2 - ph * 0.2 - 0.0) / 0.2, 0, 1)
        m = np.clip(e * 1.15 / 1.0 * 1.0 - 0.0, 0, 9) ; m = np.clip((e * 1.12 - ph * 0.12) / 0.12 * 0.5 + (e - 0.5) * 1.2 + 0.5, 0, 1) if False else np.clip((ph < (e * 1.05)).astype(np.float32), 0, 1)
        m = cv2.GaussianBlur(m, (0, 0), 3 * S); return mix(a, b, M3(m))
    E['radial_blinds'] = radial_blinds
    NZ = cv2.GaussianBlur(rs.rand(H, W).astype(np.float32), (0, 0), 55 * S); NZ = (NZ - NZ.min()) / (NZ.max() - NZ.min() + 1e-6)
    def ink(a, b, u, c=None):
        e = smooth(u); f_ = NZ * 0.55 + (xx / W) * 0.45; m = np.clip((e * 1.35 - f_) / 0.16, 0, 1); return mix(a, b, M3(m))
    E['ink'] = ink
    GLOW = (np.array([255, 196, 128], np.float32))
    def glow(a, b, u, c=None):
        e = smooth(u); cxg = -0.2 * W + 1.4 * W * e; g_ = np.exp(-((xx - cxg) / (0.28 * W)) ** 2) * 0.20 * math.sin(math.pi * e)
        base = mix(a, b, M3(np.full((H, W), e, np.float32))).astype(np.float32); out = base * (1 - g_[..., None]) + GLOW * g_[..., None]
        return np.clip(out, 0, 255).astype(np.uint8)
    E['glow'] = glow
    def cover(direction):
        def f(a, b, u, c=None):
            e = smooth(u); z = 1.10 - 0.10 * e; bb = Z(b, z); o = int(e * W)
            if direction == 'l':
                out = bb.copy(); out[:, :W - o] = a[:, o:]; xs = W - o
                if 0 < xs < W: sh = np.clip(1 - (np.arange(W) - xs) / (60.0 * S), 0, 1) * (np.arange(W) >= xs) * 0.4; out = (out * (1 - sh[None, :, None])).astype(np.uint8)
            else:
                out = bb.copy(); out[:, o:] = a[:, :W - o]; xs = o
                if 0 < xs < W: sh = np.clip(1 - (xs - np.arange(W)) / (60.0 * S), 0, 1) * (np.arange(W) < xs) * 0.4; out = (out * (1 - sh[None, :, None])).astype(np.uint8)
            return out
        return f
    E['cover_l'] = cover('l'); E['cover_r'] = cover('r')
    CS = 150 * S; DX = ((xx % CS) - CS / 2); DY = ((yy % CS) - CS / 2); DD = np.hypot(DX, DY); DMAX = CS * 0.72
    def dots(a, b, u, c=None):
        e = smooth(u); r = e * (DMAX + 6 * S); m = np.clip((r - DD) / (6 * S), 0, 1); return mix(a, b, M3(m))
    E['dots'] = dots
    DI = (np.abs(((xx % CS) - CS / 2)) + np.abs(((yy % CS) - CS / 2)))
    def diamond(a, b, u, c=None):
        e = smooth(u); r = e * (CS * 0.52 + 6 * S); m = np.clip((r - DI) / (6 * S), 0, 1); return mix(a, b, M3(m))
    E['diamond'] = diamond
    def wave(a, b, u, c=None):
        e = smooth(u); edge = e * (W + 260 * S) - 130 * S; wv = 70 * S * np.sin(yy / (90.0 * S) * 2 * math.pi / 2.2 + e * 5); m = np.clip((edge + wv - xx) / (30 * S) + 0.5, 0, 1); return mix(a, b, M3(m))
    E['wave'] = wave
    return E

NAMES = ['iris', 'star', 'heart', 'push_l', 'push_r', 'push_u', 'push_d', 'blinds_v', 'blinds_h', 'diag_a', 'diag_b', 'crosszoom', 'clock', 'tiles', 'door', 'zoomthru',
         'pixelate', 'swirl', 'ripple', 'fold', 'dream', 'curtain',
         'flip_h', 'flip_v', 'pagecurl', 'split_h', 'split_v', 'spinzoom', 'radial_blinds', 'ink', 'glow', 'cover_l', 'cover_r', 'dots', 'diamond', 'wave']

def schedule(n, seed=5):
    """n번의 전환에 쓸 효과 이름: 36종을 한 바퀴 섞어 쓰고, 연속·인접 반복 없음"""
    rs = np.random.RandomState(seed); out = []
    while len(out) < n:
        p = list(NAMES); rs.shuffle(p)
        if out and p[0] == out[-1]: p[0], p[-1] = p[-1], p[0]
        out += p
    return out[:n]
