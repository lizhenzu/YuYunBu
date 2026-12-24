# 마무리 영상 시안: 금빛 점이 지나가며 동그라미 테두리를 빠르게 그리고, 그 안에 FaceOut 얼굴 사진이 한 장씩 켜진다.
#   python ending_sketch.py FACE_DIR out_silent.mp4      (YB_SCALE=2 → 1080p)
# 얼굴 사진은 공개 저장소에 올리지 않는다(코드만 커밋).
import os, sys, glob, math, json, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__)); FONT = os.path.join(HERE, 'fonts') + '/'
S = int(os.environ.get('YB_SCALE', '1')); W, H, FPS = 960 * S, 540 * S, 30
NFACE = int(os.environ.get('YB_FACES', '36'))
def sc(v): return int(round(v * S))
def F(n, size): return ImageFont.truetype(FONT + n, max(1, int(size * S)))
BOLD, MED, XB = 'Pretendard-Bold.otf', 'Pretendard-Medium.otf', 'Pretendard-ExtraBold.otf'
C_NOW = (255, 211, 107); C_TEXT2 = (159, 176, 201)
def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

# ---------- 배경 ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG = np.array([14, 22, 38], np.float32) + (np.array([24, 38, 62], np.float32) - np.array([14, 22, 38], np.float32)) * (yy / H)[..., None]
BG = BG + (np.exp(-(((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - H * 0.47) / (H * 0.5)) ** 2)) * 14)[..., None]
BG = BG * (1 - 0.32 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2)[..., None]
BG = np.clip(BG + np.random.RandomState(1).randn(H, W, 1) * 0.8, 0, 255).astype(np.uint8)
STARS = np.random.RandomState(5).rand(46, 5)

def blit(fr, card, cx, cy, alpha=1.0):
    h, w = card.shape[:2]; x, y = int(round(cx - w / 2)), int(round(cy - h / 2)); x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0.002: return
    c = card[y0 - y:y1 - y, x0 - x:x1 - x]; a = c[..., 3:4].astype(np.float32) / 255.0 * alpha; reg = fr[y0:y1, x0:x1].astype(np.float32)
    fr[y0:y1, x0:x1] = (reg * (1 - a) + c[..., :3].astype(np.float32) * a).astype(np.uint8)
_TL = {}
def tlayer(txt, size, fn=BOLD, col=(255, 255, 255), track=0):
    k = (txt, size, fn, col, track)
    if k not in _TL:
        f = F(fn, size); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4))); wd = [d0.textlength(c, font=f) for c in txt]
        w = int(sum(wd) + track * S * (len(txt) - 1)) + sc(24); h = int(size * S * 1.6); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = sc(12)
        for c, cw in zip(txt, wd): d.text((x + 1.5 * S, h / 2 + 2 * S), c, font=f, fill=(0, 0, 0, 120), anchor='lm'); d.text((x, h / 2), c, font=f, fill=col + (255,), anchor='lm'); x += cw + track * S
        _TL[k] = np.array(im)
    return _TL[k]
def dot(fr, x, y, r, a=1.0, g=1.0):
    Q = 16
    for rr, aa in ((r * 3.4, 0.10), (r * 2.3, 0.16), (r * 1.55, 0.28)):
        ov = fr.copy(); cv2.circle(ov, (int(x * Q), int(y * Q)), max(1, int(rr * Q)), C_NOW, -1, cv2.LINE_AA, 4); fr = cv2.addWeighted(ov, aa * a * g, fr, 1 - aa * a * g, 0)
    ov = fr.copy(); cv2.circle(ov, (int(x * Q), int(y * Q)), max(1, int(r * Q)), (255, 244, 214), -1, cv2.LINE_AA, 4); return cv2.addWeighted(ov, a, fr, 1 - a, 0)
def ring(fr, cx, cy, r, p, a=1.0, col=C_NOW, th=2):
    if p <= 0.002: return fr
    Q = 16; ov = fr.copy(); cv2.ellipse(ov, (int(cx * Q), int(cy * Q)), (int(r * Q), int(r * Q)), 0, -90, -90 + 360 * min(1, p), col, max(1, int(th * S)), cv2.LINE_AA, 4)
    return cv2.addWeighted(ov, a, fr, 1 - a, 0)

