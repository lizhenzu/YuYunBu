# 유년부 2026 회고 — 방식 2: 시네마틱 휴먼 다큐멘터리 (전체 화면 사진, 컷/디졸브, 절제된 자막)
#   python render2.py out_silent.mp4          # 샘플: PART 1(OPENING) + PART 2(BEGINNING), 약 90초
#   YB_SCALE=2 로 1920x1080.  실행 위치: prepare_local.py 를 돌린 작업 폴더.  음악은 music2.py 가 cues2.json 으로 맞춰 만든다.
import json, math, os, random, subprocess, sys, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

random.seed(11)
S = int(os.environ.get('YB_SCALE', '1'))
W, H, FPS = 960 * S, 540 * S, 30
BPM = 72; BEAT = 25                      # 72BPM → 1박 = 25프레임 (30fps), 1마디 = 100프레임
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts') + '/'
def sc(v): return int(round(v * S))
def F(name, size): return ImageFont.truetype(FONT + name, max(1, int(size * S)))

def jl(path):
    raw = open(path, 'rb').read()
    try: return json.loads(raw.decode('utf-8'))
    except UnicodeDecodeError: return json.loads(raw.decode('cp949'))

# ---------------- 자료 ----------------
P = jl('photos.json'); EMB = jl('emb_thumbs.json'); ALB = jl('albums.json')
PB = {p['pid']: p for p in P}
for p in P:
    p['month'] = int(p['adate'][5:7]); p['day'] = int(p['adate'][8:10]); p['date'] = p['adate']
cents, cnt = [], []
for p in P:
    ids = []
    for f in EMB.get(p['th'], []):
        b = f['b']
        if (b[3] - b[1]) / 300 < 0.08: continue
        e = np.array(f['e'])
        if cents:
            sims = np.array(cents) @ e; k = int(sims.argmax())
            if sims[k] > 0.42:
                cents[k] = (cents[k] * cnt[k] + e); cents[k] /= np.linalg.norm(cents[k]); cnt[k] += 1; ids.append(k); continue
        cents.append(e); cnt.append(1); ids.append(len(cents) - 1)
    p['ids'] = ids; p['faces'] = [f['b'] for f in EMB.get(p['th'], [])]

def score(p):
    h = min(p['hmax'], 0.35)
    return h * 3 + min(len(p['ids']), 3) * 0.10 + math.log1p(p['sharp']) * 0.10 - (0.3 if p['hmax'] > 0.55 else 0)

used, usage = set(), {}
def choose(pool, n, per_person=2, key=score, minh=0.0, month_cap=None):
    out = []; mc = {}
    for p in sorted(pool, key=key, reverse=True):
        if len(out) >= n: break
        if p['pid'] in used or p['hmax'] < minh or not p['ids']: continue
        if any(usage.get(i, 0) >= per_person for i in p['ids']): continue
        if any(q['album'] == p['album'] and abs(q['pid'] - p['pid']) <= 4 for q in out): continue
        if month_cap and mc.get(p['month'], 0) >= month_cap: continue
        out.append(p); mc[p['month']] = mc.get(p['month'], 0) + 1
        used.add(p['pid'])
        for i in p['ids']: usage[i] = usage.get(i, 0) + 1
    return out

# PART 1: 가장 표정이 좋은 클로즈업 7장 (월·인물 분산)
p1 = choose([p for p in P if p['album'] != 47], 7, per_person=1, minh=0.22, month_cap=2)
if len(p1) < 7: p1 += choose([p for p in P if p['album'] != 47], 7 - len(p1), per_person=1, minh=0.15)
# PART 2: 1~2월 주일예배(앨범 1~8) 시간순
p2 = chrono = None
pool2 = [p for p in P if 1 <= p['album'] <= 8]
p2 = choose(pool2, 14, per_person=2, minh=0.10)
if len(p2) < 14: p2 += choose(pool2, 14 - len(p2), per_person=3, minh=0.06)
p2 = sorted(p2, key=lambda p: (p['date'], p['pid']))
print('part1', len(p1), 'part2', len(p2), file=sys.stderr)

