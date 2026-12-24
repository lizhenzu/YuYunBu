# 영상 맨 앞 "지나온 1년 타임테이블" 오프닝 시안 3종 (각 약 10초). 작업 폴더에서 실행:
#   python intro_options.py A|B|C out_silent.mp4
# render4.py 의 부품(자료·스프라이트·HUD)을 그대로 불러다 쓴다. 움직임은 페이드/선 그리기뿐(떨림 없음).
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'render4.py'), encoding='utf-8-sig').read()
a, b = src.split('ITEMS = build_items()')
b = b.split('def frame(f):')[0]
__file__ = os.path.join(HERE, 'render4.py')
exec(compile(a + b, 'render4_parts', 'exec'))

MONTH_PICK = {2: 'b05d3f8de0ca4c308b1acbfde5d2451c.jpeg', 3: '9ccdef9f156a42bcae70c6a6679dc400.jpeg', 4: 'ea48c00d96384e8f97b36cf12edcfa6c.jpeg',
    5: '39850961e6464b6d810ab4567718db6f.jpeg', 6: 'BandPhoto_78722624809.jpg', 7: 'PHOTO', 9: 'a90f871d7027467480ec3ce2a47b57d8.jpg',
    10: '93f171c2deb447c48ede7385e96510d3.jpeg', 11: 'fc651e755a2040d2981cc14b43add718.jpeg', 12: 'PHOTO'}   # v6: 사용자 지정
def pick(month, want_wide=True):
    if month in MONTH_PICK:
        h = [p for p in P if p['month'] == month and p['name'] == MONTH_PICK[month]]
        assert h, ('지정 대표사진 없음', month)
        return h[0]
    c = [p for p in P if p['month'] == month and 0.10 <= p['hmax'] <= 0.5 and p['ids']]
    c.sort(key=score, reverse=True)
    if want_wide:
        w = [p for p in c if aspect(p['pid']) >= 1.15]
        if w: return w[0]
    return c[0]

# v13: 얼굴 중심 지정 (원본 비율: 가로 중심, 세로 중심, 잘라낼 높이)
FOCUS = {'9ccdef9f156a42bcae70c6a6679dc400.jpeg': (1560 / 4284, 1700 / 5712, 2300 / 5712),
         '39850961e6464b6d810ab4567718db6f.jpeg': (1170 / 2386, 800 / 3294, 1500 / 3294)}
def cover(pid, w, h):
    p_ = next(q for q in P if q['pid'] == pid)
    if p_['name'] in FOCUS:
        fx, fy, fh = FOCUS[p_['name']]; im = ImageOps.exif_transpose(Image.open(p_['full'])).convert('RGB'); tar = w / h
        ch = fh * im.height; cw = ch * tar
        if cw > im.width: cw = im.width; ch = cw / tar
        l = min(max(0, fx * im.width - cw / 2), im.width - cw); t0 = min(max(0, fy * im.height - ch / 2), im.height - ch)
        return np.array(im.resize((w, h), Image.LANCZOS, box=(l, t0, l + cw, t0 + ch)))
    im = photo_img(pid); ar = im.width / im.height; tar = w / h
    if ar > tar: nw = int(im.height * tar); l = (im.width - nw) // 2; im = im.crop((l, 0, l + nw, im.height))
    else: nh = int(im.width / tar); t0 = int((im.height - nh) * 0.35); im = im.crop((0, t0, im.width, t0 + nh))
    return np.array(im.resize((w, h), Image.LANCZOS))

def ease(x): return smooth(x)
def fade_io(fr, t, T, tin=0.6, tout=0.8):
    k = (1 - smooth(t / tin)) + smooth((t - (T - tout)) / tout)
    k = min(1.0, k)
    return (fr.astype(np.float32) * (1 - k) + np.array([14, 22, 38], np.float32) * k).astype(np.uint8) if k > 0.002 else fr

# ---------- 시안 A: 한 줄 타임라인이 왼쪽→오른쪽으로 그려지며 월·행사가 하나씩 뜬다 ----------
def frameA(f, T=10.0):
    t = f / FPS; fr = BG.copy(); Y = int(H * 0.68)
    a = smooth((t - 0.4) / 1.2)
    put_at(fr, tlayer('2026', 110, XB, (255, 255, 255), 4), W / 2, H * 0.27, a)
    put_at(fr, tlayer('유년부  ·  지나온 한 해', 20, MED, C_TEXT2, 4), W / 2, H * 0.27 + sc(82), a * smooth((t - 0.9) / 1.0))
    p = smooth((t - 1.8) / 6.0); head = BAR_X0 + (BAR_X1 - BAR_X0) * p; Q = 16
    cv2.line(fr, (int(BAR_X0 * Q), Y * Q), (int(BAR_X1 * Q), Y * Q), (62, 78, 104), max(1, S), cv2.LINE_AA, 4)
    for wk in range(53):
        x = BAR_X0 + (BAR_X1 - BAR_X0) * wk / 52.0
        if x <= head: cv2.line(fr, (int(x), Y - sc(3)), (int(x), Y + sc(3)), (120, 136, 162), 1, cv2.LINE_AA)
    cv2.line(fr, (int(BAR_X0 * Q), Y * Q), (int(head * Q), Y * Q), C_NOW, max(2, 2 * S), cv2.LINE_AA, 4)
    for m in range(12):
        xm = day_x(MON_START[m]); xc = (xm + day_x(MON_START[m + 1])) / 2; am = smooth((head - xm) / 26.0)
        if am > 0.01:
            put_at(fr, tlayer(f'{m + 1}월', 16, BOLD, (225, 232, 244), 0), xc, Y + sc(26), am)
            ov = fr.copy(); cv2.line(ov, (int(xm), Y - sc(8)), (int(xm), Y + sc(8)), (200, 212, 230), max(1, int(1.5 * S)), cv2.LINE_AA); fr = cv2.addWeighted(ov, am, fr, 1 - am, 0)
    for ds, nm, lvl in EVENTS:
        ex = day_x(doy(ds)); ae = smooth((head - ex) / 18.0)
        if ae > 0.01:
            r = sc(5 + 3 * (1 - ae) * 0 + 2); y = Y; ov = fr.copy()
            cv2.fillConvexPoly(ov, np.array([[ex, y - r - 2], [ex + r + 2, y], [ex, y + r + 2], [ex - r - 2, y]], np.int32), C_EV, cv2.LINE_AA); fr = cv2.addWeighted(ov, ae, fr, 1 - ae, 0)
            put_at(fr, tlayer(nm, 14, BOLD, C_EV), ex, Y - sc(26) - sc(19) * lvl, ae)
    ov = fr.copy(); cv2.circle(ov, (int(head * Q), Y * Q), 7 * Q, C_NOW, -1, cv2.LINE_AA, 4); fr = cv2.addWeighted(ov, min(1, p * 30) * (1 - smooth((t - 8.0) / 0.5)), fr, 1 - min(1, p * 30) * (1 - smooth((t - 8.0) / 0.5)), 0)
    put_at(fr, tlayer('함께 걸어온 시간, 우리 안에 남은 이야기', 22, BOLD, (255, 255, 255), 2), W / 2, H * 0.89, smooth((t - 7.6) / 1.0))
    return fade_io(fr, t, T)

# ---------- 시안 B: 12개월 사진 달력 (4x3) 이 한 칸씩 켜진다 ----------
TW, TH, GP = 204, 122, 12
def _tile(m):
    pid = pick(m + 1)['pid']; bd = 3
    ph = cover(pid, TW - 2 * bd, TH - 2 * bd).astype(np.float32)
    g = np.linspace(0, 1, ph.shape[0], dtype=np.float32)[:, None, None]; ph = ph * (1 - 0.62 * np.clip((g - 0.45) / 0.55, 0, 1))
    t_ = cv2.copyMakeBorder(ph.astype(np.uint8), bd, bd, bd, bd, cv2.BORDER_CONSTANT, value=(246, 243, 236))
    rgba = np.dstack([t_, np.full(t_.shape[:2], 255, np.uint8)])
    im = Image.fromarray(rgba); d = ImageDraw.Draw(im)
    d.text((14, TH - 12), f'{m + 1}월', font=F(XB, 26), fill=(255, 255, 255, 255), anchor='ls')
    evs = [nm for ds, nm, l in EVENTS if int(ds[5:7]) == m + 1]
    if evs: d.text((TW - 12, TH - 14), evs[0], font=F(BOLD, 12), fill=(255, 168, 130, 255), anchor='rs')
    return np.array(im)
