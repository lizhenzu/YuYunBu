# 방식 2 임시 배경음악: 잔잔한 피아노 + 현 패드 → 서서히 밝아짐. cues2.json(박 단위 구성)에 맞춰 합성.
# 사용: python music2.py cues2.json out.wav
import json, sys, wave
import numpy as np
from scipy.signal import lfilter, fftconvolve
SR = 44100
cu = json.load(open(sys.argv[1])); BPM = cu['bpm']; BEAT = 60 / BPM; NB = cu['total_beats']; total = NB * BEAT
n = int((total + 3) * SR); rng = np.random.default_rng(3)
def t_(s): return int(s * SR)
def lp(x, fc): a = np.exp(-2 * np.pi * fc / SR); return lfilter([1 - a], [1, -a], x)
def mf(m): return 440 * 2 ** ((m - 69) / 12)
def add(buf, start, sig, g=1.0):
    s = t_(start)
    if s >= len(buf): return
    e = min(len(buf), s + len(sig)); buf[s:e] += sig[:e - s] * g
def piano(m, dur=3.0, vel=0.6):
    L = t_(dur); tt = np.arange(L) / SR; f = mf(m); x = np.zeros(L)
    for h, a in enumerate([1, .55, .3, .16, .08, .04], 1):
        x += a * np.sin(2 * np.pi * f * h * (1 + 0.0004 * h * h) * tt) * np.exp(-tt * (1.4 + 0.9 * h) * (1 + (m - 48) / 60))
    x *= np.minimum(1, tt / 0.006) * vel
    return lp(x, 3500 + 1500 * vel)
def pad(chord, dur, vel=0.25):
    L = t_(dur); tt = np.arange(L) / SR; x = np.zeros(L)
    for m in chord:
        for d in (-0.004, 0.0, 0.004):
            x += (2 * ((tt * mf(m) * (1 + d)) % 1) - 1) / 9
    x = lp(x, 900) * np.minimum(1, tt / 1.4) * np.minimum(1, (dur - tt) / 1.6)
    return x * vel
def shaker():
    L = t_(0.07); return (rng.normal(0, 1, L) - lp(rng.normal(0, 1, L), 5000)) * np.exp(-np.arange(L) / SR * 45) * 0.12
def soft_kick():
    L = t_(0.35); tt = np.arange(L) / SR; ph = 2 * np.pi * np.cumsum(48 + 90 * np.exp(-tt * 22)) / SR
    return np.sin(ph) * np.exp(-tt * 9) * 0.5
PROG = [(48, [48, 55, 64]), (45, [57, 60, 64]), (41, [53, 57, 60]), (43, [55, 59, 62])]   # C Am F G
piano_b = np.zeros(n); pad_b = np.zeros(n); perc_b = np.zeros(n); bass_b = np.zeros(n)
SCALE = [72, 74, 76, 79, 81, 84]     # 펜타토닉 멜로디
bar_idx = 0
for b in range(0, NB, 4):
    t0 = b * BEAT; root, ch = PROG[(b // 4) % 4]
    sec = 'black'
    for s0, s1, name in cu['sections']:
        if s0 <= b < s1: sec = name
    lvl = {'black': 0.35, 'opening': 0.6, 'rest': 0.25, 'beginning': 0.8}.get(sec, .6)
    if sec == 'beginning': lvl = 0.7 + 0.3 * min(1, (b - 52) / 40)
    add(pad_b, t0, pad(ch + [ch[0] + 12], 4 * BEAT * 1.06, 0.30 * lvl))
    if sec in ('opening', 'beginning'):
        for k in range(8):                       # 8분음표 아르페지오
            tone = [ch[0], ch[1], ch[2], ch[1] + 12][(k % 4)] + (12 if k % 4 == 3 else 0)
            if sec == 'opening' and k % 2: continue         # 오프닝은 성기게
            vel = (0.32 if sec == 'opening' else 0.4) * (0.8 + 0.2 * ((k % 4) == 0)) * (0.7 + 0.3 * lvl)
            add(piano_b, t0 + k * BEAT / 2, piano(tone + 12, 3.0, vel))
        add(bass_b, t0, piano(root - 12, 3.5, 0.5 * lvl))
        if sec == 'beginning' or b >= 24:            # 멜로디 한 음씩
            for k in (0, 3, 5):
                add(piano_b, t0 + k * BEAT * 0.75, piano(int(rng.choice(SCALE)), 2.5, 0.28 * lvl))
    elif sec == 'black' and b == 0:
        add(piano_b, 1.5 * BEAT, piano(60, 4, 0.3)); add(piano_b, 2.5 * BEAT, piano(67, 4, 0.25))
    if sec == 'rest':
        add(piano_b, t0, piano(ch[0] + 12, 4, 0.25))
    if sec == 'beginning' and b >= 64:               # 중반부터 아주 가벼운 박동
        for k in range(4): add(perc_b, t0 + k * BEAT, soft_kick(), 0.5 if k % 2 == 0 else 0.0)
        for k in range(8): add(perc_b, t0 + k * BEAT / 2, shaker(), 0.7 + 0.3 * (k % 2))
mix = piano_b + pad_b + bass_b * 0.8 + perc_b
mix = mix[:t_(total)]
ir = rng.normal(0, 1, t_(2.4)) * np.exp(-np.arange(t_(2.4)) / SR * 2.3); ir = lp(ir, 5000)
wet = fftconvolve(mix, ir)[:len(mix)]; wet /= max(1e-9, np.abs(wet).max()); mix = mix / max(1e-9, np.abs(mix).max()) * 0.8 + wet * 0.28
fi = t_(1.5); fo = t_(4.0); mix[:fi] *= np.linspace(0, 1, fi); mix[-fo:] *= np.linspace(1, 0, fo) ** 1.5
mix = mix / np.abs(mix).max() * 0.9
pcm = (np.stack([mix, np.roll(mix, 30)], 1) * 32767).astype('<i2')
with wave.open(sys.argv[2], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('music2', round(total, 1), 's')