# ---------------- 이미지 (원본 기반 캐시) ----------------
@functools.lru_cache(maxsize=40)
def prep(pid):
    p = PB[pid]
    thim = ImageOps.exif_transpose(Image.open(p['th'])).convert('RGB')
    im = ImageOps.exif_transpose(Image.open(p['full'])).convert('RGB')
    hh = int(H * 1.5)
    if im.height > hh: im = im.resize((int(im.width * hh / im.height), hh), Image.LANCZOS)
    fsc = im.height / thim.height
    faces = np.array(p['faces'], np.float32) * fsc if p['faces'] else None
    src = np.array(im); ih, iw = src.shape[:2]
    if faces is not None:
        cx = float((faces[:, 0].min() + faces[:, 2].max()) / 2); cy = float((faces[:, 1].min() + faces[:, 3].max()) / 2)
        fh = float((faces[:, 3].max() - faces[:, 1].min()) / ih)
    else: cx, cy, fh = iw / 2, ih / 2, 0.0
    ar = iw / ih
    # 구도: 가로형은 꽉 채우기(cover), 세로형은 얼굴이 충분히 크면 얼굴 중심 크롭, 아니면 블러 배경 위에 배치(fit)
    layout = 'cover' if ar >= 1.3 else ('cover' if (fh >= 0.12 and faces is not None and len(faces) <= 2) else 'fit')
    s0 = max(W / iw, H / ih) if layout == 'cover' else H / ih
    bg = None
    if layout == 'fit':
        bgim = im.resize((W, max(H, int(W * ih / iw))), Image.LANCZOS).filter(ImageFilter.GaussianBlur(22 * S))
        bgn = np.array(bgim, np.float32); y0 = max(0, (bgn.shape[0] - H) // 2)
        bg = (cv2.resize(bgn[y0:y0 + H], (W, H)) * 0.7).astype(np.uint8)
    return dict(src=src, cx=cx, cy=cy, layout=layout, s0=s0, bg=bg, iw=iw, ih=ih)

def sine_io(x): return 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, x)))

