# 배포판 소리: 타이머 틱 + 뱃고동 + 제목/인트로 효과음 + 음악(123.6BPM으로 맞춤, 박자 정렬, 7분 길이로 구간 이어붙임) + 전환 휘익/스티커 팝
import os, sys, json, subprocess, wave
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, stft
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.abspath(os.path.join(HERE, '..')); D = os.path.join(B, 'data'); O = os.path.join(B, 'out')
SR = 44100; BEAT = 60 / 123.6; BAR = 4 * BEAT
meta = json.load(open(os.path.join(O, 'meta.json'), encoding='utf-8'))
INTRO_DUR = 1318 / 30; MAIN_DUR = meta['total_frames'] / 30; XF = 0.6; B0 = INTRO_DUR - XF; TOTAL = B0 + MAIN_DUR
def rd(p):
    sr, x = wavfile.read(p); x = x.astype(np.float32) / (32768.0 if x.dtype == np.int16 else 1.0)
    return (np.stack([x, x], 1) if x.ndim == 1 else x), sr
def ff(args): subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + args, check=True)
# ---- 음악: 119.89BPM → 123.6BPM
P0 = 0.50046; f = P0 / BEAT; ff(['-i', os.path.join(D, 'bright_long2.wav'), '-af', f'atempo={f:.6f}', '-ar', str(SR), '-ac', '2', os.path.join(O, 'music_tempo.wav')])
M, _ = rd(os.path.join(O, 'music_tempo.wav')); print('music', len(M) / SR, 'atempo', round(f, 5))
# 박자 위상
mono = M[:SR * 90, :].mean(1); fr_, t_, Z = stft(mono, SR, nperseg=2048, noverlap=2048 - 44); Mg = np.log1p(np.abs(Z[:60]) * 50); on = np.maximum(0, np.diff(Mg, axis=1)).sum(0); on -= on.mean(); fps = SR / 44
ph = []; cand = np.arange(-BEAT / 2, BEAT / 2, 0.002)
for d in cand:
    ks = np.arange(0, int(88 / BEAT)); idx = np.round((ks * BEAT + d) * fps).astype(int); idx = idx[(idx >= 0) & (idx < len(on))]; ph.append(on[idx].mean())
