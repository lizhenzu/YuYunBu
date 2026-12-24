# 본문 + 마무리(얼굴이 내려와 은하로 이어짐)를 한 번에 그린다.   python final_movie.py out.mp4 [시작프레임 끝프레임]
import os, sys, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault('YB_V5', '1'); os.environ.setdefault('YB_NOMSG', '1'); os.environ.setdefault('YB_NOTITLE', '1'); os.environ.setdefault('YB_EV', '20'); os.environ.setdefault('YB_SUN', '2'); os.environ.setdefault('YB_T0', '0.3')
src = open(os.path.join(HERE, 'render4.py'), encoding='utf-8-sig').read().split("if __name__")[0]
g = {'__file__': os.path.join(HERE, 'render4.py'), '__name__': 'r4'}; exec(compile(src, 'r4', 'exec'), g)
import numpy as np; import ending5 as E
body, TX0, TAIL_T0, FSLOT, ES = g['frame'], g['TX0'], g['TAIL_T0'], g['FSLOT'], g['ES']; W, H, S, FPS = g['W'], g['H'], g['S'], 30
files = ES.pick_faces(r'D:\Photo\2026_Temp_movie\FaceCrop', 36); E.setup(files, FSLOT); LEAD = TX0 - TAIL_T0; assert abs(LEAD - E.LEAD) < 1e-6
# ---- 마무리 뒷부분: 얼굴 은하 이후를 단체사진 B3(부채꼴)로 교체 ----
import group_finale_b as GB
FINL = 22.6; BEAT_ = 60 / 123.6; INTRO_DUR_ = 1318 / 30; B0_ = INTRO_DUR_ - 0.6
SM_ = B0_ + 0.3 - 79 * BEAT_ - 0.001
while SM_ < 5.0: SM_ += BEAT_
while SM_ > 5.6: SM_ -= BEAT_
k_ = math.ceil((B0_ + TX0 + 15.0 - SM_) / BEAT_); TE_CUT = SM_ + (k_ + 6) * BEAT_ - B0_ - TX0          # 박자에 맞춘 단체사진 시작(마무리 15초대)
E.SWEND = TE_CUT
import perf_boat as PB
E.PERF = (PB, TE_CUT - 2.0 - PB.END); PB.setup(E, E.PERF[1] + 1.6)
TOTAL = int(round((TX0 + TE_CUT + FINL) * FPS))
def blendf(x, y, m): return np.clip(x.astype(np.float32) * (1 - m) + y.astype(np.float32) * m, 0, 255).astype(np.uint8)
def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
import summer_intro as SI, winter_intro as WI, pace14 as PC
BASE_TOTAL = TOTAL; OPS = PC.build(g['SC'], BASE_TOTAL); PLAN = PC.plan(OPS, BASE_TOTAL); TOTAL = len(PLAN)
def base_at(f):
    t = f / FPS
    if t < TAIL_T0: return body(f)
    te = t - TX0
    if t < TX0: return E.frame(te, body(f), smooth((t - (TAIL_T0 + 0.5)) / (LEAD - 0.9)))
    fin = E.frame(te) if te < TE_CUT else GB.FR['B3'](te - TE_CUT + 0.3)      # 카드를 0.3초 당겨 빈 화면 없앰
    fl = math.exp(-((te - TE_CUT) / 0.22) ** 2)                # v9: 번쩍
    return fin if fl < 0.01 else np.clip(fin.astype(np.float32) + 100 * fl, 0, 255).astype(np.uint8)
_LAST = [None, None]
def base_cached(f):
    if _LAST[0] != f: _LAST[0], _LAST[1] = f, np.ascontiguousarray(base_at(f))
    return _LAST[1]
def fr_at(f):
    p = PLAN[f]
    if p[0] == 'base': return base_cached(p[1])
    _, name, k, n, fa, fb = p
    u = k / FPS; dur = n / FPS
    fin = (WI if name == 'winter' else SI).frame(min(u, 3.999))
    if u < 0.2: return blendf(base_cached(fa), fin, smooth((u + 1 / FPS) / 0.2))
    if u > dur - 0.3: return blendf(fin, base_cached(fb), smooth((u - (dur - 0.3)) / 0.3))
    return fin
if __name__ == '__main__':
    out = sys.argv[1]; a = int(sys.argv[2]) if len(sys.argv) > 2 else 0; b = int(sys.argv[3]) if len(sys.argv) > 3 else TOTAL
    if len(sys.argv) <= 2: print('총 프레임', TOTAL, '길이(초)', round(TOTAL / FPS, 1), '본문 끝', round(TX0, 1), file=sys.stderr)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('YB_CRF', '17' if S > 1 else '22'),
                           '-preset', os.environ.get('YB_PRESET', 'slow' if S > 1 else 'veryfast'), '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-g', '60', out], stdin=subprocess.PIPE)
    for f in range(a, min(b, TOTAL)):
        ff.stdin.write(np.ascontiguousarray(fr_at(f)).tobytes())
        if (f - a) % 300 == 0: print(f'{f}/{TOTAL}', file=sys.stderr, flush=True)
    ff.stdin.close(); ff.wait()