# ---------- 얼굴 선택 (선명한 것 위주, 파일 순서로 고르게) ----------
def pick_faces(face_dir, n):
    fs = sorted(glob.glob(os.path.join(face_dir, '*.jp*g')) + glob.glob(os.path.join(face_dir, '*.png')))
    cand = []
    for f in fs:
        try:
            im = ImageOps.exif_transpose(Image.open(f)).convert('RGB')
            if min(im.size) < 110: continue
            g = cv2.cvtColor(np.array(im.resize((128, 128))), cv2.COLOR_RGB2GRAY); cand.append((float(cv2.Laplacian(g, cv2.CV_64F).var()), f))
        except Exception: pass
    top = sorted(cand, reverse=True)[:max(n * 5, 120)]; top = sorted(f for _, f in top)
    idx = np.linspace(0, len(top) - 1, n).astype(int); return [top[i] for i in idx]
def avatar(path, r):
    im = ImageOps.exif_transpose(Image.open(path)).convert('RGB'); s = min(im.size); l, t = (im.width - s) // 2, int((im.height - s) * 0.4)
    d = 2 * r; ph = np.array(im.crop((l, t, l + s, t + s)).resize((d, d), Image.LANCZOS)); ph = np.clip(ph.astype(np.float32) * np.array([1.03, 1.0, 0.96]), 0, 255).astype(np.uint8)
    big = Image.new('L', (d * 4, d * 4), 0); ImageDraw.Draw(big).ellipse([0, 0, d * 4 - 1, d * 4 - 1], fill=255); mk = np.array(big.resize((d, d), Image.LANCZOS))
    return np.dstack([ph, mk])

# ---------- 배치: 4줄 x 9칸, 지그재그 순서 ----------
ROWS, COLS = 4, 9; R = sc(36)
def layout():
    pts = []
    for row in range(ROWS):
        cols = list(range(COLS)) if row % 2 == 0 else list(range(COLS - 1, -1, -1))
        for c in cols: pts.append((sc(104) + c * sc(94) + (sc(0) if row % 2 == 0 else sc(0)), sc(112) + row * sc(104)))
    return pts
NODES = layout()[:NFACE]
STEP = [0.42 - 0.14 * i / max(1, NFACE - 1) for i in range(NFACE)]     # 갈수록 조금씩 빨라짐
TA = [1.0 + sum(STEP[:i]) for i in range(NFACE)]                        # 각 칸에 점이 도착하는 시각
RING_T = 0.14                                                             # 테두리 그리는 시간(빠르게)
POP = 0.40                                         # 사진이 '뽕' 튀어나오는 시간
T_FILL = TA[-1] + POP + 0.5
MSG = ['함께여서 행복했습니다.', '우리의 이야기는 여기서 끝나지 않습니다.', '2027년, 새로운 이야기로 다시 만나요.', '시청해 주셔서 감사합니다.']
TB = T_FILL + 1.3                                  # 점이 가운데에서 모래로 흩어지는 시각
MT = [dict(ta=TB, tr=TB + 4.4, kind='burst'), dict(ta=TB + 4.4, tr=TB + 9.0, kind='wind'), dict(ta=TB + 9.0, tr=TB + 13.6, kind='wind'), dict(ta=TB + 13.6, tr=TB + 19.6, kind='wind')]   # 모이기 시작 / 흩어지기 시작
DUR = MT[-1]['tr'] + 2.6
AV = None
def setup(face_dir):
    global AV, FACES
    FACES = pick_faces(face_dir, NFACE); AV = [avatar(f, R) for f in FACES]
    json.dump([os.path.basename(f) for f in FACES], open('ending_faces.json', 'w'), ensure_ascii=False)

SANDC = np.array([236, 208, 152], np.float32)
def bsplat(x, y, w, col):
    x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64); fx = x - x0; fy = y - y0; A = np.zeros(H * W, np.float32); C = np.zeros((H * W, 3), np.float32)
    for dx, dy, ww in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        xi = x0 + dx; yi = y0 + dy; ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H); idx = (yi * W + xi)[ok]; a = (ww * w)[ok]
        A += np.bincount(idx, a, H * W).astype(np.float32)
        for c in range(3): C[:, c] += np.bincount(idx, a * col[ok, c], H * W).astype(np.float32)
    return A.reshape(H, W), C.reshape(H, W, 3)