_TILES = None
def frameB(f, T=10.0):
    global _TILES
    if _TILES is None: _TILES = [_tile(m) for m in range(12)]
    t = f / FPS; fr = BG.copy()
    put_at(fr, tlayer('2026  ·  지나온 1년', 24, BOLD, (255, 255, 255), 3), W / 2, sc(50), smooth((t - 0.2) / 0.8))
    x0 = (W - (4 * TW + 3 * GP)) // 2
    for m in range(12):
        a = smooth((t - (0.9 + m * 0.5)) / 0.6)
        if a <= 0.005: continue
        r, c = divmod(m, 4); cx = x0 + c * (TW + GP) + TW / 2; cy = 96 + r * (TH + GP) + TH / 2
        blit(fr, _TILES[m], cx, cy, a)
    put_at(fr, tlayer('함께 걸어온 12개월', 20, MED, C_TEXT2, 4), W / 2, H - sc(26), smooth((t - 7.4) / 1.0))
    return fade_io(fr, t, T)

# ---------- 시안 C: 월마다 사진 한 장 + 하단 시간표의 점이 1월→12월로 쓸고 지나간다 ----------
_C = {}
def frameC(f, T=11.0):
    t = f / FPS; fr = BG.copy(); T0c, MS = 1.4, 0.7
    for m in range(12):
        ts = T0c + m * MS; a = smooth((t - ts) / 0.35) * (1 - smooth((t - ts - MS) / 0.35)) if m < 11 else smooth((t - ts) / 0.35) * (1 - smooth((t - 9.9) / 0.5))
        if a <= 0.004: continue
        if m not in _C: _C[m] = sprite(pick(m + 1)['pid'], int(0.66 * H))[0]
        blit(fr, _C[m], W / 2, H * 0.50, a)
        HH = sc(46)
        reg = fr[:HH].astype(np.float32); al = 0.92 * a
        fr[:HH] = (reg * (1 - al) + np.array([8, 14, 26], np.float32) * al).astype(np.uint8)
        fr[:HH - 1, :sc(6)] = (fr[:HH - 1, :sc(6)].astype(np.float32) * (1 - a) + np.array(C_NOW, np.float32) * a).astype(np.uint8)
        put_left(fr, tlayer(f'{m + 1}월', 26, XB, (255, 255, 255), 0), sc(22), HH / 2, a)
        evs = [nm for ds, nm, l in EVENTS if int(ds[5:7]) == m + 1]
        if evs: put_at(fr, tlayer('◆ ' + '  ◆ '.join(evs), 16, BOLD, C_EV), W - sc(30) - 0.5 * tlayer('◆ ' + '  ◆ '.join(evs), 16, BOLD, C_EV).shape[1], HH / 2, a)
    hd = 1 + 364 * smooth((t - T0c) / (12 * MS)) ** 1.0 if t > T0c else 1.0
    hf = smooth((t - 0.3) / 0.6) * (1 - smooth((t - 9.9) / 0.5))
    fr = hud(fr, float(hd), hf) if hf > 0.003 else fr
    a = smooth(t / 0.7) * (1 - smooth((t - 1.0) / 0.4))
    if a > 0.003:
        put_at(fr, tlayer('지나온 1년', 64, XB, (255, 255, 255), 4), W / 2, H * 0.44, a); put_at(fr, tlayer('2026  ·  유년부', 20, MED, C_TEXT2, 4), W / 2, H * 0.44 + sc(64), a)
    a = smooth((t - 10.0) / 0.5)
    if a > 0.003: put_at(fr, tlayer('2026  ·  유년부  ·  한 해의 기록', 24, BOLD, (255, 255, 255), 3), W / 2, H * 0.5, a)
    return fade_io(fr, t, T, 0.4, 0.6)


# ---------- 시안 D: 구불구불한 '걸어온 길' — 3줄 지그재그 길을 금색 점이 걸으며 월마다 사진 원이 켜진다 ----------
def _path():
    y1, y2, y3 = [v_ * S for v_ in ((92, 227, 362) if V5 else (132, 267, 402))]; xa, xb = 140 * S, 818 * S; r = (y2 - y1) / 2; pts = []
    for x in range(xa, xb + 1, 2): pts.append((x, y1))
    for a_ in np.linspace(-np.pi / 2, np.pi / 2, 60): pts.append((xb + r * np.cos(a_), y1 + r + r * np.sin(a_)))
    for x in range(xb, xa - 1, -2): pts.append((x, y2))
    for a_ in np.linspace(-np.pi / 2, -3 * np.pi / 2, 60): pts.append((xa + r * np.cos(a_), y2 + r + r * np.sin(a_)))
    for x in range(xa, xb + 1, 2): pts.append((x, y3))
    pts = np.array(pts, np.float32)
    nodes = []
    for row, y in enumerate((y1, y2, y3)):
        for k in range(4):
            x = xa + k * (xb - xa) / 3.0; x = x if row % 2 == 0 else xa + xb - x
            nodes.append((x, y))
    idx = [int(np.argmin(((pts - np.array(n, np.float32)) ** 2).sum(1))) for n in nodes]
    return pts, nodes, idx
PATH, NODES, NIDX = _path()
def _circle(pid, r):
    d = 2 * r; ph = cover(pid, d, d).astype(np.uint8); ring = max(3, int(r * 0.09))
    big = Image.new('L', (d * 4, d * 4), 0); ImageDraw.Draw(big).ellipse([0, 0, d * 4 - 1, d * 4 - 1], fill=255); mk = np.array(big.resize((d, d), Image.LANCZOS))
    big2 = Image.new('L', ((d + 2 * ring) * 4,) * 2, 0); ImageDraw.Draw(big2).ellipse([0, 0, (d + 2 * ring) * 4 - 1, (d + 2 * ring) * 4 - 1], fill=255); mk2 = np.array(big2.resize((d + 2 * ring,) * 2, Image.LANCZOS))
    rgba = np.zeros((d + 2 * ring, d + 2 * ring, 4), np.uint8); rgba[..., :3] = (246, 243, 236); rgba[..., 3] = mk2
    inner = rgba[ring:ring + d, ring:ring + d]; m3 = (mk.astype(np.float32) / 255)[..., None]
    inner[..., :3] = (ph * m3 + inner[..., :3] * (1 - m3)).astype(np.uint8)
    return rgba
