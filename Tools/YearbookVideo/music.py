# 임시 배경음악 합성기 (150 BPM, 빠른 일렉트로닉). energy.json(구간별 에너지)에 맞춰 강약을 줌.
# 사용: python music.py energy.json out.wav   (영상 길이는 energy.json 의 끝 시각으로 결정)
import json, sys
import numpy as np
from scipy.signal import lfilter
SR, BPM = 44100, 150
BEAT = 60 / BPM; BAR = BEAT * 4
en = json.load(open(sys.argv[1])); total = max(a + d for a, d, e in en)
n = int((total + 2) * SR); rng = np.random.default_rng(5)
nbars = int(total / BAR) + 1
E = np.zeros(nbars)
for a, d, e in en:
    for b in range(int(a / BAR + 1e-6), int((a + d) / BAR - 1e-6) + 1):
        if b < nbars: E[b] = max(E[b], e) if a / BAR <= b else E[b]
for a, d, e in en:                       # 마디 단위 에너지(구간 평균)
    for b in range(int(round(a / BAR)), min(nbars, int(round((a + d) / BAR)))): E[b] = e
def t_(sec): return int(sec * SR)
def env_exp(L, k): return np.exp(-np.arange(L) / SR * k)
def add(buf, start, sig, gain=1.0):
    s = t_(start)
    if s >= len(buf): return
    e = min(len(buf), s + len(sig)); buf[s:e] += sig[:e - s] * gain
def lp(x, fc): a = np.exp(-2 * np.pi * fc / SR); return lfilter([1 - a], [1, -a], x)
def hp(x, fc): return x - lp(x, fc)
def kick():
    L = t_(0.28); tt = np.arange(L) / SR; f = 45 + 110 * np.exp(-tt * 28); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env_exp(L, 11) * 1.0 + np.sin(ph) * 0
def snare():
    L = t_(0.2); n_ = hp(rng.normal(0, 1, L), 1200) * env_exp(L, 18); tn = np.sin(2 * np.pi * 190 * np.arange(L) / SR) * env_exp(L, 25)
    return 0.6 * n_ + 0.5 * tn
def hat(open_=False):
    L = t_(0.18 if open_ else 0.05); return hp(rng.normal(0, 1, L), 7000) * env_exp(L, 9 if open_ else 55) * 0.35
def saw(f, L): tt = np.arange(L) / SR; return 2 * ((tt * f) % 1) - 1
KICK, SNARE, HAT, OHAT = kick(), snare(), hat(), hat(True)
drums = np.zeros(n); bass = np.zeros(n); lead = np.zeros(n); pad = np.zeros(n); fx = np.zeros(n); duck = np.ones(n)
ROOTS = [57, 53, 48, 55]       # Am F C G (MIDI)
CH = {57: [0, 3, 7], 53: [0, 4, 7], 48: [0, 4, 7], 55: [0, 4, 7]}
def mf(m): return 440 * 2 ** ((m - 69) / 12)
DUCK = 1 - 0.8 * env_exp(t_(0.35), 9)
for b in range(nbars):
    e = E[b]; t0 = b * BAR; r = ROOTS[b % 4]
    if t0 > total + 1: break
    if e <= 0: continue
    for q in range(4):
        tb = t0 + q * BEAT
        if e >= 0.5 or (e >= 0.3 and b % 2 == 1 and False) or e >= 0.3 and b >= 2:
            if e >= 0.5 or q % 2 == 0: add(drums, tb, KICK, 0.9 if e >= 0.5 else 0.6); s = t_(tb); duck[s:s + len(DUCK)] = np.minimum(duck[s:s + len(DUCK)], DUCK[:max(0, min(len(DUCK), len(duck) - s))])
        if e >= 0.5 and q in (1, 3): add(drums, tb, SNARE, 0.7)
        for h in range(4 if e >= 0.9 else 2):         # 에너지 높으면 16분음표 하이햇
            add(drums, tb + h * BEAT / (4 if e >= 0.9 else 2), OHAT if (h % 2 == 1 and e < 0.9) else HAT, 0.5 * min(1, e + .2))
        # 8분음표 베이스
        for h in range(2):
            ts = tb + h * BEAT / 2; L = t_(BEAT / 2 * 0.9)
            nt = lp(saw(mf(r - 12), L), 380 + 500 * e) * np.minimum(1, np.arange(L) / (SR * 0.004)) * np.exp(-np.arange(L) / SR * 3)
            if e >= 0.4: add(bass, ts, nt, 0.7)
        # 아르페지오 리드 (16분음표)
        if e >= 0.55:
            for h in range(4):
                tone = r + 12 + CH[r][(q * 4 + h) % 3] + (12 if (q * 4 + h) % 7 == 6 and e > .9 else 0)
                L = t_(BEAT / 4 * 1.6); w = lp(saw(mf(tone), L) * 0.6 + np.sign(np.sin(2 * np.pi * mf(tone) * np.arange(L) / SR)) * 0.4, 2500 + 4000 * e)
                add(lead, tb + h * BEAT / 4, w * env_exp(L, 14), 0.30 if e < .9 else 0.38)
    # 패드
    if e > 0:
        L = t_(BAR * 1.02); p_ = sum(saw(mf(r + iv) * (1 + d), L) for iv in CH[r] for d in (-0.003, 0.003)) / 6
        p_ = lp(p_, 1400 + 1500 * e) * np.minimum(1, np.minimum(np.arange(L) / (SR * .3), (L - np.arange(L)) / (SR * .3)))
        add(pad, t0, p_, 0.22 if e < .6 else 0.16)
    # 에너지가 크게 오르는 마디 직전: 라이저 + 크래시
    if b > 0 and e - E[b - 1] >= 0.2:
        L = t_(BAR); ramp = np.linspace(0, 1, L) ** 2
        nz = hp(rng.normal(0, 1, L), 2500) * ramp * 0.35
        sw = np.sin(2 * np.pi * np.cumsum(300 + 2200 * ramp) / SR) * ramp * 0.18
        add(fx, t0 - BAR, nz + sw, 1.0)
        L2 = t_(1.6); add(fx, t0, hp(rng.normal(0, 1, L2), 3000) * env_exp(L2, 3) * 0.6, 1.0)
mix = drums * 1.0 + (bass + pad) * duck + lead * (0.6 + 0.4 * duck) + fx
mix = mix[:t_(total)]
fade = np.ones(len(mix)); fo = t_(3.2); fade[-fo:] = np.linspace(1, 0, fo) ** 1.5; fi = t_(0.8); fade[:fi] = np.linspace(0, 1, fi); mix *= fade
mix = np.tanh(mix * 1.4) / np.tanh(1.4)
mix = mix / max(1e-9, np.abs(mix).max()) * 0.93
import wave
pcm = (np.stack([mix, np.roll(mix, 40)], 1) * 32767).astype('<i2')       # 살짝 넓은 스테레오
with wave.open(sys.argv[2], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('music', round(total, 1), 's')
