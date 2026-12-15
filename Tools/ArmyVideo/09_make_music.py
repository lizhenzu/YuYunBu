# 직접 만든 응원 음악 (저작권 걱정 없음: 코드로 합성). 120BPM, C장조, 진행 C-G-Am-F
import numpy as np, sys
from scipy.signal import lfilter, fftconvolve
SR = 44100; BPM = 120; BEAT = 60 / BPM; BAR = 4 * BEAT; STEP = BAR / 16
TOTAL = float(sys.argv[1]) if len(sys.argv) > 1 else 30.0
rng = np.random.default_rng(11)
N = int(TOTAL * SR); L = np.zeros(N); R = np.zeros(N)
def mf(m): return 440.0 * 2 ** ((m - 69) / 12)
def add(sig, t, gain=1.0, pan=0.0):            # pan: -1 왼쪽 ~ +1 오른쪽
    i = int(t * SR)
    if i >= N: return
    s = sig[:N - i]; gl = gain * np.sqrt((1 - pan) / 2) * 1.414; gr = gain * np.sqrt((1 + pan) / 2) * 1.414
    L[i:i + len(s)] += s * gl; R[i:i + len(s)] += s * gr
_pc = {}
def pluck(midi, dur, bright=0.55):
    key = (midi, round(dur, 3))
    if key in _pc: return _pc[key]
    f = mf(midi); Lp = SR / f - 0.5; n = int(Lp); fr = Lp - n
    g = min(0.9996, 10 ** (-3 / (1.5 * f)))
    a = np.zeros(n + 3); a[0] = 1; a[n] -= g * (1 - fr) * 0.5; a[n + 1] -= g * 0.5; a[n + 2] -= g * fr * 0.5
    x = np.zeros(int(dur * SR)); ex = rng.uniform(-1, 1, n + 2)
    for k in range(1, len(ex)): ex[k] = bright * ex[k] + (1 - bright) * ex[k - 1]    # 약한 로우패스 = 부드러운 음색
    x[:len(ex)] = ex; y = lfilter([1.0], a, x)
    fade = int(0.04 * SR); y[-fade:] *= np.linspace(1, 0, fade); y /= (np.max(np.abs(y)) + 1e-9); _pc[key] = y; return y
def bass(midi, dur):
    t = np.arange(int(dur * SR)) / SR; f = mf(midi)
    y = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t * 5.5)
    y[:80] *= np.linspace(0, 1, 80); return y * 0.9
def mallet(midi, dur):
    t = np.arange(int(dur * SR)) / SR; f = mf(midi)
    y = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 14) + 0.15 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 25)
    y *= np.exp(-t * 4.2); y[:60] *= np.linspace(0, 1, 60); return y
def kick():
    t = np.arange(int(0.32 * SR)) / SR; fr = 48 + 130 * np.exp(-t * 28); ph = 2 * np.pi * np.cumsum(fr) / SR
    return np.sin(ph) * np.exp(-t * 11) + 0.25 * np.sin(2 * ph) * np.exp(-t * 30)
def snare():
    t = np.arange(int(0.22 * SR)) / SR; n = rng.uniform(-1, 1, len(t)); n = np.diff(n, prepend=0)
    return (n * 0.9 * np.exp(-t * 26) + 0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 32)) * 0.8
def hat():
    t = np.arange(int(0.07 * SR)) / SR; n = rng.uniform(-1, 1, len(t)); n = np.diff(np.diff(n, prepend=0), prepend=0)
    return n * np.exp(-t * 85) * 0.7
def clap():
    t = np.arange(int(0.2 * SR)) / SR; y = np.zeros(len(t)); n = np.diff(rng.uniform(-1, 1, len(t)), prepend=0)
    for k, d in enumerate((0, 0.011, 0.022)): i = int(d * SR); y[i:] += n[:len(t) - i] * np.exp(-t[:len(t) - i] * (60 if k < 2 else 22))
    return y * 0.5
KICK, SNARE, HAT, CLAP = kick(), snare(), hat(), clap()

CH = {'C': ([48, 52, 55, 60, 64], 36), 'G': ([47, 50, 55, 59, 62], 31), 'Am': ([45, 52, 57, 60, 64], 33), 'F': ([41, 48, 53, 57, 60], 29)}
PROG = ['C', 'G', 'Am', 'F']
MEL_A = [  # (시작 박, 음, 길이 박) 한 마디씩
    [(0, 76, 1), (1, 79, 1), (2, 84, 1), (3, 79, 1)],
    [(0, 86, 1.5), (1.5, 83, .5), (2, 79, 2)],
    [(0, 84, 1), (1, 81, 1), (2, 76, 1), (3, 81, 1)],
    [(0, 81, 1.5), (1.5, 79, .5), (2, 77, 1), (3, 76, 1)]]
