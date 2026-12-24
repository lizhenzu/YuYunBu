# 단체사진 마무리 시안:  python group_finale.py A|B|C out.mp4
import os, sys, glob, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); W, H, FPS = 1920, 1080, 30
BEAT = 60 / 123.6; L = float(os.environ.get('FIN_L', 20.0))
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def eo(x): x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3
def bounce(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3 * math.cos(x * 7.0) if x < 1 else 1.0
FD = os.path.join(HERE, 'fonts'); FM = FD + '/Pretendard-Medium.otf'; FB = FD + '/Pretendard-ExtraBold.otf'
files = sorted(glob.glob('D:/Photo/2026_Temp_movie/단체사진/*.jpg'))
# 가장 다 같이 나온 컷(마지막에 크게 보여줄 사진): 시안 기준 BandPhoto 제외, 인원 많이 나온 PHOTO
order = [f for f in files if 'BandPhoto' not in f]; band = [f for f in files if 'BandPhoto' in f]
order = [os.path.basename(f) for f in order]
SEQ = ['0eb9405624b1401182efd928c73c9c28.jpg', 'PHOTO', 'PHOTO', 'bc25d0786ec343c2a202a5b6b2f762c6.jpg', 'PHOTO', 'BandPhoto_80453760071.jpg', 'PHOTO']   # 3번(가운데 카드)=마지막 큰 사진
def load(name):
    im = np.array(Image.open('D:/Photo/2026_Temp_movie/단체사진/' + name).convert('RGB')); h, w = im.shape[:2]
    ch = int(w * 9 / 16); y0 = int(h * 0.20) if name != 'BandPhoto_80453760071.jpg' else int(h * 0.15); y0 = min(y0, h - ch)
    return cv2.resize(im[y0:y0 + ch], (2400, 1350), interpolation=cv2.INTER_AREA)
PH = [load(n) for n in SEQ]
def tl(txt, size, fill=(255, 255, 255), bold=True, shadow=True, sp=0):
    f = ImageFont.truetype(FB if bold else FM, size); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4))); bb = d0.textbbox((0, 0), txt, font=f, anchor='lt'); pad = 40
    im = Image.new('RGBA', (bb[2] + 2 * pad, bb[3] + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if shadow: d.text((pad + 3, pad + 4), txt, font=f, fill=(0, 0, 0, 150), anchor='lt')
    d.text((pad, pad), txt, font=f, fill=fill + (255,), anchor='lt'); a = np.array(im)
    if shadow: a = np.array(Image.fromarray(a))
    return a
def blend(fr, lay, x, y, al=1.0, anchor='c'):
    h, w = lay.shape[:2]; x0 = int(round(x - w / 2)) if anchor == 'c' else int(x); y0 = int(round(y - h / 2)) if anchor == 'c' else int(y)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb or al <= 0: return fr
    s = lay[ya - y0:yb - y0, xa - x0:xb - x0].astype(np.float32); a = (s[..., 3:4] / 255.0) * al
    fr[ya:yb, xa:xb] = (fr[ya:yb, xa:xb] * (1 - a) + s[..., :3] * a).astype(np.uint8); return fr
def cover(img, z, cx=0.5, cy=0.5, rot=0.0):
    """사진(2400x1350)을 화면에 z배 확대(1.0=꽉 참), 중심 cx,cy(0..1) 서브픽셀 이동"""
    s = (W / img.shape[1]) * z; M = cv2.getRotationMatrix2D((img.shape[1] * cx, img.shape[0] * cy), rot, s)
    M[0, 2] += W / 2 - img.shape[1] * cx; M[1, 2] += H / 2 - img.shape[0] * cy
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
rs = np.random.RandomState(5); STARS = [(rs.rand() * W, rs.rand() * H, rs.rand() * 6.28, 0.5 + rs.rand() * 1.8) for _ in range(120)]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG0 = np.zeros((H, W, 3), np.float32); g_ = (yy / H)[..., None]; BG0[:] = np.array([14, 20, 38]) * (1 - g_) + np.array([30, 42, 70]) * g_
def bg(t):
    fr = BG0.copy(); fr = fr.astype(np.uint8)
    for x, y, p, r in STARS:
        a = 0.35 + 0.35 * math.sin(t * 1.3 + p); cv2.circle(fr, (int(x), int(y)), int(r), (int(190 * a + 40), int(190 * a + 40), int(200 * a + 40)), -1, cv2.LINE_AA)
    return fr
def vignette(fr, k=0.35):
    v = 1 - k * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2; return (fr * v[..., None]).astype(np.uint8)
def glow(fr, x, y, r, a):
    ov = fr.copy(); cv2.circle(ov, (int(x), int(y)), int(r), (255, 232, 170), -1, cv2.LINE_AA); ov = cv2.GaussianBlur(ov, (0, 0), r / 2.2); return cv2.addWeighted(ov, a, fr, 1 - a, 0)
T_THANK = tl('끝까지 봐 줘서 고마워요.', 88); T_2027 = tl('2027년에 또 만나요!', 72, (255, 218, 120)); T_CH = tl('잠실새내교회 유년부', 40, (240, 244, 252), False)
T_C = [tl('함께 웃고', 60), tl('함께 자라고', 60), tl('함께 믿은 한 해', 60)]
def thanks(fr, t0, t):
    """공통 마지막 자막: 고마워요 → 2027 → 교회 이름"""
    u = t - t0
    fr = blend(fr, T_2027, W / 2, H * 0.40 + (1 - eo(u / 0.9)) * 30, eo(u / 0.9))
    fr = blend(fr, T_THANK, W / 2, H * 0.52 + (1 - eo((u - 1.0) / 0.9)) * 30, eo((u - 1.0) / 0.9))
    fr = blend(fr, T_CH, W / 2, H * 0.63, eo((u - 2.0) / 0.9) * 0.9); return fr
def shade(fr, a): return (fr.astype(np.float32) * (1 - a) + np.array([6, 9, 18], np.float32) * a).astype(np.uint8)
# ---------------------------------------------------------------- A: 비트에 맞춘 줌 슬라이드(켄번스) → 큰 단체사진 + 자막
DUR_A = [3, 3, 3, 3, 2, 2, 2]
def frameA(t):
    tt = 0.0; k = 0
    starts = []
    for d in DUR_A: starts.append(tt); tt += d * BEAT
    tend = tt; idx = max(i for i, s in enumerate(starts) if t >= s) if t < tend else len(DUR_A) - 1
    if t < tend:
        s0 = starts[idx]; d = DUR_A[idx] * BEAT; u = (t - s0) / d
        def lay(i, uu):
            z = 1.14 - 0.10 * eo(uu) if i % 2 == 0 else 1.04 + 0.10 * eo(uu); dx = (0.47 + 0.06 * uu) if i % 3 == 0 else (0.53 - 0.06 * uu)
            return cover(PH[i], z, dx, 0.5)
        fr = lay(idx, u)
        if idx > 0 and (t - s0) < 0.22: b = (t - s0) / 0.22; fr = cv2.addWeighted(lay(idx - 1, 1.0), 1 - sm(b), fr, sm(b), 0)
        fr = vignette(fr, 0.45); fr = (fr * (1 - 0.55 * np.clip((yy - H * 0.66) / (H * 0.34), 0, 1) ** 1.2)[..., None]).astype(np.uint8)
        cap = ['함께한 2026', '웃음이 가득했던', '믿음으로 자란', '우리는 한 가족', '그리고 지금', '모두 함께', '여기, 우리'][idx]
        tc = tl(cap, 64); fr = blend(fr, tc, 130 + tc.shape[1] / 2 - 40, H * 0.84, eo((t - s0) / 0.35) * (1 - sm((u - 0.85) / 0.15)))
        return fr
    u = t - tend; z = 1.0 + 0.05 * (1 - sm(u / 8.0)); fr = cover(PH[6], 1.10 - 0.10 * eo(u / 3.0), 0.5, 0.5)
    sh = 0.66 * sm((u - 0.5) / 1.5); fr = shade(vignette(fr, 0.6), sh); return thanks(fr, tend + 1.2, t)
# ---------------------------------------------------------------- B: 폴라로이드가 별빛 배경에 차례로 던져져 쌓임 → 마지막 사진이 커지며 자막
def polaroid(img, w):
    h = int(w * 9 / 16); ph = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA); b = int(w * 0.035); bb = int(w * 0.10)
    s = np.full((h + b + bb, w + 2 * b, 4), 255, np.uint8); s[b:b + h, b:b + w, :3] = ph; return s
POL = [polaroid(p, 980) for p in PH]
def put_rot(fr, spr, cx, cy, ang, sc, al=1.0):
    h, w = spr.shape[:2]; pad = 60; big = cv2.copyMakeBorder(spr, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0)); H2, W2 = big.shape[:2]
    sh = big.copy(); sh[..., :3] = 0; sh[..., 3] = (cv2.GaussianBlur(big[..., 3], (0, 0), 14) * 0.55).astype(np.uint8)
    out = fr
    for layer, off in ((sh, (10, 16)), (big, (0, 0))):
        M = cv2.getRotationMatrix2D((W2 / 2, H2 / 2), ang, sc); M[0, 2] += cx - W2 / 2 + off[0]; M[1, 2] += cy - H2 / 2 + off[1]
        wp = cv2.warpAffine(layer, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0)); out = blend(out, wp, W / 2, H / 2, al)
    return out