_D = {}
def frameD(f, T=12.0):
    t = f / FPS; fr = BG.copy(); Q = 16; R = 33
    a = smooth((t - 0.3) / 0.9)
    put_left(fr, tlayer('2026', 40, XB, (255, 255, 255), 3), sc(36), sc(38), a)
    am = smooth((t - 10.0) / 0.8)
    put_left(fr, tlayer('유년부  ·  지나온 한 해', 17, MED, C_TEXT2, 3), sc(180), sc(40), a * (1 - am))
    put_left(fr, tlayer('함께 걸어온 시간, 우리 안에 남은 이야기', 19, BOLD, C_NOW, 2), sc(180), sc(40), am)
    p = ((t - 1.4) / 8.4); p = 0.0 if p < 0 else 1.0 if p > 1 else 0.5 * p + 0.5 * smooth(p)
    N = len(PATH); h = p * (N - 1)
    pl = (PATH * Q).astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(fr, [pl], False, (58, 74, 100), 3, cv2.LINE_AA, 4)
    hi = int(h); 
    if hi >= 1: cv2.polylines(fr, [pl[:hi + 1]], False, C_NOW, 3, cv2.LINE_AA, 4)
    hx = float(np.interp(h, np.arange(N), PATH[:, 0])); hy = float(np.interp(h, np.arange(N), PATH[:, 1]))
    for m in range(12):
        cx, cy = NODES[m]; arr = (h - NIDX[m]) / 14.0; an = smooth(arr)
        ov = fr.copy(); cv2.circle(ov, (int(cx * Q), int(cy * Q)), 9 * Q, (96, 112, 140), 2, cv2.LINE_AA, 4); fr = cv2.addWeighted(ov, 1 - an, fr, an, 0) if an > 0.01 else (cv2.addWeighted(ov, 1, fr, 0, 0))
        if an > 0.005:
            if m not in _D: _D[m] = _circle(pick(m + 1, False)['pid'], R)
            blit(fr, _D[m], cx, cy, an)
            put_at(fr, tlayer(f'{m + 1}월', 18, XB, (255, 255, 255), 0), cx, cy + R + sc(24), an)
            evs = [nm for ds, nm, l in EVENTS if int(ds[5:7]) == m + 1]
            for j, nm in enumerate(evs): put_at(fr, tlayer('◆ ' + nm, 13, BOLD, C_EV), cx, cy + R + sc(44) + sc(17) * j, smooth(arr - 0.4) if evs else 0)
    if 0 < p < 1:
        ov = fr.copy(); cv2.circle(ov, (int(hx * Q), int(hy * Q)), 15 * Q, C_NOW, 2, cv2.LINE_AA, 4); fr = cv2.addWeighted(ov, 0.5, fr, 0.5, 0)
        cv2.circle(fr, (int(hx * Q), int(hy * Q)), 7 * Q, C_NOW, -1, cv2.LINE_AA, 4)
    return fade_io(fr, t, T, 0.5, 0.8)

# ---------- 시안 E: 모래바람 오프닝 — "2026년, 한 해를 돌아봅니다" 글자가 왼쪽부터 모래알로 흩어져 바람에 날아간 뒤 D(걸어온 길)로 이어진다 ----------
_rs = np.random.RandomState(7)
def _sand_setup():
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    d.text((W / 2, H * 0.40), '2026년', font=F(XB, 118), fill=255, anchor='mm')
    d.text((W / 2, H * 0.40 + sc(104)), '한 해를 돌아봅니다', font=F(BOLD, 40), fill=255, anchor='mm')
    mk = np.array(m); ys, xs = np.nonzero(mk > 40)
    rel = 2.3 + 2.0 * (xs / W) + _rs.rand(len(xs)) * 0.55 + 0.25 * (ys / H)
    sel = _rs.rand(len(xs)) < 0.55; px_, py_ = xs[sel].astype(np.float32), ys[sel].astype(np.float32)
    n = len(px_); P_ = dict(x=px_, y=py_, rel=rel[sel].astype(np.float32), vx=(35 + _rs.rand(n) * 70).astype(np.float32), ax=(80 + _rs.rand(n) * 120).astype(np.float32),
                            vy=((_rs.rand(n) - 0.5) * 36 - 14).astype(np.float32), ph=(_rs.rand(n) * 6.28).astype(np.float32), life=(1.7 + _rs.rand(n) * 1.5).astype(np.float32))
    amb = dict(y=(_rs.rand(260) * H).astype(np.float32), x0=(-_rs.rand(260) * 400).astype(np.float32), sp=(240 + _rs.rand(260) * 200).astype(np.float32), ph=(_rs.rand(260) * 6.28).astype(np.float32),
               t0=(2.6 + _rs.rand(260) * 2.4).astype(np.float32))
    return mk, xs, ys, rel, P_, amb
SAND = None
def _splat(A, C, x, y, w, col):
    x0 = np.floor(x).astype(np.int32); y0 = np.floor(y).astype(np.int32); fx = x - x0; fy = y - y0
    for dx, dy, ww in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        xi = x0 + dx; yi = y0 + dy; ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H) & (w > 0.002)
        a = (ww * w)[ok]; np.add.at(A, (yi[ok], xi[ok]), a); np.add.at(C, (yi[ok], xi[ok]), a[:, None] * col[ok])
def frameE_sand(f, T=5.6):
    global SAND
    if SAND is None: SAND = _sand_setup()
    mk, xs, ys, rel, Pp, amb = SAND
    t = f / FPS; fr = BG.copy()
    # 남아 있는 글자(아직 안 흩어진 픽셀)
    ta = smooth(t / 1.2); alive = (t < rel)
    A0 = np.zeros((H, W), np.float32); A0[ys[alive], xs[alive]] = mk[ys[alive], xs[alive]] / 255.0
    A0 = cv2.GaussianBlur(A0, (0, 0), 0.6) * ta
    fr = (fr.astype(np.float32) * (1 - A0[..., None]) + 255.0 * A0[..., None]).astype(np.uint8)
    # 흩날리는 모래알
    age = t - Pp['rel']; on = age > 0
    if on.any():
        a_ = age[on]; x = Pp['x'][on] + Pp['vx'][on] * a_ + 0.5 * Pp['ax'][on] * a_ ** 2
        y = Pp['y'][on] + Pp['vy'][on] * a_ + 14 * np.sin(a_ * 2.6 + Pp['ph'][on]) * np.minimum(a_, 1.2)
        al = 0.95 * (1 - np.clip(a_ / Pp['life'][on], 0, 1) ** 1.5); k = np.clip(a_ / 0.5, 0, 1)[:, None]
        col = (np.array([255, 255, 255], np.float32) * (1 - k) + np.array([236, 208, 152], np.float32) * k)
        A = np.zeros((H, W), np.float32); C = np.zeros((H, W, 3), np.float32); _splat(A, C, x, y, al, col)
        A = np.clip(A, 0, 1); fr = (fr.astype(np.float32) * (1 - A[..., None]) + C).clip(0, 255).astype(np.uint8)
    # 모래바람(옅은 먼지 줄기)
    ts = t - amb['t0']; m = ts > 0
    if m.any():
        env = np.sin(np.clip((t - 2.4) / 3.4, 0, 1) * np.pi) * 0.5
        A = np.zeros((H, W), np.float32); C = np.zeros((H, W, 3), np.float32)
        for L in range(4):
            x = amb['x0'][m] + amb['sp'][m] * ts[m] - L * 5.0; y = amb['y'][m] + 10 * np.sin(ts[m] * 1.8 + amb['ph'][m])
            _splat(A, C, x, y, np.full(len(x), 0.30 * env, np.float32), np.tile(np.array([226, 200, 150], np.float32), (len(x), 1)))
        A = np.clip(A, 0, 1); fr = (fr.astype(np.float32) * (1 - A[..., None]) + C).clip(0, 255).astype(np.uint8)
    k = smooth((t - (T - 0.7)) / 0.7)
    return (fr.astype(np.float32) * (1 - k) + np.array([14, 22, 38], np.float32) * k).astype(np.uint8) if k > 0.002 else fr
def frameE(f, T=17.6):
    t = f / FPS
    return frameE_sand(f, 5.6) if t < 5.6 else frameD(int(round((t - 5.6) * FPS)), 12.0)

# ---------- 시안 F: 점 → 타임테이블 그리기 → 모래로 모여 문구로 변신 → 다시 점으로 줄어 반짝 후 사라짐 (+효과음) ----------
TF = dict(dot0=0.4, grow0=1.4, grow1=2.8, trav0=3.0, trav1=4.6, tab0=4.6, tab1=12.6, gat0=13.4, txt=15.6, shr0=18.6, tw0=21.0, van0=22.0, van1=22.8, T=23.6)
def _pmap(t):
    p = (t - TF['tab0']) / (TF['tab1'] - TF['tab0']); p = 0.0 if p < 0 else 1.0 if p > 1 else p
    return 0.5 * p + 0.5 * smooth(p)
def dotg(fr, x, y, r, a, g=1.0):
    r = r * S
    if a <= 0.003 or r <= 0.05: return fr
    Q = 16
    for rr, aa in ((r * 3.4, 0.10), (r * 2.3, 0.16), (r * 1.55, 0.28)):
        ov = fr.copy(); cv2.circle(ov, (int(x * Q), int(y * Q)), max(1, int(rr * Q)), C_NOW, -1, cv2.LINE_AA, 4); fr = cv2.addWeighted(ov, aa * a * g, fr, 1 - aa * a * g, 0)
    ov = fr.copy(); cv2.circle(ov, (int(x * Q), int(y * Q)), max(1, int(r * Q)), (255, 244, 214), -1, cv2.LINE_AA, 4)
    return cv2.addWeighted(ov, a, fr, 1 - a, 0)