MEL_B = [
    [(0, 84, .5), (.5, 88, .5), (1, 91, 1), (2, 88, 1), (3, 84, 1)],
    [(0, 86, 1), (1, 83, 1), (2, 79, 1), (3, 83, 1)],
    [(0, 84, 1), (1, 88, 1), (2, 81, 1), (3, 84, 1)],
    [(0, 81, 1), (1, 84, .5), (1.5, 81, .5), (2, 79, 2)]]


def vel_roll(k, n): return 0.25 + 0.6 * k / max(1, n - 1)
# ---------- 영상 구간에 맞춘 편곡 (시안 v5/v6 구간 시간 기준) ----------
T0 = 0.4          # 이 시각이 첫 박. 박자 편집 구간(54.9초)이 정확히 박자에 오도록 맞춘 값
SECS = [('title', 5.0, 8.8), ('m1', 8.8, 28.85), ('px', 28.85, 34.85), ('m2', 34.85, 54.9), ('beats', 54.9, 59.9),
        ('msg', 59.9, 72.9), ('tags', 72.9, 78.9), ('end', 78.9, 999)]
FINAL_T = 84.4    # 마지막 화음
def sec_of(t):
    for n, a, b in SECS:
        if a <= t < b: return n
    return 'title'
def strum(t0, chord, v):
    for e, d in enumerate(['D', '', 'D', 'U', '', 'U', 'D', 'U']):
        if not d: continue
        tt = t0 + e * BEAT / 2; notes = chord if d == 'D' else list(reversed(chord))[:4]; vv = 0.3 if d == 'D' else 0.2
        for k, m in enumerate(notes): add(pluck(m, 1.1), tt + k * 0.011, v * vv * (1.1 if e == 0 else 1.0) / np.sqrt(len(notes)) * 2.2, -0.3)
def arp(t0, chord, v):
    for e, ix in enumerate([0, 2, 3, 2, 4, 2, 3, 2]): add(pluck(chord[ix], 1.0), t0 + e * BEAT / 2, v * 0.55, -0.25)
def bassline(t0, root, v, pat=None):
    for s, m in (pat or ((0, root), (6, root + 12), (8, root), (12, root))): add(bass(m, 0.5), t0 + s * STEP, 0.55 * v, 0.0)
def drums(t0, kick=(0, 8), snare=(4, 12), ghost=(), hat=range(0, 16, 2), hv=1.0, clap=False, kv=0.85, sv=0.7, fill=()):
    for s in kick: add(KICK, t0 + s * STEP, kv)
    for s in snare: add(SNARE, t0 + s * STEP, sv, 0.05)
    for s in ghost: add(SNARE, t0 + s * STEP, 0.22, 0.05)
    for s in fill: add(SNARE, t0 + s * STEP, 0.4 + 0.2 * (s == 15), 0.05)
    for s in hat: add(HAT, t0 + s * STEP, (0.5 if s % 4 == 0 else 0.3) * (0.7 if s % 2 else 1) * hv, 0.25)
    if clap:
        for s in snare: add(CLAP, t0 + s * STEP, 0.55, -0.1)
def melody(t0, b, mel_set, gain, up=0):
    for st, m, ln in mel_set[b % 4]: add(mallet(m + up, ln * BEAT + 0.35), t0 + st * BEAT, gain, 0.35)