def camera(p, f, nf, mode, zoom):
    """사진마다 다른 카메라 무브. mode: push / pull / drift_r / drift_l"""
    d = prep(p['pid']); iw, ih, s0 = d['iw'], d['ih'], d['s0']; cx, cy = d['cx'], d['cy']
    ox, oy = iw / 2, ih / 2
    u = sine_io(f / max(1, nf - 1))
    if mode == 'push': z = 1 + zoom * u; a = 0.35 + 0.55 * u
    elif mode == 'pull': z = 1 + zoom * (1 - u); a = 0.9 - 0.55 * u
    elif mode == 'drift_r': z = 1 + zoom * 0.55; a = 0.6; ox += (u - .5) * iw * 0.05
    else: z = 1 + zoom * 0.55; a = 0.6; ox -= (u - .5) * iw * 0.05
    fx = ox + (cx - ox) * a; fy = oy + (cy - oy) * a
    s = s0 * z
    if d['layout'] == 'cover':       # 화면 밖(검은 부분)이 보이지 않도록 창을 이미지 안으로 제한
        hw, hh = W / 2 / s, H / 2 / s
        fx = min(max(fx, hw), iw - hw) if iw > 2 * hw else iw / 2
        fy = min(max(fy, hh), ih - hh) if ih > 2 * hh else ih / 2
    M = np.float32([[s, 0, W / 2 - fx * s], [0, s, H / 2 - fy * s]])
    img = cv2.warpAffine(d['src'], M, (W, H), flags=cv2.INTER_CUBIC, borderValue=0)
    if d['bg'] is not None:           # 깊이감: 배경은 느리게(전경의 40% 만 확대·이동)
        mask = cv2.warpAffine(np.ones(d['src'].shape[:2], np.float32), M, (W, H))[..., None]
        sb = 1 + (z - 1) * 0.4
        bgs = cv2.warpAffine(d['bg'], np.float32([[sb, 0, W / 2 * (1 - sb)], [0, sb, H / 2 * (1 - sb)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        img = (img * mask + bgs * (1 - mask)).astype(np.uint8)
    return img

# ---------------- 색보정 · 비네트 ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.30 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2)[..., None].astype(np.float32)
TINT = np.array([1.035, 1.0, 0.945], np.float32)
def grade(fr):
    x = fr.astype(np.float32) / 255.0
    x = x + 0.12 * (x - 0.5) * (1 - np.abs(2 * x - 1))                # 부드러운 S커브
    g = x.mean(2, keepdims=True); x = g + (x - g) * 0.90               # 채도 -10%
    x = x * TINT * 0.985 + 0.012                                       # 따뜻한 톤, 살짝 들린 블랙
    return np.clip(x * VIG * 255, 0, 255).astype(np.uint8)

# ---------------- 타이포 ----------------
def tracked(d, xy, txt, font, fill, track, anchor='mm'):
    widths = [d.textlength(c, font=font) for c in txt]; total = sum(widths) + track * (len(txt) - 1)
    x = xy[0] - total / 2; y = xy[1]
    for c, w in zip(txt, widths):
        d.text((x, y), c, font=font, fill=fill, anchor='lm'); x += w + track

def text_layer(lines):
    """lines: (문자열, 폰트명, 크기, 색, y, 자간) → RGBA"""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for txt, fn, size, col, y, tr in lines:
        f = F(fn, size)
        tracked(d, (W / 2 + 1.5 * S, sc(y) + 2 * S), txt, f, (0, 0, 0, 110), tr * S)
        tracked(d, (W / 2, sc(y)), txt, f, col, tr * S)
    return np.array(im)

def put_layer(fr, layer, alpha):
    if alpha <= 0: return fr
    a = layer[..., 3:4].astype(np.float32) / 255.0 * alpha
    return (fr * (1 - a) + layer[..., :3] * a).astype(np.uint8)

def shade(fr, amt):
    """아래쪽에서 올라오는 어두운 그라데이션(자막 가독성)"""
    if amt <= 0: return fr
    g = np.linspace(0, 1, H, dtype=np.float32)[:, None, None] ** 1.6
    return (fr * (1 - amt * 0.55 * g)).astype(np.uint8)

MED = 'Pretendard-Medium.otf'; BOLD = 'Pretendard-Bold.otf'
L_T1 = text_layer([('함께 걸어온 시간,', MED, 34, (255, 255, 255, 255), 400, 6)])
L_T2 = text_layer([('우리 안에 남은 이야기', MED, 34, (255, 255, 255, 255), 452, 6)])
L_YEAR = text_layer([('2026  ·  잠실새내교회 유년부', MED, 15, (235, 235, 235, 255), 492, 5)])
L_CH2 = text_layer([('PART 2', MED, 14, (170, 170, 170, 255), 238, 8), ('함께 시작한 시간', MED, 40, (255, 255, 255, 255), 290, 5),
                    ('2026. 1 - 2', MED, 15, (150, 150, 150, 255), 338, 4)])

# ---------------- 타임라인(박 단위) ----------------
MODES = ['push', 'drift_r', 'pull', 'drift_l']
shots = []     # (시작박, 길이박, 사진, 모드, 줌, 전환(프레임, 0=컷))
def add_shot(b0, nb, p, mode, zoom, tr): shots.append(dict(b0=b0, nb=nb, p=p, mode=mode, zoom=zoom, tr=tr))

# PART 1 (0~48박): 검은 화면에서 서서히 → 느린 클로즈업 7장 → 암전
d1 = [8, 6, 6, 6, 6, 6, 5]; b = 3
for i, (nb, p) in enumerate(zip(d1, p1)):
    add_shot(b, nb, p, MODES[i % 4], [0.10, 0.12, 0.09, 0.14, 0.10, 0.12, 0.08][i], 40 if i else 62); b += nb
assert b == 46, b
# PART 2 (52~108박): 챕터 카드 4박 → 사진 14장, 호흡은 서서히 빨라졌다 마지막에 다시 느려짐
d2 = [6, 5, 5, 4, 4, 4, 3, 3, 3, 3, 3, 3, 4, 6]; b = 52
for i, (nb, p) in enumerate(zip(d2, p2)):
    add_shot(b, nb, p, MODES[(i + 1) % 4], 0.08 + 0.05 * (i % 3), 0 if nb <= 3 and i % 2 else (14 if nb <= 4 else 30)); b += nb
assert b == 108, b
TOTAL_B = 108; TOTAL_F = TOTAL_B * BEAT
shots = [s for s in shots if s['p'] is not None]

def shot_at(f):
    for i, s in enumerate(shots):
        if s['b0'] * BEAT <= f < (s['b0'] + s['nb']) * BEAT: return i
    return None

def shot_frame(i, f, ext=0):
    s = shots[i]; lf = f - s['b0'] * BEAT; nf = s['nb'] * BEAT
    return camera(s['p'], lf, nf, s['mode'], s['zoom'])

def frame(f):
    black = np.zeros((H, W, 3), np.uint8)
    t_b = f / BEAT
    i = shot_at(f)
    if i is None:
        fr = black
        if 48 <= t_b < 52:                                   # 챕터 카드
            a = min(1, (t_b - 48) / 1.2) * min(1, (52 - t_b) / 1.2)
            return put_layer(fr, L_CH2, a)
        return fr
    s = shots[i]; lf = f - s['b0'] * BEAT; nf = s['nb'] * BEAT
    fr = shot_frame(i, f)
    tr = s['tr']
    if lf < tr:                                              # 디졸브(이전 샷 또는 검정에서)
        if i > 0 and shots[i - 1]['b0'] + shots[i - 1]['nb'] == s['b0']:
            pp = shots[i - 1]; pf = camera(pp['p'], (pp['nb'] * BEAT - 1) + lf, pp['nb'] * BEAT, pp['mode'], pp['zoom'])
        else: pf = black
        a = sine_io((lf + 1) / (tr + 1)); fr = (pf.astype(np.float32) * (1 - a) + fr.astype(np.float32) * a).astype(np.uint8)
    # 파트 끝 암전
    end_b = s['b0'] + s['nb']
    if end_b in (46,) and f >= (end_b - 1.5) * BEAT: fr = (fr * max(0.0, (end_b * BEAT - f) / (1.5 * BEAT))).astype(np.uint8)
    fr = grade(fr)
    # 자막 (PART 1): 24박~ 첫 줄, 29박~ 둘째 줄, 38박~ 서서히 사라짐
    fade_out = 1.0 if t_b < 38 else max(0.0, (40 - t_b) / 2)
    a1 = min(1, max(0, (t_b - 24) / 1.6)) * fade_out; a2 = min(1, max(0, (t_b - 29) / 1.6)) * fade_out
    if (a1 > 0 or a2 > 0) and t_b < 46:
        fr = shade(fr, max(a1, a2)); fr = put_layer(fr, L_T1, a1); fr = put_layer(fr, L_T2, a2)
    a3 = min(1, max(0, (t_b - 41) / 1.5)) * min(1, max(0, (45.5 - t_b) / 1.2))
    if a3 > 0: fr = shade(fr, a3); fr = put_layer(fr, L_YEAR, a3)
    return fr

def render(out):
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', '17' if S > 1 else '22', '-preset', 'slow' if S > 1 else 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(TOTAL_F):
        ff.stdin.write(np.ascontiguousarray(frame(f)).tobytes())
        if f % 300 == 0: print(f'{f}/{TOTAL_F}', file=sys.stderr, flush=True)
    ff.stdin.close(); ff.wait()
    cues = dict(bpm=BPM, total_beats=TOTAL_B, shots=[[s['b0'], s['nb']] for s in shots],
                sections=[[0, 3, 'black'], [3, 46, 'opening'], [46, 52, 'rest'], [52, 108, 'beginning']])
    json.dump(cues, open('cues2.json', 'w'))
    json.dump({'part1': [p['full'] for p in p1], 'part2': [p['full'] for p in p2]}, open('selection2.json', 'w', encoding='utf-8'), ensure_ascii=False)

if __name__ == '__main__':
    render(sys.argv[1] if len(sys.argv) > 1 else 'sample2_silent.mp4')
