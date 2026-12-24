# 인트로(5단계 배포판) = 타이머 5초(A. 링) + 제목 "믿음의 항해 2026"(5.5초) + 지나온 1년 길/행사 배지/모래 → 1월 점.   python intro5.py out.mp4 [시작 끝]
import os, sys, subprocess
ARGV = sys.argv[:]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault('YB_V5', '1'); os.environ.setdefault('YB_V4', '1'); os.environ.setdefault('YB_NOFOOT', '1')
import numpy as np
import timer_mock as TM
import combo as C
sys.argv = ARGV
FPS = 30; NTM = int(TM.DUR * FPS); NT = C.NT; NI = C.NI; TOTAL = NTM + NT + NI
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def fr_at(f):
    if f < NTM: return TM.frameA(f / FPS)
    f -= NTM
    if f < NT: return C.title(f / FPS)
    f -= NT; t = f / FPS; fr = C.frameG(f, C.INTRO_T); a = 1 - sm((t - C.TG['gat0']) / 0.8); return C.header(fr, a)
if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('timer', NTM, 'title', NT, 'G', NI, 'total', TOTAL, round(TOTAL / FPS, 2), 's'); sys.exit()
    out = sys.argv[1]; a = int(sys.argv[2]) if len(sys.argv) > 2 else 0; b = int(sys.argv[3]) if len(sys.argv) > 3 else TOTAL; W, H, S = C.W, C.H, C.S
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('YB_CRF', '17' if S > 1 else '22'),
                           '-preset', os.environ.get('YB_PRESET', 'slow' if S > 1 else 'veryfast'), '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-g', '60', out], stdin=subprocess.PIPE)
    for f in range(a, min(b, TOTAL)):
        ff.stdin.write(np.ascontiguousarray(fr_at(f)).tobytes())
        if (f - a) % 150 == 0: print(f'{f}/{TOTAL}', file=sys.stderr, flush=True)
    ff.stdin.close(); ff.wait()
