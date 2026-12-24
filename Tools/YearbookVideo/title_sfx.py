import os
import numpy as np, wave, sys
from scipy.signal import lfilter
SR = 44100; rng = np.random.default_rng(5); T = 6.0
def tt(d): return np.arange(int(d * SR)) / SR
def bell(f, d=1.0, soft=0.01):
    x = tt(d); env = np.minimum(1, x / soft) * np.exp(-x * 4.5 / d); return (np.sin(2 * np.pi * f * x) + 0.33 * np.sin(2 * np.pi * f * 2.76 * x) * np.exp(-x * 6) + 0.18 * np.sin(2 * np.pi * f * 4.1 * x) * np.exp(-x * 9)) * env
def lp(x, fc): a = np.exp(-2 * np.pi * fc / SR); return lfilter([1 - a], [1, -a], x)
def glide(d, f0, f1): x = tt(d); return np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * (x / d) ** 1.6) / SR) * np.sin(np.pi * x / d) ** 2
def sweep(d, fc, rev=False):
    x = tt(d); n = lp(rng.standard_normal(len(x)), fc); e = np.sin(np.pi * np.clip(x / d, 0, 1) ** (1.5 if rev else 0.7)) ** 1.6; return n * e / (np.abs(n * e).max() + 1e-6)
def sparkle(buf, t0, cnt, vol):
    for i in range(cnt): add(buf, t0 + i * 0.05 + rng.random() * 0.03, bell([2093, 2349, 2637, 3136, 3520][rng.integers(0, 5)], 0.7), vol * (1 - i / (cnt + 2)))
def add(buf, t0, sig, g=1.0):
    s = int(t0 * SR); e = min(len(buf), s + len(sig))
    if s < len(buf): buf[s:e] += (sig[:e - s] * g).astype(np.float32)
def make(k, path):
    b = np.zeros(int(T * SR), np.float32)
    if k == '1':
        add(b, 0.15, bell(1568, 0.6), 0.2); add(b, 0.8, glide(1.9, 380, 1100), 0.12); sparkle(b, 1.2, 8, 0.05)
        add(b, 2.5, sum(bell(f, 2.0, 0.1) for f in (523, 659, 784)), 0.14); add(b, 4.3, sweep(1.3, 3000, True), 0.22); add(b, 5.2, bell(2093, 0.9, 0.004) + 0.6 * bell(3136, 0.9, 0.004), 0.16)
    if k == '2':
        add(b, 0.2, sweep(4.3, 700) * np.sin(np.pi * tt(4.3) / 4.3) ** 1.0, 0.16); add(b, 0.9, bell(880, 0.8), 0.1)
        add(b, 1.8, bell(659, 1.0, 0.1) * 0.6, 0.12); add(b, 3.0, sum(bell(f, 1.8, 0.1) for f in (523, 659, 784)), 0.14); add(b, 4.2, glide(1.2, 500, 900), 0.10); add(b, 5.35, bell(1047, 0.8, 0.01) + 0.5 * bell(1568, 0.8, 0.01), 0.14)
    if k == '3':
        for i in range(9): add(b, 0.6 + i * 0.27, bell([784, 880, 988, 1047, 1175, 1319, 1480, 1568, 1760][i], 0.6, 0.005), 0.1)
        for i in range(4): add(b, 3.0 + 0.22 * i, bell([1047, 1175, 1319, 1568][i], 1.0, 0.005), 0.14)
        add(b, 4.4, sweep(1.3, 3000, True), 0.22); add(b, 5.2, bell(2093, 0.9, 0.004) + 0.6 * bell(3136, 0.9, 0.004), 0.16)
    b /= max(1.0, np.abs(b).max() / 0.85); w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(b, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
for k in '123': make(k, f'tsfx_{k}.wav')
print('ok')