def table_frame(p, head=True):
    fr = BG.copy(); Q = 16; N = len(PATH); h = p * (N - 1); pl = (PATH * Q).astype(np.int32).reshape(-1, 1, 2); hi = int(h)
    if hi >= 1: cv2.polylines(fr, [pl[:hi + 1]], False, C_NOW, 3, cv2.LINE_AA, 4)
    hx = float(np.interp(h, np.arange(N), PATH[:, 0])); hy = float(np.interp(h, np.arange(N), PATH[:, 1]))
    for m in range(12):
        cx, cy = NODES[m]; arr = (h - NIDX[m]) / 14.0; an = smooth(arr)
        if an > 0.005:
            if m not in _D: _D[m] = _circle(pick(m + 1, False)['pid'], 33)
            blit(fr, _D[m], cx, cy, an); put_at(fr, tlayer(f'{m + 1}월', 18, XB, (255, 255, 255), 0), cx, cy + 33 + sc(24), an)
            evs = [nm for ds, nm, l in EVENTS if int(ds[5:7]) == m + 1]
            for j, nm in enumerate(evs): put_at(fr, tlayer('◆ ' + nm, 13, BOLD, C_EV), cx, cy + 33 + sc(44) + sc(17) * j, smooth(arr - 0.4))
    if head and 0 < p < 1: fr = dotg(fr, hx, hy, 7, 1.0, 1.0)
    return fr
_F = None
def _fsetup():
    global SAND, _F
    if SAND is None: SAND = _sand_setup()
    rs = np.random.RandomState(11); mk = SAND[0]; tys, txs = np.nonzero(mk > 40)
    full = table_frame(1.0, False); dif = np.abs(full.astype(np.int16) - BG.astype(np.int16)).sum(2) > 40; ys, xs = np.nonzero(dif)
    if len(ys) > 70000: k = rs.choice(len(ys), 70000, replace=False); ys, xs = ys[k], xs[k]
    n = len(ys); ti = rs.randint(0, len(tys), n)
    g = dict(full=full, sx=xs.astype(np.float32), sy=ys.astype(np.float32), col=full[ys, xs].astype(np.float32), tx=txs[ti].astype(np.float32), ty=tys[ti].astype(np.float32),
             dl=(0.65 * xs / W + 0.35 * rs.rand(n)).astype(np.float32) * 1.2, A=((rs.rand(n) - 0.5) * 2 * 120).astype(np.float32), ys=ys, xs=xs)
    n2 = min(44000, len(tys) * 2); j = rs.randint(0, len(tys), n2)
    g2 = dict(sx=txs[j].astype(np.float32), sy=tys[j].astype(np.float32), tx=(W / 2 + rs.randn(n2) * 2.2).astype(np.float32), ty=(H / 2 + rs.randn(n2) * 2.2).astype(np.float32),
              dl=(0.7 * rs.rand(n2)).astype(np.float32), A=((rs.rand(n2) - 0.5) * 2 * 110).astype(np.float32))
    _F = (g, g2)
def _bsplat(x, y, w, col):
    x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64); fx = x - x0; fy = y - y0; A = np.zeros(H * W, np.float32); C = np.zeros((H * W, 3), np.float32)
    for dx, dy, ww in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        xi = x0 + dx; yi = y0 + dy; ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H); idx = (yi * W + xi)[ok]; a = (ww * w)[ok]
        A += np.bincount(idx, a, H * W).astype(np.float32)
        for c in range(3): C[:, c] += np.bincount(idx, a * col[ok, c], H * W).astype(np.float32)
    return A.reshape(H, W), C.reshape(H, W, 3)
SANDC = np.array([236, 208, 152], np.float32)
def _pmove(fr, g, tl, dur, colsrc, coltgt, alpha=0.95):
    u = np.clip((tl - g['dl']) / dur, 0, 1); e = u * u * (3 - 2 * u); mv = u > 0
    if not mv.any(): return fr, mv
    sx, sy, tx, ty = g['sx'][mv], g['sy'][mv], g['tx'][mv], g['ty'][mv]; e = e[mv]; dxv, dyv = tx - sx, ty - sy; L = np.sqrt(dxv ** 2 + dyv ** 2) + 1e-3
    sw = np.sin(np.pi * e); x = sx + dxv * e + (-dyv / L) * g['A'][mv] * sw + 36 * sw; y = sy + dyv * e + (dxv / L) * g['A'][mv] * sw
    tint = (0.55 * sw)[:, None]; k = e[:, None]; cs = colsrc[mv] if colsrc.ndim == 2 else np.broadcast_to(colsrc, (len(x), 3)); ct = np.broadcast_to(coltgt, (len(x), 3))
    col = (cs * (1 - k) + ct * k) * (1 - tint) + SANDC * tint
    A, C = _bsplat(x, y, np.full(len(x), alpha, np.float32), col.astype(np.float32)); A = np.clip(A, 0, 1)
    out = fr.astype(np.float32) * (1 - A[..., None]) + np.minimum(C, 255.0 * A[..., None] * 1.0 + C * 0)
    return np.clip(out, 0, 255).astype(np.uint8), mv
def frameF(f, T=None):
    t = f / FPS; Tt = TF; WH = np.array([255, 255, 255], np.float32)
    if _F is None: _fsetup()
    g, g2 = _F
    if t < Tt['tab0']:
        fr = BG.copy()
        if t < Tt['trav0']:
            r = 2.5 + 5.5 * smooth((t - Tt['grow0']) / (Tt['grow1'] - Tt['grow0'])); a = smooth((t - Tt['dot0']) / 0.9)
            return dotg(fr, W / 2, H / 2, r, a, 0.6 + 0.4 * smooth((t - Tt['grow0']) / 1.4))
        P0 = np.array([W / 2, H / 2]); P1 = PATH[0].astype(np.float64); C1 = np.array([W * 0.30, H * 0.10])
        for i in range(10, -1, -1):
            s = smooth((t - i * 0.03 - Tt['trav0']) / (Tt['trav1'] - Tt['trav0'])); pt = (1 - s) ** 2 * P0 + 2 * (1 - s) * s * C1 + s * s * P1
            fr = dotg(fr, pt[0], pt[1], 8 - 0.5 * i * 0.4 if i else 8, 1.0 if i == 0 else 0.10 * (1 - i / 11), 1.0 if i == 0 else 0.3)
        return fr
    if t < Tt['gat0']: return table_frame(_pmap(t))
    if t < Tt['shr0']:
        tl = t - Tt['gat0']; fr = g['full'].copy(); u = np.clip((tl - g['dl']) / 1.7, 0, 1); st = u > 0
        fr[g['ys'][st], g['xs'][st]] = BG[g['ys'][st], g['xs'][st]]
        ta = smooth((t - Tt['txt']) / 0.9); pa = 1 - smooth((t - Tt['txt'] - 0.4) / 1.2)
        fr, _ = _pmove(fr, g, tl, 1.7, g['col'], WH, 0.95 * max(pa, 0.0) if t > Tt['txt'] else 0.95)
        if ta > 0.003:
            A0 = SAND[0].astype(np.float32) / 255.0 * ta; fr = (fr.astype(np.float32) * (1 - A0[..., None]) + 255.0 * A0[..., None]).astype(np.uint8)
        return fr
    # 줄어듦: 문구 → 점
    tl = t - Tt['shr0']; fr = BG.copy(); ca = 1 - smooth(tl / 0.45)
    if ca > 0.003:
        A0 = SAND[0].astype(np.float32) / 255.0 * ca; fr = (fr.astype(np.float32) * (1 - A0[..., None]) + 255.0 * A0[..., None]).astype(np.uint8)
    fr, _ = _pmove(fr, g2, tl, 1.6, WH, np.array([255, 233, 170], np.float32), 0.9)
    if t < Tt['van1']:
        da = smooth((t - (Tt['shr0'] + 1.5)) / 0.8); r = 8.0
        pulse = smooth((t - Tt['tw0']) / 0.5) * (1 - smooth((t - Tt['tw0'] - 0.5) / 0.9)); sh = 1 - smooth((t - Tt['van0']) / (Tt['van1'] - Tt['van0']))
        fr = dotg(fr, W / 2, H / 2, r * (1 + 0.9 * pulse) * (0.15 + 0.85 * sh), da * (1 if t < Tt['van0'] else sh), 1.0 + 1.6 * pulse)
        if pulse > 0.01:                      # 부드러운 4방향 빛살
            ov = fr.copy(); Q = 16
            for ang in (0, 90):
                dx, dy = np.cos(np.radians(ang)), np.sin(np.radians(ang)); L = 46 * pulse
                cv2.line(ov, (int((W / 2 - dx * L) * Q), int((H / 2 - dy * L) * Q)), (int((W / 2 + dx * L) * Q), int((H / 2 + dy * L) * Q)), (255, 240, 200), 1, cv2.LINE_AA, 4)
            fr = cv2.addWeighted(ov, 0.55 * pulse, fr, 1 - 0.55 * pulse, 0)
    return fr

