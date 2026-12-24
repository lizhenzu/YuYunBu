# 방식 2 임시 배경음악(v2): 100BPM, 밝고 경쾌한 어쿠스틱 팝 느낌. cues2.json 의 energy(4박=1마디 단위)로 강약을 줌.
# 사용: python music2.py cues2.json out.wav
import json, sys, wave
import numpy as np
from scipy.signal import lfilter, fftconvolve
SR = 44100
cu = json.load(open(sys.argv[1])); BPM = cu['bpm']; BEAT = 60 / BPM; NB = cu['total_beats']; E = cu['energy']; total = NB * BEAT
n = int((total + 3) * SR); rng = np.random.default_rng(4)
def t_(s): return int(s * SR)
def lp(x, fc): a = np.exp(-2 * np.pi * fc / SR); return lfilter([1 - a], [1, -a], x)
def hp(x, fc): return x - lp(x, fc)
def mf(m): return 440 * 2 ** ((m - 69) / 12)
def add(buf, start, sig, g=1.0):
    s = t_(start)
    if s < 0 or s >= len(buf): return
    e = min(len(buf), s + len(sig)); buf[s:e] += sig[:e - s] * g
def piano(m, dur=1.6, vel=0.6):
    L = t_(dur); tt = np.arange(L) / SR; f = mf(m); x = np.zeros(L)
    for h, a in enumerate([1, .55, .3, .16, .08, .04], 1):
        x += a * np.sin(2 * np.pi * f * h * (1 + 0.0004 * h * h) * tt) * np.exp(-tt * (1.8 + 1.1 * h))
    return lp(x * np.minimum(1, tt / 0.005) * vel, 4500)
def pluck(m, dur=0.5, vel=0.5):
    L = t_(dur); tt = np.arange(L) / SR; f = mf(m)
    x = (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(4 * np.pi * f * tt) + 0.15 * np.sin(6 * np.pi * f * tt)) * np.exp(-tt * 7)
    return x * np.minimum(1, tt / 0.003) * vel
def pad(chord, dur, vel):
    L = t_(dur); tt = np.arange(L) / SR; x = np.zeros(L)
    for m in chord:
        for d in (-0.004, 0, 0.004): x += (2 * ((tt * mf(m) * (1 + d)) % 1) - 1) / 9
    return lp(x, 1100) * np.minimum(1, tt / 0.8) * np.minimum(1, (dur - tt) / 0.8) * vel
def kick():
    L = t_(0.3); tt = np.arange(L) / SR; ph = 2 * np.pi * np.cumsum(50 + 100 * np.exp(-tt * 26)) / SR
    return np.sin(ph) * np.exp(-tt * 10) * 0.8
def clap():
    L = t_(0.16); return hp(rng.normal(0, 1, L), 1500) * np.exp(-np.arange(L) / SR * 24) * 0.45
def hat(o=False):
    L = t_(0.16 if o else 0.04); return hp(rng.normal(0, 1, L), 7000) * np.exp(-np.arange(L) / SR * (10 if o else 70)) * 0.22
def bass(m, dur):
    L = t_(dur); tt = np.arange(L) / SR; x = np.sin(2 * np.pi * mf(m) * tt) + 0.3 * np.sin(4 * np.pi * mf(m) * tt)
    return x * np.exp(-tt * 3.5) * np.minimum(1, tt / 0.004) * 0.55
PROG = [(48, [60, 64, 67]), (43, [59, 62, 67]), (45, [60, 64, 69]), (41, [60, 65, 69])]   # C G Am F
MEL = [0, 2, 4, 2, 5, 4, 2, 0]; PENTA = [72, 74, 76, 79, 81, 84]
pn = np.zeros(n); pd = np.zeros(n); dr = np.zeros(n); bs = np.zeros(n); ld = np.zeros(n); duck = np.ones(n)
KD = 1 - 0.7 * np.exp(-np.arange(t_(0.3)) / SR * 9)
for bar in range(NB // 4):
    t0 = bar * 4 * BEAT; e = E[min(bar, len(E) - 1)]; root, ch = PROG[bar % 4]
    add(pd, t0, pad(ch + [ch[0] + 12], 4 * BEAT * 1.05, 0.30), 1.0)
    # 피아노 아르페지오: 에너지 낮으면 4분, 높으면 8분
    steps = 8 if e >= 0.45 else 4; tones = [ch[0], ch[1], ch[2], ch[1] + 12]
    for k in range(steps):
        add(pn, t0 + k * 4 * BEAT / steps, piano(tones[k % 4] + (12 if e > 0.7 and k % 4 == 3 else 0), 1.6, 0.30 + 0.25 * e))
    if e >= 0.5:
        for k in range(4): add(bs, t0 + k * BEAT, bass(root - 12 + (7 if k == 3 and bar % 2 else 0), BEAT * 0.9), 0.5 + 0.4 * e)
    if e >= 0.65:
        for k in range(4):
            if k % 2 == 0:
                add(dr, t0 + k * BEAT, kick(), 1.0); s = t_(t0 + k * BEAT); L = min(len(KD), len(duck) - s); duck[s:s + L] = np.minimum(duck[s:s + L], KD[:L])
            else: add(dr, t0 + k * BEAT, clap(), 1.0)
        for k in range(8): add(dr, t0 + k * BEAT / 2, hat(k % 2 == 1), 0.8)
        if e >= 0.85:
            for k in range(16): add(dr, t0 + k * BEAT / 4, hat(False), 0.35)
    elif e >= 0.5:
        add(dr, t0, kick(), 0.8); add(dr, t0 + 2 * BEAT, kick(), 0.8)
        for k in range(8): add(dr, t0 + k * BEAT / 2, hat(False), 0.8)
    if e >= 0.7 and bar % 2 == 1:                   # 가벼운 멜로디(플럭)
        for k, mi in enumerate(MEL): add(ld, t0 - 4 * BEAT + k * BEAT / 2 + 4 * BEAT * (0), pluck(PENTA[mi % 6], 0.6, 0.35))
mix = pn + pd * duck + bs * duck + dr + ld * 0.9
mix = mix[:t_(total)]
ir = rng.normal(0, 1, t_(1.6)) * np.exp(-np.arange(t_(1.6)) / SR * 3.2); ir = lp(ir, 5000)
wet = fftconvolve(mix, ir)[:len(mix)]; wet /= max(1e-9, np.abs(wet).max()); mix = mix / max(1e-9, np.abs(mix).max()) * 0.85 + wet * 0.2
fi = t_(1.0); fo = t_(2.5); mix[:fi] *= np.linspace(0, 1, fi); mix[-fo:] *= np.linspace(1, 0, fo) ** 1.5
mix = np.tanh(mix * 1.2) / np.tanh(1.2); mix = mix / np.abs(mix).max() * 0.9
pcm = (np.stack([mix, np.roll(mix, 30)], 1) * 32767).astype('<i2')
with wave.open(sys.argv[2], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('music2', round(total, 1), 's')
