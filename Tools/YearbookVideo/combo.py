import sys, os, math, subprocess
import numpy as np, cv2
SP_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SP_)
HERE = os.path.dirname(os.path.abspath(__file__))
import titles as TI
ES, W, H, S, FPS = TI.ES, TI.W, TI.H, TI.S, 30; sm = TI.sm
# ---- 인트로(G) 로드 ----
sys.argv = ['x', 'G', 'x']; __file__ = os.path.join(HERE, 'intro_options.py')
ns = {'__file__': __file__, '__name__': 'intro_mod'}
src = open(__file__, encoding='utf-8-sig').read().split("if __name__")[0]; exec(compile(src, 'io', 'exec'), ns)
frameG = ns['frameG']; TG = ns['TG']; INTRO_T = TG['poof'] + 1.1
# ---- 머리글 레이어 ----
HS = 22; HY = 26 * S
LH1 = ES.tlayer('믿음의 항해', HS, ES.XB, (255, 255, 255), 2); LH2 = ES.tlayer('2026', HS, ES.XB, TI.GOLD, 6)
pad = ES.sc(24); w1, w2 = LH1.shape[1] - pad, LH2.shape[1] - pad; gap = ES.sc(14); tot = w1 + gap + w2; X1 = W / 2 - tot / 2 + w1 / 2; X2 = W / 2 - tot / 2 + w1 + gap + w2 / 2
def blit_rgba(fr, lay, cx, cy, a):
    ES.blit(fr, lay, cx, cy, a)
def header(fr, a):
    if a > 0.003: blit_rgba(fr, LH1, X1, HY, a); blit_rgba(fr, LH2, X2, HY, a)
    return fr
def tsc(lay, k):
    d = (max(1, int(lay.shape[1] * k)), max(1, int(lay.shape[0] * k))); return cv2.resize(lay, d, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
# ---- 제목(2번 파도와 배) : 사라지지 않고 위 머리글로 이동 ----
def title(t):
    fr = ES.BG.copy(); wa = sm(t / 0.6) * (1 - sm((t - 4.3) / 1.1)); we = W * sm((t - 0.2) / 1.7)
    if wa > 0.003:
        xs_ = np.arange(0, int(we), 3); pts = np.array([[x * 8, TI.wave_y(x, t) * 8] for x in xs_], np.int32)
        if len(pts) > 1:
            ov = fr.copy(); cv2.polylines(ov, [pts.reshape(-1, 1, 2)], False, TI.GOLD, max(1, int(2 * S)), cv2.LINE_AA, 3); fr = cv2.addWeighted(ov, 0.8 * wa, fr, 1 - 0.8 * wa, 0)
        bx = W * (0.08 + 0.80 * sm((t - 0.9) / 4.2)); by = TI.wave_y(bx, t); sl = (TI.wave_y(bx + 4, t) - TI.wave_y(bx - 4, t)) / 8.0
        if t > 0.9: fr = TI.boat(fr, bx, by - 6 * S, math.atan(sl) * 0.8, wa * sm((t - 0.9) / 0.6))
    p = sm((t - 4.2) / 1.2); ta = sm((t - 1.4) / 1.6)
    if p <= 0:
        return TI.put_text(fr, ta, blur=14 * S * (1 - ta), a2=ta * sm((t - 2.6) / 1.0))
    k1 = 1 + (HS / 74.0 - 1) * p; k2 = 1 + (HS / 46.0 - 1) * p
    ES.blit(fr, tsc(TI.L1, k1), W / 2 + (X1 - W / 2) * p, TI.Y1 + (HY - TI.Y1) * p, 1.0); ES.blit(fr, tsc(TI.L2, k2), W / 2 + (X2 - W / 2) * p, TI.Y2 + (HY - TI.Y2) * p, 1.0)
    return fr
TT = 5.5; NT = int(TT * FPS); NI = int(INTRO_T * FPS)
if __name__ == '__main__':
    out = sys.argv[0] if False else 'intro7_silent.mp4'
    pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(NT): pr.stdin.write(np.ascontiguousarray(title(f / FPS)).tobytes())
    for f in range(NI):
        t = f / FPS; fr = frameG(f, INTRO_T); a = 1 - sm((t - TG['gat0']) / 0.8)
        pr.stdin.write(np.ascontiguousarray(header(fr, a)).tobytes())
    pr.stdin.close(); pr.wait(); print('done', INTRO_T, NI, file=sys.stderr)