def make_sfx(path, T=23.6, sr=44100):
    from scipy.io import wavfile
    from scipy.signal import butter, lfilter
    n = int(T * sr); out = np.zeros(n, np.float32); rs = np.random.RandomState(3)
    def put(t0, sig, vol): i = int(t0 * sr); sig = sig[:max(0, n - i)]; out[i:i + len(sig)] += (sig * vol).astype(np.float32)
    def tt(d): return np.arange(int(d * sr)) / sr
    def bell(freq, d=1.0, soft=0.02):
        x = tt(d); env = np.minimum(1, x / soft) * np.exp(-x * 4.5 / d)
        return (np.sin(2 * np.pi * freq * x) + 0.35 * np.sin(2 * np.pi * freq * 2.76 * x) * np.exp(-x * 6) + 0.2 * np.sin(2 * np.pi * freq * 4.1 * x) * np.exp(-x * 9)) * env
    def noise_swell(d, lo, hi, peak=0.5, rev=False):
        x = tt(d); nz = rs.randn(len(x)).astype(np.float32); env = np.sin(np.pi * np.clip(x / d, 0, 1) ** (0.6 if not rev else 1.6)) ** 1.5
        outn = np.zeros_like(nz); seg = 2048
        for i0 in range(0, len(nz), seg):
            c = lo + (hi - lo) * (i0 / len(nz)); b, a = butter(2, [max(60, c * 0.6) / (sr / 2), min(0.95, c * 1.4 / (sr / 2))], btype='band'); outn[i0:i0 + seg] = lfilter(b, a, nz[max(0, i0 - 64):i0 + seg])[-len(nz[i0:i0 + seg]):]
        return outn * env / (np.abs(outn).max() + 1e-6)
    put(TF['dot0'] + 0.2, bell(1318, 0.5), 0.22)                                        # 점 등장: 맑은 ‘톡’
    x = tt(1.6); put(TF['grow0'], np.sin(2 * np.pi * np.cumsum(420 + 480 * (x / 1.6) ** 1.5) / sr) * np.sin(np.pi * x / 1.6) ** 2, 0.13)   # 커지는 상승음
    put(TF['trav0'], noise_swell(1.7, 500, 2600), 0.20)                                  # 이동 휙
    for m in range(12):                                                                  # 월 도착 종소리(상승 음계)
        lo_, hi_ = TF['tab0'], TF['tab1']
        tm = next((tq for tq in np.arange(lo_, hi_, 0.01) if _pmap(tq) * (len(PATH) - 1) >= NIDX[m]), hi_)
        put(tm, bell([523, 587, 659, 784, 880, 1047, 1175, 1319, 1568, 1760, 1976, 2093][m], 0.9), 0.15)
    put(TF['gat0'], noise_swell(2.9, 350, 3200), 0.34)                                   # 모래바람으로 변신
    put(TF['txt'] + 0.2, sum(bell(fq, 2.2, 0.15) for fq in (523, 659, 784)), 0.12)       # 문구 완성 화음
    put(TF['shr0'], noise_swell(2.4, 2800, 400, rev=True), 0.30)                         # 다시 모이는 바람
    x = tt(2.2); put(TF['shr0'], np.sin(2 * np.pi * np.cumsum(300 + 1500 * (x / 2.2) ** 2) / sr) * np.sin(np.pi * x / 2.2) ** 2, 0.08)
    put(TF['tw0'], bell(2637, 1.6, 0.05) + 0.7 * bell(3136, 1.6, 0.05), 0.16)            # 반짝
    x = tt(0.6); put(TF['van0'] + 0.3, np.sin(2 * np.pi * np.cumsum(900 - 650 * (x / 0.6)) / sr) * np.exp(-x * 6), 0.10)           # 사라짐
    pad = (np.sin(2 * np.pi * 110 * np.arange(n) / sr) + 0.6 * np.sin(2 * np.pi * 165 * np.arange(n) / sr)) * np.sin(np.pi * np.arange(n) / n) ** 2 * 0.012; out += pad.astype(np.float32)
    out /= max(1.0, np.abs(out).max() / 0.85); wavfile.write(path, sr, (np.stack([out, out], 1) * 32767).astype(np.int16))

# ---------- 시안 G: 매직쇼 — 별가루를 흘리는 빛의 점이 마법봉처럼 길을 그리고, 소용돌이 모래가 되어 문구로, 다시 점으로 응축되어 ‘퐁’ 하고 사라진다 ----------
TG = dict(dot0=0.4, grow0=1.2, grow1=3.0, trav0=3.2, trav1=5.0, tab0=5.0, hop=0.70, hold=0.26, gat0=13.9, gdur=1.9, txt=16.4, shim=17.3, shr0=19.0, sdur=1.8, swell=21.2, poof=22.0, T=23.1)
EVM = {}
for _ds, _nm, _l in EVENTS: EVM[int(_ds[5:7])] = EVM.get(int(_ds[5:7]), 0) + 1
PAUSE = [((1.55 if V5 else 0.95) + 0.35 * (EVM[m + 1] - 1)) if (m + 1) in EVM else 0.0 for m in range(12)]          # 행사가 있는 달에서는 점이 잠시 머문다
TA = []; _off = 0.0
for _k in range(12): TA.append(TG['tab0'] + TG['hop'] * _k + _off); _off += PAUSE[_k]
for _key in ('gat0', 'txt', 'shim', 'shr0', 'swell', 'poof', 'T'): TG[_key] += _off
_kt, _ki = [], []
for _k in range(12): _kt += [TA[_k], (TA[_k + 1] - (TG['hop'] - TG['hold'])) if _k < 11 else TA[_k] + TG['hold']]; _ki += [NIDX[_k], NIDX[_k]]
IDXF = PchipInterpolator(_kt, _ki)
def idx_at(t): return 0.0 if t <= TA[0] else float(IDXF(min(t, _kt[-1])))
def dotpos(t):
    c = np.array([W / 2, H / 2], np.float64)
    if t < TG['trav0']: return c
    if t < TG['tab0']:
        s = smooth((t - TG['trav0']) / (TG['trav1'] - TG['trav0'])); P1 = PATH[0].astype(np.float64); C1 = np.array([W * 0.66, H * 0.02]); C2 = np.array([W * 0.10, H * 0.04])
        return (1 - s) ** 3 * c + 3 * (1 - s) ** 2 * s * C1 + 3 * (1 - s) * s * s * C2 + s ** 3 * P1
    h = idx_at(t); return np.array([np.interp(h, np.arange(len(PATH)), PATH[:, 0]), np.interp(h, np.arange(len(PATH)), PATH[:, 1])], np.float64)
