# v11 코드 수정 (한 번만 실행)
import os
HERE = os.path.dirname(os.path.abspath(__file__))
def patch(fn, pairs):
    p = os.path.join(HERE, fn); raw = open(p, encoding='utf-8', newline='').read(); bom = raw.startswith('\ufeff'); nl = '\r\n' if '\r\n' in raw else '\n'
    s = raw.lstrip('\ufeff').replace('\r\n', '\n')
    for old, new in pairs:
        assert s.count(old) == 1, (fn, old, s.count(old)); s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(('\ufeff' if bom else '') + s.replace('\n', nl)); print('ok', fn)
patch('render4.py', [("'pick_v10.json'", "'pick_v11.json'")])
patch('ending5.py', [
 ("SWEND = None                     # v9:", "PERF = None                      # v11: (모듈, 시작 te)\nSWEND = None                     # v9:"),
 ("    if SWEND is not None and te > SWEND - 2.0: return swirl(fr, te)\n",
  """    if PERF is not None and te >= PERF[1]:
        me = sys.modules[__name__]
        return PERF[0].swirl(me, fr, te, PERF[1]) if te > SWEND - 2.0 else PERF[0].frame(me, fr, te, PERF[1])
    if SWEND is not None and te > SWEND - 2.0: return swirl(fr, te)
"""),
])
patch('final_movie.py', [
 ("TE_CUT = SM_ + k_ * BEAT_ - B0_ - TX0 ", "TE_CUT = SM_ + (k_ + 6) * BEAT_ - B0_ - TX0 "),                       # 퍼포먼스만큼 6박(약 2.9초) 길게
 ("E.SWEND = TE_CUT\n", "E.SWEND = TE_CUT\nimport perf_boat as PB\nE.PERF = (PB, TE_CUT - 2.0 - PB.END); PB.setup(E, E.PERF[1] + 1.6)\n"),
])
s = open(os.path.join(HERE, 'build_audio.py'), encoding='utf-8-sig', newline='').read().replace('\r\n', '\n')
a = s.index('# v10: 11월 감사의 달'); b = s.index('mix = mix[:int(TOTAL * SR)]; pk')
new = '''# v11: 11월 감사의 달 앞뒤(약 5:12~5:20)의 작은 부분만 골라 올려서 주변과 고르게
tn = B0 + meta['titles_small'][3] - 0.45                                  # 네 번째 작은 제목 = 11월 감사의 달
def _rms(a, b): return float(np.sqrt((mix[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9)
wa, wb = tn - 5.5, tn + 3.5; hop = 0.1
tg = float(np.median([_rms(t_, t_ + 0.4) for t_ in np.r_[np.arange(wa - 20, wa, 0.4), np.arange(wb, wb + 20, 0.4)]]))
ts2 = np.arange(wa, wb, hop); g2 = np.array([min(2.8, max(1.0, tg / _rms(t_ - 0.3, t_ + 0.3))) for t_ in ts2])
g2 = np.convolve(np.pad(g2, 3, mode='edge'), np.ones(7) / 7, 'valid')
n_ = int((wb - wa) * SR); env_ = np.interp(wa + np.arange(n_) / SR, ts2, g2).astype(np.float32); r_ = int(0.6 * SR)
env_[:r_] = 1 + (env_[:r_] - 1) * np.linspace(0, 1, r_); env_[-r_:] = 1 + (env_[-r_:] - 1) * np.linspace(1, 0, r_)
mix[int(wa * SR):int(wa * SR) + n_] *= env_[:, None]; print('감사의 달 구간 음량 보정 최대 x', round(float(g2.max()), 2), 'at', round(wa, 1), '~', round(wb, 1))
'''
open(os.path.join(HERE, 'build_audio.py'), 'w', encoding='utf-8', newline='').write((s[:a] + new + s[b:]).replace('\n', '\r\n' if '\r\n' in open(os.path.join(HERE, 'build_audio.py'), newline='', encoding='utf-8-sig').read() else '\n')); print('ok build_audio.py')