def text_mask(txt, size):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).text((W / 2, H * 0.47), txt, font=F(BOLD, size), fill=255, anchor='mm'); return np.array(m)
SM = None
def sand_setup():
    global SM
    rs = np.random.RandomState(4); SM = []
    for i, (m, md) in enumerate(zip(MSG, MT)):
        mk = text_mask(m, 40 if len(m) < 20 else 33); ys, xs = np.nonzero(mk > 40); n = min(24000, int(len(xs) * 1.4)); j = rs.randint(0, len(xs), n)
        g = dict(mk=mk.astype(np.float32) / 255.0, tx=xs[j].astype(np.float32), ty=ys[j].astype(np.float32), dl=(rs.rand(n) * 0.7).astype(np.float32), ph=(rs.rand(n) * 6.28).astype(np.float32),
                 dr=rs.rand(n, 2).astype(np.float32) * 2 - 1, bk=(40 + rs.rand(n) * 160).astype(np.float32), sy=(rs.rand(n) * H).astype(np.float32), sx=(-30 - rs.rand(n) * 380).astype(np.float32),
                 vx=(60 + rs.rand(n) * 150).astype(np.float32), ax=(120 + rs.rand(n) * 260).astype(np.float32), vy=((rs.rand(n) - 0.5) * 50 - 12).astype(np.float32), life=(1.0 + rs.rand(n) * 1.0).astype(np.float32),
                 dl2=(0.55 * (xs[j] / W) + 0.25 * rs.rand(n)).astype(np.float32))
        SM.append(g)
def sand_msg(fr, i, t):
    g = SM[i]; md = MT[i]; ta, tr = md['ta'], md['tr']
    if t < ta: return fr
    tx, ty = g['tx'], g['ty']
    if t < tr:
        u = np.clip((t - ta - g['dl']) / 1.7, 0, 1); e = u * u * (3 - 2 * u); mv = u > 0
        if not mv.any(): return fr
        e_ = e[mv]; tx_, ty_ = tx[mv], ty[mv]; sw = np.sin(np.pi * e_)
        if md['kind'] == 'burst':
            cx, cy = W / 2, H * 0.47; x = cx + (tx_ - cx) * e_ + g['dr'][mv, 0] * g['bk'][mv] * sw; y = cy + (ty_ - cy) * e_ + g['dr'][mv, 1] * g['bk'][mv] * sw
        else:
            x = g['sx'][mv] + (tx_ - g['sx'][mv]) * e_; y = g['sy'][mv] + (ty_ - g['sy'][mv]) * e_ + 26 * np.sin(g['ph'][mv] + e_ * 5) * sw
        k = (0.55 * sw)[:, None]; col = (np.array([255, 255, 255], np.float32) * (1 - k) + SANDC * k) * np.ones((len(x), 1), np.float32); al = np.full(len(x), 0.85, np.float32)
        A, C = bsplat(x, y, al, col); A = np.clip(A, 0, 1); fr = np.clip(fr.astype(np.float32) * (1 - A[..., None]) + C, 0, 255).astype(np.uint8)
        ca = smooth((t - ta - 1.6) / 0.9)
        if ca > 0.003: m = g['mk'] * ca; fr = (fr.astype(np.float32) * (1 - m[..., None]) + 255.0 * m[..., None]).astype(np.uint8)
    else:
        age = t - tr - g['dl2']; mv = (age > 0) & (age < g['life'])
        ca = 1 - smooth((t - tr) / 0.5)
        if ca > 0.003: m = g['mk'] * ca; fr = (fr.astype(np.float32) * (1 - m[..., None]) + 255.0 * m[..., None]).astype(np.uint8)
        # 아직 안 날아간 입자(글자 위)
        stay = age <= 0
        if stay.any():
            al = np.full(int(stay.sum()), 0.8 * (1 - smooth((t - tr) / 0.5)), np.float32); A, C = bsplat(tx[stay], ty[stay], al, np.full((int(stay.sum()), 3), 255.0, np.float32)); A = np.clip(A, 0, 1); fr = np.clip(fr.astype(np.float32) * (1 - A[..., None]) + C, 0, 255).astype(np.uint8)
        if mv.any():
            a_ = age[mv]; x = tx[mv] + g['vx'][mv] * a_ + 0.5 * g['ax'][mv] * a_ ** 2; y = ty[mv] + g['vy'][mv] * a_ + 10 * np.sin(g['ph'][mv] + a_ * 3) * np.minimum(a_, 1)
            al = (0.9 * (1 - (a_ / g['life'][mv])) ** 1.3).astype(np.float32); k = np.clip(a_ / 0.4, 0, 1)[:, None]; col = np.array([255, 255, 255], np.float32) * (1 - k) + SANDC * k
            A, C = bsplat(x, y, al, col.astype(np.float32)); A = np.clip(A, 0, 1); fr = np.clip(fr.astype(np.float32) * (1 - A[..., None]) + C, 0, 255).astype(np.uint8)
    return fr