GOLD = np.array([255, 226, 160], np.float32)
def _dust():
    rs = np.random.RandomState(21); P_ = []
    def add(ts, x, y, vx, vy, life, base): P_.append((ts, x, y, vx, vy, life, base, rs.rand() * 6.28))
    for ts in np.arange(TG['dot0'] + 0.4, TG['gat0'], 1 / 60.0):
        x, y = dotpos(ts); mv = 1.0 if (TG['trav0'] < ts < TG['trav1'] or (TG['tab0'] < ts < TA[-1] + 0.3)) else 0.5
        if rs.rand() > mv: continue
        a = rs.rand() * 6.28; sp = 6 + rs.rand() * 18; add(ts, x + rs.randn() * 2, y + rs.randn() * 2, np.cos(a) * sp, np.sin(a) * sp + 8, 0.9 + rs.rand() * 1.0, 0.45 + rs.rand() * 0.5)
    for ta in TA:
        x, y = dotpos(ta + 0.01)
        for _ in range(28):
            a = rs.rand() * 6.28; sp = 25 + rs.rand() * 85; add(ta, x, y, np.cos(a) * sp, np.sin(a) * sp, 0.9 + rs.rand() * 0.9, 0.55 + rs.rand() * 0.4)
    return np.array(P_, np.float32)
STARS = np.array([(rs_[0] * W, rs_[1] * H, 0.05 + rs_[2] * 0.15, 4 + rs_[3] * 5, rs_[4] * 6.28) for rs_ in np.random.RandomState(5).rand(46, 5)], np.float32)
_EVP = {}
_EVPL = {}
_PG = None
def _pill_geom():
    """모든 행사명 배지가 같은 폭·같은 높이: 가장 긴 이름에 맞춘다"""
    global _PG
    if _PG is None:
        f = F(XB, 14); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4))); wd = max(d0.textbbox((0, 0), nm_, font=f, anchor='lt')[2] for _ds, nm_, _l in EVENTS)
        ih = d0.textbbox((0, 0), '가나다 안 Ay', font=f, anchor='lt'); ih = ih[3] - ih[1]; P, PV = sc(10), sc(5); _PG = dict(f=f, P=P, PV=PV, pw=int(wd + 2 * P), ph=int(ih + 2 * PV))
    return _PG
def PILL_STEP(): return _pill_geom()['ph'] + sc(9)            # 배지와 배지 사이 여백 동일
def ev_label5(fr, nm, cx, cy, age):
    """5단계: 금색 이름표(폭 모두 동일, 간격 동일)가 가까운 오른쪽 아래에서 날아와(빠르게 출발, 부드럽게 감속) 제자리에 붙는다"""
    u = (age - 0.3) / 0.85
    if u <= 0: return fr
    G = _pill_geom()
    if nm not in _EVPL:
        f = G['f']; d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4))); bb = d0.textbbox((0, 0), nm, font=f, anchor='lt'); pw, ph = G['pw'], G['ph']; m_ = sc(7)
        w, h = pw + 2 * m_, ph + 2 * m_; im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([m_, m_, m_ + pw, m_ + ph], radius=ph / 2, fill=(255, 211, 107, 255))
        d.text((w / 2 - (bb[0] + bb[2]) / 2, h / 2 - (bb[1] + bb[3]) / 2), nm, font=f, fill=(30, 30, 40, 255), anchor='lt'); _EVPL[nm] = np.array(im)
    lay = _EVPL[nm]; uu = min(1.0, u); e = 1 - (1 - uu) ** 3
    x = cx + sc(140) * (1 - e); y = cy + sc(37) * (1 - e); scl = 1.3 - 0.3 * e; rot = 5 * (1 - e); al = min(1.0, u * 4)
    hh, ww = lay.shape[:2]; OW, OH = int(ww * 1.6), int(hh * 2.0); M = cv2.getRotationMatrix2D((ww / 2, hh / 2), rot, scl); M[0, 2] += (OW - ww) / 2; M[1, 2] += (OH - hh) / 2
    big = cv2.warpAffine(lay, M, (OW, OH), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0)); blit_sub(fr, big, x, y, al); return fr
def ev_label(fr, nm, cx, cy, age):
    """행사 이름: 금빛 가루가 모여 글자로 변신한다(툭 나타나지 않는다)"""
    if V5: return ev_label5(fr, nm, cx, cy, age)
    if age <= 0.3: return fr
    lay = tlayer('◆ ' + nm, 15, BOLD, C_EV); h, w = lay.shape[:2]; x0, y0 = cx - w / 2, cy - h / 2
    if nm not in _EVP:
        ys, xs = np.nonzero(lay[..., 3] > 110); rs = np.random.RandomState(sum(map(ord, nm))); k = rs.choice(len(ys), min(len(ys), 420), replace=False); n = len(k)
        _EVP[nm] = dict(xs=xs[k].astype(np.float32), ys=ys[k].astype(np.float32), ox=(rs.randn(n) * 38).astype(np.float32), oy=(rs.randn(n) * 26 - 30).astype(np.float32), dl=(rs.rand(n) * 0.35).astype(np.float32), ph=(rs.rand(n) * 6.28).astype(np.float32))
    g = _EVP[nm]; u = np.clip((age - 0.30 - g['dl']) / 0.85, 0, 1); ta = smooth((age - 1.0) / 0.45)
    if ta < 0.999:
        e = u * u * (3 - 2 * u); mv = u > 0
        if mv.any():
            em = e[mv]; sw = np.sin(np.pi * em); ph = g['ph'][mv]
            x = x0 + g['xs'][mv] + g['ox'][mv] * (1 - em) + 8 * sw * np.sin(ph + 3 * em); y = y0 + g['ys'][mv] + g['oy'][mv] * (1 - em) + 6 * sw * np.cos(ph + 3 * em)
            k = (0.55 * sw)[:, None]; col = np.array(C_EV, np.float32) * (1 - k) + GOLD * k
            A, C = _bsplat(x, y, np.full(len(x), 0.9 * (1 - ta), np.float32), col.astype(np.float32)); fr = _addlayer(fr, A, C)
    if ta > 0.003: put_at(fr, lay, cx, cy, ta)
    return fr
GA = None
def table_g(t):
    fr = BG.copy(); Q = 16; N = len(PATH); h = idx_at(t); pl = (PATH * Q).astype(np.int32).reshape(-1, 1, 2); hi = int(h)
    if hi >= 1: cv2.polylines(fr, [pl[:hi + 1]], False, C_NOW, 3 * S, cv2.LINE_AA, 4)
    for m in range(12):
        age = t - TA[m]
        if age < 0: continue
        cx, cy = NODES[m]; an = smooth(age / 0.8)
        if m not in _D: _D[m] = _circle(pick(m + 1, False)['pid'], sc(33))
        spr = _D[m]; sc_ = 0.78 + 0.22 * an
        if sc_ < 0.999: spr = cv2.resize(spr, (int(spr.shape[1] * sc_), int(spr.shape[0] * sc_)), interpolation=cv2.INTER_AREA)
        if 0 < age < 1.1:
            ov = fr.copy(); cv2.circle(ov, (int(cx * Q), int(cy * Q)), int((36 + 34 * smooth(age / 1.1)) * S * Q), C_NOW, 2 * S, cv2.LINE_AA, 4); fr = cv2.addWeighted(ov, 0.5 * (1 - age / 1.1), fr, 1 - 0.5 * (1 - age / 1.1), 0)
        blit(fr, spr, cx, cy, an)
        put_at(fr, tlayer(f'{m + 1}월', 18, XB, (255, 255, 255), 0), cx, cy + sc(33) + sc(17 if V5 else 24) + (1 - an) * sc(8), an)
        evs = [nm for ds, nm, l in EVENTS if int(ds[5:7]) == m + 1]
        for j, nm in enumerate(evs): fr = ev_label(fr, nm, cx, cy + sc(33) + (sc(45) + PILL_STEP() * j if V5 else sc(44) + sc(17) * j), age - 0.12 * j)
    return fr