d0 = float(cand[int(np.argmax(ph))]); print('beat phase d =', round(d0, 3), 'peak/mean', round(float(np.max(ph) / (np.mean(np.abs(ph)) + 1e-9)), 2))
# ---- 구간 이어붙이기 (마디=4박 단위, 이음새는 이웃한 같은 위치에서 등전력 크로스페이드)
segs = [(0, 78), (50, 106), (62, 138)]; XFT = int(2 * BEAT * SR)
def piece(b0, b1, pre, post): s = int(b0 * BAR * SR) - (XFT // 2 if pre else 0); e = int(b1 * BAR * SR) + (XFT // 2 if post else 0); return M[max(0, s):e]
parts = [piece(a, b, i > 0, i < len(segs) - 1) for i, (a, b) in enumerate(segs)]
out = parts[0]; fade = np.linspace(0, 1, XFT)[:, None]
for p_ in parts[1:]:
    a_tail = out[-XFT:] * np.cos(fade * np.pi / 2); b_head = p_[:XFT] * np.sin(fade * np.pi / 2); out = np.concatenate([out[:-XFT], a_tail + b_head, p_[XFT:]])
MUS = out; print('music built', len(MUS) / SR)
m = 79; S_m = B0 + 0.3 - m * BEAT - d0
while S_m < 5.0: S_m += BEAT
while S_m > 5.6: S_m -= BEAT
print('music start in video', round(S_m, 3), 'video total', round(TOTAL, 2))
mix = np.zeros((int((TOTAL + 1.0) * SR), 2), np.float32)
def put(t0, x, g=1.0):
    i = int(t0 * SR); x = x if x.ndim == 2 else np.stack([x, x], 1); x = x[:max(0, len(mix) - i)]
    if i >= 0: mix[i:i + len(x)] += x * g
mus = MUS.copy(); n_in = int(1.6 * SR); mus[:n_in] *= (np.linspace(0, 1, n_in) ** 1.5)[:, None]
n_out = int(3.0 * SR); tail_start = int((TOTAL - S_m - 3.0) * SR)
if 0 < tail_start < len(mus): mus[tail_start:tail_start + n_out] *= np.linspace(1, 0, min(n_out, len(mus) - tail_start))[:, None]; mus[tail_start + n_out:] = 0
if meta.get('clip_t0') is not None:                       # 성탄 영상 구간: 배경음악 15%로 낮춤(1초 램프)
    ct0 = B0 + meta['clip_t0']; ct1 = ct0 + meta['clip_dur']; tt_ = S_m + np.arange(len(mus)) / SR
    env = 1 - 0.85 * np.clip((tt_ - (ct0 - 0.2)) / 1.0, 0, 1)                       # 영상 시작: 15%로 낮춤
    env = env * (1 - np.clip((tt_ - (ct1 - 0.2)) / 1.0, 0, 1) ** 1.2)                         # 모자이크 시작: 옛 음악은 1초에 걸쳐 사라짐
    mus = mus * env[:, None].astype(np.float32)
SECS = [('sec_winter', r'D:\Photo\mp3\mp3_ccm\2024_내가바로교회에요.mp3', 2.5),
        ('sec_summer', r'C:\Users\USER\Downloads\2026 여름성경학교 유초등부 주제곡 [LLrGPCuzcUs].mp3', 10.0)]
XS = 3.0; tm_ = S_m + np.arange(len(mus)) / SR; keep = np.ones(len(mus), np.float32); songs = []
rms_bg = float(np.sqrt((mus[int(20 * SR):int(120 * SR)] ** 2).mean())) * 0.85
for key, path, ss in SECS:
    a_, b_ = [B0 + v for v in meta[key]]; t0_ = a_ + 0.75; dur = (b_ + XS / 2) - t0_
    w = np.clip((tm_ - a_) / 0.6, 0, 1) * np.clip((b_ + XS / 2 - tm_) / XS, 0, 1); keep *= np.cos(w * np.pi / 2).astype(np.float32)
    tmp = os.path.join(O, key + '.wav'); ff(['-stream_loop', '-1', '-i', path, '-ss', f'{ss:.3f}', '-t', f'{dur:.3f}', '-ar', str(SR), '-ac', '2', tmp]); x, _ = rd(tmp)
    x = x * (rms_bg / (float(np.sqrt((x ** 2).mean())) + 1e-9)) * (0.75 if key == 'sec_winter' else 1.0); n = int(XS * SR); ramp = np.sin(np.linspace(0, 1, n) * np.pi / 2).astype(np.float32)[:, None]
    m_ = int(0.02 * SR); x[:m_] *= np.linspace(0, 1, m_)[:, None]; x[-n:] *= ramp[::-1]; songs.append((t0_, x)); print(key, 'video', round(a_, 2), '~', round(b_, 2), os.path.basename(path), 'from', ss)
mus = mus * keep[:, None]
# v15: 성탄발표회 제목~사진은 성탄 음악(파일 0:50부터), 성탄 영상 구간은 본문 음악 없이 아이들 소리만
xa = B0 + meta['titles_small'][-1] - 0.9; xb = B0 + meta['clip_t0']; xd = xb - xa + 0.4
ff(['-ss', '50', '-i', os.path.join(D, 'xmas_bgm.mp3'), '-t', f'{xd:.3f}', '-ar', str(SR), '-ac', '2', os.path.join(O, 'xmas_seg.wav')]); xm, _ = rd(os.path.join(O, 'xmas_seg.wav'))
xm = xm * (rms_bg / (float(np.sqrt((xm ** 2).mean())) + 1e-9)); fi_, fo_ = int(0.4 * SR), int(0.8 * SR)
h_ = int(0.4 * SR); lv_ = np.array([np.sqrt((xm[i_:i_ + h_] ** 2).mean()) + 1e-9 for i_ in range(0, len(xm), h_)])
gx = np.interp(np.arange(len(xm)) / h_ - 0.5, np.arange(len(lv_)), np.clip(np.median(lv_) / lv_, 1.0, 1.8)); xm = xm * gx[:, None].astype(np.float32)      # 여린 첫머리 보강
xm[:fi_] *= np.linspace(0, 1, fi_)[:, None]; xm[-fo_:] *= np.linspace(1, 0, fo_)[:, None]
_off = np.clip((tm_ - (xa + 0.1)) / 0.8, 0, 1) * (tm_ < B0 + meta['clip_t0'] + meta['clip_dur'] + 1.5)
put(S_m, mus * (1 - _off[:, None]).astype(np.float32), 0.85)
put(xa, xm, 1.22); print('xmas music video', round(xa, 2), '~', round(xa + xd, 2))
for t0_, x in songs: put(t0_, x, 1.0)
_g = np.random.default_rng(1); _n = int(0.6 * SR)
_wh = (np.convolve(_g.standard_normal(_n), np.ones(11) / 11, 'same') * np.linspace(0, 1, _n) ** 2.5 * 0.9).astype(np.float32)
_t = np.arange(int(1.1 * SR)) / SR
_bm = (np.sin(2 * np.pi * (45 * _t + 40 * (1 - np.exp(-12 * _t)) / 12)) * np.exp(-4 * _t) * 0.85 + _g.standard_normal(len(_t)) * np.exp(-35 * _t) * 0.35).astype(np.float32)
import summer_intro as SI, winter_intro as WI, wave as _wv
for name_, start_, title_ in meta['logos']:
    pth = os.path.join(O, name_ + '_sfx.wav'); (WI if name_ == 'winter' else SI).sfx(pth)
    ff(['-i', pth, '-ar', str(SR), '-ac', '2', pth[:-4] + '_44.wav']); sx_, _ = rd(pth[:-4] + '_44.wav')
    put(B0 + start_, sx_, 0.65)
    put(B0 + title_ + 0.75 - 0.6, _wh, 0.55); put(B0 + title_ + 0.75, _bm, 0.6)      # 행사명 '쾅'
for t in meta['titles_small']: put(B0 + t - 0.45, _wh[-int(0.45 * SR):], 0.25); put(B0 + t, _bm, 0.25)      # 작은 행사 화면: 효과음만 작게
put(B0 + meta['swirl_t'] - 0.6, _wh, 0.35); put(B0 + meta['swirl_t'], _bm, 0.3)                              # 얼굴 빨려들기 → 번쩍
# v12: 믿음의 배 — 배가 되는 순간의 휘익, 글자로 갈라지는 순간의 반짝임
pt = B0 + meta['perf_t']
put(pt + 0.4, _wh, 0.3)
for k_, fq in enumerate((1047, 1319, 1568, 2093, 2637)):
    x_ = np.arange(int(0.5 * SR)) / SR; put(pt + 1.95 + 0.11 * k_, (np.sin(2 * np.pi * fq * x_) * np.exp(-x_ * 9)).astype(np.float32), 0.07)
# ---- 마무리 새 곡(Stereojam "Unbreakable Will" 앨범 9번째 곡 끝부분) : 모자이크 시작부터 영상 끝까지, 곡의 자연스러운 끝과 맞춤
UBF = r'D:\Photo\mp3\yt1z.net - Unbreakable Will - Full Album 30 Min of Epic Motivational Music by StereojamMusic (320 KBps).mp3'
ubd = TOTAL - ct1; ub0 = 0.0                                                             # 파일 맨 앞부분(0:00~)부터
ff(['-ss', f'{ub0:.3f}', '-t', f'{ubd + 1.0:.3f}', '-i', UBF, '-ar', str(SR), '-ac', '2', os.path.join(O, 'ub_seg.wav')]); ub, _ = rd(os.path.join(O, 'ub_seg.wav'))
rms_old = float(np.sqrt((mus[int((ct0 - S_m - 22) * SR):int((ct0 - S_m - 2) * SR)] ** 2).mean() + 1e-9)) * 0.85          # 옛 음악(본문 끝부분) 평균 세기
ub = ub * (rms_old / (float(np.sqrt((ub[:int(30 * SR)] ** 2).mean())) + 1e-9)) * 0.95
nin = int(0.5 * SR); ub[:nin] *= np.linspace(0, 1, nin)[:, None]; nout = int(3.0 * SR); ub[len(ub) - nout - int(1.0 * SR):len(ub) - int(1.0 * SR)] *= np.linspace(1, 0, nout)[:, None]; ub[len(ub) - int(1.0 * SR):] = 0
put(ct1 - 0.2, ub, 1.0); print('new music: track pos', round(ub0, 1), 'at video', round(ct1, 2), 'len', round(ubd, 1))
if meta.get('clip_t0') is not None:                       # 성탄 영상의 소리(3구간, 각 10박자, 0.35초 페이드)
    TB = 10 * BEAT
    for i in range(3):
        sp = os.path.join(O, 'clipframes', f'seg{i}.wav'); sp2 = os.path.join(O, f'clip_seg{i}_44.wav')
        ff(['-i', sp, '-ar', str(SR), '-ac', '2', sp2]); cw, sr_ = rd(sp2); assert sr_ == SR
        n_ = int((TB + 0.5) * SR); cw = cw[:n_].copy(); fi = int(0.35 * SR)
        cw[:fi] *= np.linspace(0, 1, fi)[:, None]; cw[-fi:] *= np.linspace(1, 0, fi)[:, None]; put(B0 + meta['clip_t0'] + i * TB, cw, 0.62)
# ---- 타이머 틱
sys.path.insert(0, HERE); os.environ['YB_NOFOOT'] = '1'
import timer_mock as TM; TM.sfx(); tk, _ = rd(os.path.join(HERE, 'tick.wav')); put(0.0, tk, 0.9)
# ---- 뱃고동 (타이머 직후 제목 시작 때)
ff(['-i', os.path.join(D, 'deep-harbor-ship-horn-7bbba38c.mp3'), '-ar', str(SR), '-ac', '2', os.path.join(O, 'horn.wav')]); hn, _ = rd(os.path.join(O, 'horn.wav')); [put(5.05 + k_ * 2.45, hn, g_) for k_, g_ in enumerate((1.0, 0.92))]      # 뱃고동 2번 (뿌우~ 뿌우~)
# ---- 제목 효과음 / 인트로 효과음 (인트로 효과음은 배지 휘~ 강화판을 새로 만든다)
ts_, _ = rd(os.path.join(D, 'tsfx_2.wav')); put(5.0, ts_, 0.7)
g_path = os.path.join(O, 'introG_sfx.wav')
if not os.path.exists(g_path): subprocess.run([sys.executable, '-X', 'utf8', os.path.join(HERE, 'mk_intro_sfx.py'), g_path], check=True, cwd=D, env=dict(os.environ, YB_SCALE='1'))
ig, _ = rd(g_path); put(5.0 + 5.5, ig, 0.95)
# ---- 전환 휘익 + 스티커 팝 (본문)
rs = np.random.RandomState(4)
def swish(dur, lo, hi):
    n = int(dur * SR); x = rs.randn(n).astype(np.float32); y = np.zeros(n, np.float32); seg = 1024
    for i0 in range(0, n, seg):
        c = lo + (hi - lo) * (i0 / n); b, a = butter(2, [max(80, c * 0.6) / (SR / 2), min(0.95, c * 1.5 / (SR / 2))], btype='band'); y[i0:i0 + seg] = lfilter(b, a, x[max(0, i0 - 64):i0 + seg])[-len(x[i0:i0 + seg]):]
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.3; y = y * env; return y / (np.abs(y).max() + 1e-6)
SW = [swish(0.5, 500, 2800), swish(0.5, 700, 3600), swish(0.55, 400, 2200)]
for i, t in enumerate(meta['tr']): put(B0 + t + 0.02, SW[i % 3], 0.16)
def bell(fq, d):
    x = np.arange(int(d * SR)) / SR; return (np.sin(2 * np.pi * fq * x) + 0.3 * np.sin(2 * np.pi * fq * 2.76 * x) * np.exp(-x * 6)) * np.exp(-x * 7)
for t, nm in meta['ev']: put(B0 + t + 0.12, (bell(880, 0.5) + 0.6 * bell(1318, 0.5)).astype(np.float32), 0.22)
# v15: 여름 구간 뒤 ~ 성탄발표회 앞의 본문에서 음악이 작아지는 곳을 모두 올림
def _rms(a, b): return float(np.sqrt((mix[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9)
wa, wb = B0 + meta['sec_summer'][1] + 6, B0 + meta['titles_small'][-1] - 2.5; hop = 0.1
ts2 = np.arange(wa, wb, hop); r2 = np.array([_rms(t_ - 0.5, t_ + 0.5) for t_ in ts2]); tg = float(np.median(r2))
g2 = np.clip(1.05 * tg / r2, 1.0, 3.2); g2 = np.convolve(np.pad(g2, 4, mode='edge'), np.ones(9) / 9, 'valid')
n_ = int((wb - wa) * SR); env_ = np.interp(wa + np.arange(n_) / SR, ts2, g2).astype(np.float32); r_ = int(0.6 * SR)
env_[:r_] = 1 + (env_[:r_] - 1) * np.linspace(0, 1, r_); env_[-r_:] = 1 + (env_[-r_:] - 1) * np.linspace(1, 0, r_)
mix[int(wa * SR):int(wa * SR) + n_] *= env_[:, None]; print('음량 보정 최대 x', round(float(g2.max()), 2), 'at', round(wa, 1), '~', round(wb, 1))
mix = mix[:int(TOTAL * SR)]; pk = np.abs(mix).max(); print('peak before norm', round(float(pk), 2))
wavfile.write(os.path.join(O, 'mix_raw.wav'), SR, (np.clip(mix / max(1.0, pk / 0.95), -1, 1) * 32767).astype(np.int16))
ff(['-i', os.path.join(O, 'mix_raw.wav'), '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', os.path.join(O, 'mix.wav')]); print('audio done', TOTAL)