POS = [(-300, -60, -7), (330, -110, 6), (-90, 120, -3), (400, 170, 8), (-420, 190, 5), (120, -20, -5), (0, 30, 0)]
def frameB(t):
    fr = bg(t); step = 2 * BEAT; nin = 7; tf0 = 0.3 + 7 * step + 0.5
    for i in range(7):
        t0 = 0.3 + i * step; u = (t - t0) / 0.7
        if u <= 0: continue
        dx, dy, a = POS[i]; side = -1 if i % 2 == 0 else 1; e = bounce(u)
        if i == 6: sc = 0.66 + 0.04 * sm((t - t0 - 0.7) / 1.0)
        else: sc = 0.58
        x0 = W / 2 + side * 1500; y0 = H / 2 - 600
        cx = (x0 + (W / 2 + dx - x0) * min(1, eo(u))); cy = (y0 + (H / 2 + dy - y0) * min(1, eo(u))); ang = a + side * 40 * (1 - eo(u))
        fin = t > 0.3 + 7 * step + 0.5
        fr = put_rot(fr, POL[i], cx, cy, ang, sc * (0.9 + 0.1 * e), 1.0 if not fin else max(0.0, 1 - (t - tf0) / 1.2))
    tf = 0.3 + 7 * step + 0.5
    if t > tf:
        u = (t - tf) / 2.0; z = 0.66 + (1.0 - 0.66) * 1.0
        big = cover(PH[6], 1.0 + 0.04 * (1 - sm(u)), 0.5, 0.5); fr = blend(fr, np.dstack([big, np.full((H, W), 255, np.uint8)]), W / 2, H / 2, sm(u))
        fr = shade(vignette(fr, 0.5), 0.66 * sm((t - tf - 1.5) / 1.5)); fr = thanks(fr, tf + 2.8, t)
    return fr