def _polar(sx, sy, tx, ty):
    cx, cy = W / 2, H / 2; rs_ = np.hypot(sx - cx, sy - cy); rt = np.hypot(tx - cx, ty - cy); a_s = np.arctan2(sy - cy, sx - cx); a_t = np.arctan2(ty - cy, tx - cx)
    d = (a_t - a_s + np.pi) % (2 * np.pi) - np.pi; return rs_.astype(np.float32), rt.astype(np.float32), a_s.astype(np.float32), d.astype(np.float32)
def _gsetup():
    global GA, SAND
    if SAND is None: SAND = _sand_setup()
    rs = np.random.RandomState(13); mk = SAND[0]; tys, txs = np.nonzero(mk > 40)
    full = table_g(TG['gat0'] - 0.01); dif = np.abs(full.astype(np.int16) - BG.astype(np.int16)).sum(2) > 40; ys, xs = np.nonzero(dif)
    if len(ys) > 70000: k = rs.choice(len(ys), 70000, replace=False); ys, xs = ys[k], xs[k]
    n = len(ys); ti = rs.randint(0, len(tys), n); sx, sy = xs.astype(np.float32), ys.astype(np.float32); tx, ty = txs[ti].astype(np.float32), tys[ti].astype(np.float32)
    r1, r2, a1, da = _polar(sx, sy, tx, ty); rmax = max(r1.max(), 1)
    g = dict(full=full, ys=ys, xs=xs, col=full[ys, xs].astype(np.float32), r1=r1, r2=r2, a1=a1, da=da, sp=(0.7 + rs.rand(n) * 0.9).astype(np.float32), dl=(0.55 * rs.rand(n) + 0.7 * (1 - r1 / rmax)).astype(np.float32))
    n2 = min(44000, len(tys) * 2); j = rs.randint(0, len(tys), n2); sx2, sy2 = txs[j].astype(np.float32), tys[j].astype(np.float32); tx2 = (W / 2 + rs.randn(n2) * 2.0).astype(np.float32); ty2 = (H / 2 + rs.randn(n2) * 2.0).astype(np.float32)
    q1, q2, b1, db = _polar(sx2, sy2, tx2, ty2)
    g2 = dict(r1=q1, r2=q2, a1=b1, da=db, sp=-(0.7 + rs.rand(n2) * 0.9).astype(np.float32), dl=(0.8 * rs.rand(n2)).astype(np.float32))
    blur = cv2.GaussianBlur(mk.astype(np.float32) / 255.0, (0, 0), 14 * S)
    GA = (g, g2, blur, np.nonzero(mk > 40))
def _vortex(fr, gg, tl, dur, spin, colsrc, coltgt, alpha):
    u = np.clip((tl - gg['dl']) / dur, 0, 1); e = u * u * (3 - 2 * u); mv = u > 0
    if not mv.any(): return fr, mv
    e = e[mv]; r = gg['r1'][mv] + (gg['r2'][mv] - gg['r1'][mv]) * e; sw = np.sin(np.pi * e); ang = gg['a1'][mv] + gg['da'][mv] * e + spin * gg['sp'][mv] * sw
    x = W / 2 + r * np.cos(ang); y = H / 2 + r * np.sin(ang); k = e[:, None]; tint = (0.6 * sw)[:, None]
    cs = colsrc[mv] if colsrc.ndim == 2 else np.broadcast_to(colsrc, (len(x), 3)); col = (cs * (1 - k) + np.broadcast_to(coltgt, (len(x), 3)) * k) * (1 - tint) + GOLD * tint
    A, C = _bsplat(x, y, np.full(len(x), alpha, np.float32), col.astype(np.float32)); A = np.clip(A, 0, 1)
    return np.clip(fr.astype(np.float32) * (1 - A[..., None]) + C, 0, 255).astype(np.uint8), mv
def _addlayer(fr, A, C, k=1.0):
    A = np.clip(A, 0, 1); return np.clip(fr.astype(np.float32) * (1 - A[..., None]) + C * k, 0, 255).astype(np.uint8)
DUST = None
def frameG(f, T=None):
    global DUST
    t = f / FPS
    if GA is None: _gsetup()
    if DUST is None: DUST = _dust()
    g, g2, blur, (tys, txs) = GA; WH = np.array([255, 255, 255], np.float32); mk = SAND[0].astype(np.float32) / 255.0
    # 장면 바탕
    if t < TG['tab0']: fr = BG.copy()
    elif t < TG['gat0']: fr = table_g(t)
    elif t < TG['shr0']:
        tl = t - TG['gat0']; u = np.clip((tl - g['dl']) / TG['gdur'], 0, 1); st = u > 0
        fd = smooth((tl - 0.3) / 1.8) if V5 else 0.0                                   # 5단계: 모래로 뽑히지 않은 나머지 픽셀(잔상)도 함께 서서히 지움
        fr = g['full'].copy() if fd <= 0 else (BG.astype(np.float32) + (g['full'].astype(np.float32) - BG.astype(np.float32)) * (1 - fd)).astype(np.uint8)
        fr[g['ys'][st], g['xs'][st]] = BG[g['ys'][st], g['xs'][st]]
    else: fr = BG.copy()
    # 은은한 별빛 (아주 느린 반짝임)
    sa = smooth((t - 0.8) / 1.6); xs_ = STARS[:, 0]; ys_ = STARS[:, 1]; al = STARS[:, 2] * (0.6 + 0.4 * np.sin(2 * np.pi * t / STARS[:, 3] + STARS[:, 4])) * sa
    A, C = _bsplat(xs_, ys_, al.astype(np.float32), np.tile(np.array([205, 220, 250], np.float32), (len(xs_), 1))); fr = _addlayer(fr, A, C)
    # 변신 파티클
    if TG['gat0'] <= t < TG['shr0']:
        tl = t - TG['gat0']; pa = 0.95 * (1 - smooth((t - TG['shim']) / 1.0))
        fr, _ = _vortex(fr, dict(g, **{}), tl, TG['gdur'], 2.4, g['col'], WH, pa)
        ta = smooth((t - TG['txt']) / 1.0)
        if ta > 0.003:
            gl = blur * (0.30 + 0.12 * np.sin(2 * np.pi * (t - TG['txt']) / 3.2)) * ta; A0 = mk * ta
            fr = np.clip(fr.astype(np.float32) + gl[..., None] * np.array([255, 225, 160], np.float32) * 0.9, 0, 255)
            fr = (fr * (1 - A0[..., None]) + 255.0 * A0[..., None]).astype(np.uint8)
            if t > TG['shim']:       # 글자 위로 지나가는 금빛 빛줄기
                bx = W * (0.12 + 0.76 * smooth((t - TG['shim']) / 1.6)); band = np.exp(-((np.arange(W, dtype=np.float32) - bx) / (70.0 * S)) ** 2)[None, :] * mk * 0.85 * (1 - smooth((t - TG['shim'] - 1.4) / 0.5))
                fr = np.clip(fr.astype(np.float32) * (1 - band[..., None]) + np.array([255, 214, 120], np.float32) * band[..., None], 0, 255).astype(np.uint8)
    elif t >= TG['shr0']:
        tl = t - TG['shr0']; ca = 1 - smooth(tl / 0.5)
        if ca > 0.003:
            fr = np.clip(fr.astype(np.float32) + blur[..., None] * 0.3 * ca * np.array([255, 225, 160], np.float32), 0, 255); A0 = mk * ca; fr = (fr * (1 - A0[..., None]) + 255.0 * A0[..., None]).astype(np.uint8)
        fr, _ = _vortex(fr, g2, tl, TG['sdur'], 2.4, WH, np.array([255, 235, 175], np.float32), 0.9)
    # 별가루
    ts, x0, y0, vx, vy, life, base, ph = DUST.T; age = t - ts; m = (age > 0) & (age < life)
    if m.any():
        a_ = age[m]; x = x0[m] + vx[m] * S * a_ * np.exp(-a_ * 0.8); y = y0[m] + vy[m] * S * a_ * np.exp(-a_ * 0.8)
        al = base[m] * (1 - a_ / life[m]) ** 1.4 * (0.75 + 0.25 * np.sin(a_ * 8 + ph[m])); A, C = _bsplat(x, y, al.astype(np.float32), np.tile(np.array([255, 232, 175], np.float32), (len(x), 1)))
        fr = _addlayer(fr, A, C)
    # 빛의 점
    c = dotpos(t); hide = smooth((t - TG['gat0']) / 0.6)
    if TG['dot0'] <= t < TG['gat0']:
        da = smooth((t - TG['dot0']) / 1.0) * (1 - hide); r = (2.4 + 5.6 * smooth((t - TG['grow0']) / (TG['grow1'] - TG['grow0']))) * (1 + 0.07 * np.sin(2 * np.pi * t / 1.7))
        fr = dotg(fr, c[0], c[1], r, da, 0.8 + 0.5 * smooth((t - TG['grow0']) / 1.8))
    if t >= TG['shr0']:
        da = smooth((t - (TG['shr0'] + 1.2)) / 1.0); r = 8.0 * (1 + 0.35 * smooth((t - TG['swell']) / 0.8)); mvs = smooth((t - TG['poof']) / 1.1)
        if t < TG['poof']: fr = dotg(fr, W / 2, H / 2, r, da, 1.0 + 0.9 * smooth((t - TG['swell']) / 0.8))
        else:                                  # 점이 본편 하단 시간표의 1월 위치로 이동 → 진행 점이 된다
            fr = hud(fr, 1.0, smooth((t - TG['poof']) / 0.9)); P0 = np.array([W / 2, H / 2]); P1 = np.array([BAR_X0, LINE_Y]); C1 = np.array([W * 0.12, H * 0.62])
            pt = (1 - mvs) ** 2 * P0 + 2 * (1 - mvs) * mvs * C1 + mvs ** 2 * P1
            for i in range(6, -1, -1):
                q = max(0.0, mvs - i * 0.035); pp = (1 - q) ** 2 * P0 + 2 * (1 - q) * q * C1 + q ** 2 * P1
                fr = dotg(fr, pp[0], pp[1], r * (1 - 0.3 * mvs) * (1 - 0.06 * i), 1.0 if i == 0 else 0.10 * (1 - i / 7), 1.0 if i == 0 else 0.3)
    return fr