def dotpos(t):
    """점은 칸 중심에서 중심으로 짧은 호를 그리며 건너뛴다. (칸에 닿으면 사진으로 변신)"""
    if t <= TA[0]:
        e = smooth((t - (TA[0] - 0.6)) / 0.6); return NODES[0][0] - sc(70) * (1 - e), NODES[0][1] - sc(34) * (1 - e)
    i = max(0, int(np.searchsorted(TA, t, side='right')) - 1)
    if i + 1 >= NFACE: return NODES[i]
    t0 = TA[i] + 0.10
    if t <= t0: return NODES[i]
    e = smooth((t - t0) / (TA[i + 1] - t0)); ax, ay = NODES[i]; bx, by = NODES[i + 1]; mx, my = (ax + bx) / 2, min(ay, by) - sc(30)
    return (1 - e) ** 2 * ax + 2 * (1 - e) * e * mx + e * e * bx, (1 - e) ** 2 * ay + 2 * (1 - e) * e * my + e * e * by

def frame(f):
    t = f / FPS; fr = BG.copy()
    if SM is None: sand_setup()
    sa = smooth((t - 0.2) / 1.2)
    for x, y, a_, per, ph in STARS:
        al = (0.05 + a_ * 0.15) * (0.6 + 0.4 * math.sin(2 * math.pi * t / (4 + per * 5) + ph * 6.28)) * sa; cv2.circle(fr, (int(x * W), int(y * H)), 1, (205, 220, 250), -1, cv2.LINE_AA) if al > 0.04 else None
    dim = 1 - smooth((t - T_FILL) / 1.0)                                  # 얼굴 사진이 모두 사라진다
    if dim > 0.002:
        for i in range(NFACE):
            u = t - TA[i]
            if u < 0: continue
            cx, cy = NODES[i]; q = min(1.0, u / POP); c1 = 2.4; sp_ = 1 + (c1 + 1) * (q - 1) ** 3 + c1 * (q - 1) ** 2     # easeOutBack: 뽕!
            fa = smooth(u / 0.10); sp = AV[i]; k = max(0.05, sp_)
            if k < 0.999 or k > 1.001: sp = cv2.resize(sp, (max(2, int(sp.shape[1] * k)), max(2, int(sp.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
            blit(fr, sp, cx, cy, fa * dim)
            fr = ring(fr, cx, cy, (R + sc(2)) * k, min(1.0, u / RING_T), (0.95 if u < 1.0 else 0.75) * dim)
            if 0 < u < 0.45:                                                     # 튀어나올 때 퍼지는 잔물결
                ov = fr.copy(); cv2.circle(ov, (int(cx * 16), int(cy * 16)), int((R * (1.0 + 0.9 * smooth(u / 0.45))) * 16), C_NOW, max(1, S), cv2.LINE_AA, 4); kk = 0.5 * (1 - u / 0.45) * dim; fr = cv2.addWeighted(ov, kk, fr, 1 - kk, 0)
    # 안내 점: 칸을 건너뛰다 → 가운데로 이동 → 모래로 흩어짐
    if TA[0] - 0.6 < t < TB + 0.25:
        da = smooth((t - (TA[0] - 0.6)) / 0.3)
        if t <= T_FILL:
            x, y = dotpos(t); j = max(0, int(np.searchsorted(TA, t, side='right')) - 1)
            if t >= TA[0] and t - TA[j] < 0.10: da *= 0.0               # 칸에 닿는 순간 점이 사진으로 변신
        else:
            x0, y0 = dotpos(T_FILL); e = smooth((t - T_FILL) / 1.0); x = x0 + (W / 2 - x0) * e; y = y0 + (H * 0.47 - y0) * e
        if t > TB - 0.1: da *= 1 - smooth((t - (TB - 0.1)) / 0.35)
        fr = dot(fr, x, y, 6.5 * S * (1 + 0.8 * smooth((t - TB + 0.6) / 0.6)), da, 1.0 + 0.8 * smooth((t - TB + 0.6) / 0.6))
    for i in range(len(MSG)): fr = sand_msg(fr, i, t)
    if t > DUR - 1.2: k = smooth((t - (DUR - 1.2)) / 1.2); fr = (fr.astype(np.float32) * (1 - k) + np.array([14, 22, 38], np.float32) * k).astype(np.uint8)
    return fr

if __name__ == '__main__':
    setup(sys.argv[1]); out = sys.argv[2]; TOT = int(DUR * FPS)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(TOT): ff.stdin.write(np.ascontiguousarray(frame(f)).tobytes())
    ff.stdin.close(); ff.wait()
    bars = int(DUR / 3.33) + 1; json.dump(dict(bpm=72, total_beats=int(DUR * 1.2), energy=[0.4] + [0.55] * (bars - 3) + [0.3, 0.25], cuts=[]), open('cues_end.json', 'w'))
    print('done', round(DUR, 1), 's', len(FACES), 'faces', file=sys.stderr)