nb = int(round((FINAL_T - T0) / BAR)) + 1
for b in range(nb):
    t0 = T0 + b * BAR; chord, root = CH[PROG[b % 4]]; sec = sec_of(t0 + BAR / 2)
    if t0 >= FINAL_T - 1e-6:                                  # 마지막 화음
        for k, m in enumerate(chord): add(pluck(m, 2.6), t0 + k * 0.012, 0.32, -0.25)
        add(bass(root, 2.0), t0, 0.6); add(KICK, t0, 0.9); add(SNARE, t0, 0.55); add(mallet(chord[-1] + 12, 2.4), t0, 0.25, 0.3); continue
    if b == 0:                                                # 행진 스네어 롤 (점점 커짐)
        for s in range(16): add(SNARE, t0 + s * STEP, vel_roll(s, 16) * (1.0 if s % 4 == 0 else 0.7), 0.05)
        add(KICK, t0, 0.9); add(KICK, t0 + BAR / 2, 0.8); continue
    if b == 1:                                                # 도장 찍히는 순간(2.4초) 쿵
        add(KICK, t0, 1.0); add(SNARE, t0, 0.8, 0.05); add(bass(root - 12, 1.6), t0, 0.9)
        arp(t0, chord, 0.7); continue
    if b == 2:                                                # 제목 등장 직전: 점점 고조
        arp(t0, chord, 0.8); add(KICK, t0, 0.6)
        for k, s in enumerate(range(8, 16)): add(SNARE, t0 + s * STEP, 0.2 + 0.07 * k, 0.05)
        continue
    if sec == 'title':
        drums(t0); strum(t0, chord, 1.0); bassline(t0, root, 1.0)
    elif sec == 'm1':
        drums(t0, kv=0.7, sv=0.5, hv=0.8); strum(t0, chord, 0.95); bassline(t0, root, 0.9)
        if t0 >= 18.4: melody(t0, b, MEL_A, 0.22)
    elif sec == 'px':
        drums(t0, kick=(0, 8, 10), clap=True, sv=0.65); strum(t0, chord, 1.05); bassline(t0, root, 1.0); melody(t0, b, MEL_A, 0.3)
    elif sec == 'm2':
        drums(t0, kick=(0, 8, 10), ghost=(3, 11), clap=True, hat=range(16) if t0 >= 44.4 else range(0, 16, 2), kv=0.9)
        strum(t0, chord, 1.1); bassline(t0, root, 1.0); melody(t0, b, MEL_B, 0.3)
    elif sec == 'beats':
        drums(t0, kick=(0, 4, 8, 12), ghost=(3, 11), clap=True, hat=range(16), kv=0.95, sv=0.8, fill=(14, 15))
        strum(t0, chord, 1.15); bassline(t0, root, 1.05); melody(t0, b, MEL_B, 0.32); melody(t0, b, MEL_B, 0.1, 12)
    elif sec in ('msg', 'tags'):                              # 잔잔: 핑거피킹 + 부드러운 멜로디
        arp(t0, chord, 0.9); bassline(t0, root, 0.55, ((0, root), (8, root)))
        if sec == 'msg': melody(t0, b, MEL_A, 0.16)
        if sec == 'tags' and t0 >= 76.4:                      # 엔딩 직전 스네어 롤
            for k, s in enumerate(range(8, 16)): add(SNARE, t0 + s * STEP, 0.2 + 0.08 * k, 0.05)
            add(KICK, t0, 0.6)
    elif sec == 'end':
        drums(t0, kick=(0, 8, 10), ghost=(3, 11), clap=True, hat=range(0, 16, 2), kv=0.9, fill=(14, 15) if t0 >= 82.0 else ())
        strum(t0, chord, 1.1); bassline(t0, root, 1.0); melody(t0, b, MEL_A, 0.3)
    if abs(t0 - 78.4) < 1e-6:                                 # 엔딩 진입: 큰 한 방
        add(KICK, t0, 1.0); add(SNARE, t0, 0.8, 0.05)
# 리버브 + 에코로 공간감
def reverb(x, amt=0.16, tail=0.9):
    t = np.arange(int(tail * SR)) / SR; ir = rng.uniform(-1, 1, len(t)) * np.exp(-t * 5.2); ir[0] = 0
    return x + amt * fftconvolve(x, ir / np.sqrt(np.sum(ir ** 2)) * 0.35)[:len(x)]
L, R = reverb(L), reverb(R)
d = int(0.375 * SR); L[d:] += 0.12 * R[:-d]; R[d:] += 0.12 * L[:-d]
from scipy.signal import butter, sosfiltfilt
_sos = butter(4, 14000, 'low', fs=SR, output='sos'); L = sosfiltfilt(_sos, L); R = sosfiltfilt(_sos, R)   # 초고음 제거(압축 시 튀는 소리 방지)
fade = int(1.2 * SR); env = np.ones(N); env[-fade:] = np.linspace(1, 0, fade) ** 1.5; env[:int(0.01 * SR)] = np.linspace(0, 1, int(0.01 * SR))
st = np.stack([L * env, R * env], 1); st = np.tanh(st * 1.1) / np.tanh(1.1); st *= 0.89 / np.max(np.abs(st))
import wave
with wave.open('music_full.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype('<i2').tobytes())
print('ok', TOTAL, 'sec', nb, 'bars')