def make_sfx_g(path, T=24.4, sr=44100):
    from scipy.io import wavfile
    from scipy.signal import butter, lfilter
    n = int(T * sr); out = np.zeros(n, np.float32); rs = np.random.RandomState(9)
    def put(t0, sig, vol): i = int(t0 * sr); sig = sig[:max(0, n - i)]; out[i:i + len(sig)] += (sig * vol).astype(np.float32)
    def tt(d): return np.arange(int(d * sr)) / sr
    def bell(fq, d=1.0, soft=0.015):
        x = tt(d); env = np.minimum(1, x / soft) * np.exp(-x * 4.5 / d); return (np.sin(2 * np.pi * fq * x) + 0.33 * np.sin(2 * np.pi * fq * 2.76 * x) * np.exp(-x * 6) + 0.18 * np.sin(2 * np.pi * fq * 4.1 * x) * np.exp(-x * 9)) * env
    def sweep(d, lo, hi, rev=False):
        x = tt(d); nz = rs.randn(len(x)).astype(np.float32); env = np.sin(np.pi * np.clip(x / d, 0, 1) ** (1.5 if rev else 0.7)) ** 1.6; o = np.zeros_like(nz); seg = 2048
        for i0 in range(0, len(nz), seg):
            c = lo + (hi - lo) * (i0 / len(nz)); b, a = butter(2, [max(60, c * 0.6) / (sr / 2), min(0.95, c * 1.4 / (sr / 2))], btype='band'); chunk = lfilter(b, a, nz[max(0, i0 - 64):i0 + seg]); o[i0:i0 + seg] = chunk[-len(nz[i0:i0 + seg]):]
        return o * env / (np.abs(o).max() + 1e-6)
    def glide(d, f0, f1): x = tt(d); return np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * (x / d) ** 1.6) / sr) * np.sin(np.pi * x / d) ** 2
    def sparkle(t0, cnt, vol):
        for i in range(cnt): put(t0 + i * 0.045 + rs.rand() * 0.03, bell([2093, 2349, 2637, 3136, 3520][rs.randint(0, 5)], 0.7), vol * (1 - i / (cnt + 2)))
    put(TG['dot0'] + 0.1, bell(1568, 0.6), 0.20); put(TG['grow0'], glide(1.8, 380, 980), 0.11)
    put(TG['trav0'], sweep(1.8, 700, 3200), 0.17); sparkle(TG['trav0'] + 0.3, 8, 0.045)
    for m in range(12):
        put(TA[m], bell([523, 587, 659, 784, 880, 1047, 1175, 1319, 1568, 1760, 1976, 2093][m], 1.0), 0.15); sparkle(TA[m] + 0.05, 3, 0.05)
    put(TG['gat0'], sweep(3.4, 400, 3400), 0.32); put(TG['txt'] + 0.1, sum(bell(fq, 2.4, 0.12) for fq in (523, 659, 784)), 0.12)
    put(TG['shim'], glide(1.6, 900, 2600), 0.07); sparkle(TG['shim'] + 0.1, 8, 0.05)
    put(TG['shr0'], sweep(2.6, 3000, 450, rev=True), 0.28); put(TG['swell'], glide(0.9, 500, 1500), 0.10)
    put(TG['poof'], bell(2093, 0.9, 0.004) + 0.6 * bell(3136, 0.9, 0.004), 0.17); x = tt(0.5); put(TG['poof'], np.sin(2 * np.pi * np.cumsum(520 - 380 * x / 0.5) / sr) * np.exp(-x * 7), 0.11); sparkle(TG['poof'] + 0.12, 10, 0.06)
    if V5:
        for m in range(12):
            for j, _q in enumerate([q for q in EVENTS if int(q[0][5:7]) == m + 1]):
                t_ = TA[m] + 0.3 + 0.12 * j; put(t_, sweep(0.85, 450, 4200) * 1.0, 0.62); put(t_ + 0.05, glide(0.75, 500, 2300), 0.16)         # 휘~ (더 길고 크게)
                x_ = tt(0.32); thump = np.sin(2 * np.pi * np.cumsum(170 - 110 * np.minimum(1, x_ / 0.12)) / sr) * np.exp(-x_ * 11)               # 안착: 낮은 '쿵' + 짧은 '딱' + 밝은 종소리
                click = np.convolve(rs.randn(len(x_)).astype(np.float32), np.ones(6, np.float32) / 6, 'same') * np.exp(-x_ * 90)
                put(t_ + 0.77, thump, 0.75); put(t_ + 0.77, click, 0.45); put(t_ + 0.77, bell(784, 0.5, 0.003) + 0.5 * bell(1568, 0.5, 0.003), 0.20)
    pad = (np.sin(2 * np.pi * 110 * np.arange(n) / sr) + 0.6 * np.sin(2 * np.pi * 165 * np.arange(n) / sr)) * np.sin(np.pi * np.arange(n) / n) ** 2 * 0.012; out += pad.astype(np.float32)
    out /= max(1.0, np.abs(out).max() / 0.85); wavfile.write(path, sr, (np.stack([out, out], 1) * 32767).astype(np.int16))

if __name__ == '__main__':
    opt = sys.argv[1].upper(); out = sys.argv[2]
    fn, T = {'A': (frameA, 10.0), 'B': (frameB, 10.0), 'C': (frameC, 11.0), 'D': (frameD, 12.0), 'E': (frameE, 17.6), 'F': (frameF, 23.6), 'G': (frameG, 24.4)}[opt]
    if opt == 'G': T = TG['poof'] + 1.1
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(int(T * FPS)): ff.stdin.write(np.ascontiguousarray(fn(f, T)).tobytes())
    ff.stdin.close(); ff.wait()
    bars = int(T / 3.33) + 1
    json.dump(dict(bpm=72, total_beats=int(T * 1.2), energy=[0.3] + [0.5] * bars, cuts=[]), open('cues_intro.json', 'w'))
    if opt == 'F': make_sfx('introF_sfx.wav')
    if opt == 'G': make_sfx_g('introG_sfx.wav', T=T + 0.4)
    print('done', opt, T, file=sys.stderr)