# ---------------------------------------------------------------- C: 필름 스트립이 빠르게 지나가며 → 멈춘 마지막 컷이 화면 가득 + 자막
def frame_card(img, w):
    h = int(w * 9 / 16); return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
CARD = [frame_card(p, 900) for p in PH]
STEP = 1060
def strip_x(t):
    tot = 6 * STEP + 0; T1 = 7 * BEAT * 2.0  # 약 6.8초 동안 빠르게 → 감속
    return tot * sm(min(1, t / T1)) ** 0.85 if t < T1 else tot
def frameC(t):
    fr = bg(t); tilt = -3.0 * (1 - sm((t - 7.2) / 1.2)); X = strip_x(t); cy0 = H / 2
    strip = np.zeros((H, W, 4), np.uint8)
    pos = []
    for i in range(7):
        cxi = W / 2 + i * STEP - X; pos.append(cxi)
        if abs(cxi - W / 2) > 1300: continue
        c = CARD[i]; h, w = c.shape[:2]; spr = np.full((h + 40, w + 40, 4), 255, np.uint8); spr[20:20 + h, 20:20 + w, :3] = c
        fr = put_rot(fr, spr, cxi, cy0, tilt, 1.0, 1.0)
    # 필름 구멍(윗줄/아랫줄)
    for k in range(-2, 40):
        x = (k * 70 - X * 1.0) % (W + 140) - 70
        cv2.rectangle(fr, (int(x), 70), (int(x) + 34, 98), (225, 230, 240), -1, cv2.LINE_AA); cv2.rectangle(fr, (int(x), H - 98), (int(x) + 34, H - 70), (225, 230, 240), -1, cv2.LINE_AA)
    if t < 7.2: fr = cv2.addWeighted(fr, 1.0, np.zeros_like(fr), 0, 0)
    tz = 7.2
    if t > tz:
        u = (t - tz) / 1.6; big = cover(PH[6], 0.6 + 0.4 * eo(u), 0.5, 0.5); a = sm(u)
        fr = cv2.addWeighted(fr, 1 - a, big, a, 0)
        fr = shade(vignette(fr, 0.5), 0.66 * sm((t - tz - 1.6) / 1.5)); fr = thanks(fr, tz + 3.4, t)
    # 빠른 구간 반짝이
    return fr
FR = dict(A=frameA, B=frameB, C=frameC)
if __name__ == '__main__':
    v = sys.argv[1]; out = sys.argv[2]; fn = FR[v]; n = int(L * FPS)
    if len(sys.argv) > 3:
        ts = [float(x) for x in sys.argv[3].split(',')]; ims = [cv2.cvtColor(cv2.resize(fn(t), (640, 360)), cv2.COLOR_RGB2BGR) for t in ts]
        while len(ims) % 3: ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(out, np.vstack([np.hstack(ims[i:i + 3]) for i in range(0, len(ims), 3)])); sys.exit()
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(n): ff.stdin.write(np.ascontiguousarray(fn(f / FPS)).tobytes())
    ff.stdin.close(); ff.wait()
