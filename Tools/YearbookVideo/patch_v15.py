# v15 수정 (한 번만 실행)
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def edit(fn, pairs):
    s = open(fn, encoding='utf-8').read()
    for a, b, n in pairs:
        assert s.count(a) == n, (fn, a, s.count(a)); s = s.replace(a, b)
    open(fn, 'w', encoding='utf-8').write(s)
# 1) 사진 빼기  5) 행사명 여름성경학교
edit('render4.py', [
    ("'여름수련회'", "'여름성경학교'", 4),
    ("    a = name.split('_')\n", "    a = name.replace('여름수련회', '여름성경학교').split('_')\n", 1),
    ("a['name'].replace('_', ' ')", "a['name'].replace('여름수련회', '여름성경학교').replace('_', ' ')", 1),
    ("    for _p in MP: HOSTS[", "    for _p in [p_ for p_ in MP if os.path.basename(p_['full']) != 'PHOTO']: HOSTS[", 1),
])
edit('meta.py', [("'여름수련회'", "'여름성경학교'", 2),
    # 4) 검은 화면에 교회명이 남지 않게, 교회명 끄는 구간을 0.45초 일찍 시작
    ("[[O_(a, True), O_(b)] for a, b in meta['titles']]", "[[O_(a, True) - (0 if O_(a) - O_(a, True) > 2 else 0.45), O_(b)] for a, b in meta['titles']]", 1)])
edit('pace14.py', [("'여름수련회'", "'여름성경학교'", 1)])
# 2) 성탄 영상 소리  3) 음량 꺼짐  6) 성탄 배경음악
edit('build_audio.py', [
    ("put(S_m, mus, 0.85)\n", """# v15: 성탄발표회 제목~사진은 성탄 음악(파일 0:50부터), 성탄 영상 구간은 본문 음악 없이 아이들 소리만
xa = B0 + meta['titles_small'][-1] - 0.45; xb = B0 + meta['clip_t0']; xd = xb - xa + 0.4
ff(['-ss', '50', '-i', os.path.join(D, 'xmas_bgm.mp3'), '-t', f'{xd:.3f}', '-ar', str(SR), '-ac', '2', os.path.join(O, 'xmas_seg.wav')]); xm, _ = rd(os.path.join(O, 'xmas_seg.wav'))
xm = xm * (rms_bg / (float(np.sqrt((xm ** 2).mean())) + 1e-9)); fi_, fo_ = int(0.4 * SR), int(0.8 * SR)
xm[:fi_] *= np.linspace(0, 1, fi_)[:, None]; xm[-fo_:] *= np.linspace(1, 0, fo_)[:, None]
_off = np.clip((tm_ - (xa - 0.3)) / 0.6, 0, 1) * (tm_ < B0 + meta['clip_t0'] + meta['clip_dur'] + 1.5)
put(S_m, mus * (1 - _off[:, None]).astype(np.float32), 0.85)
put(xa, xm, 0.95); print('xmas music video', round(xa, 2), '~', round(xa + xd, 2))
""", 1),
    ("        cw, _ = rd(os.path.join(O, 'clipframes', f'seg{i}.wav')); n_",
     "        sp = os.path.join(O, 'clipframes', f'seg{i}.wav'); sp2 = os.path.join(O, f'clip_seg{i}_44.wav')\n        ff(['-i', sp, '-ar', str(SR), '-ac', '2', sp2]); cw, sr_ = rd(sp2); assert sr_ == SR\n        n_", 1),
])
s = open('build_audio.py', encoding='utf-8').read()
i = s.index("# v11: 11월 감사의 달 앞뒤"); j = s.index("mix = mix[:int(TOTAL * SR)]")
s = s[:i] + """# v15: 여름 구간 뒤 ~ 성탄발표회 앞의 본문에서 음악이 작아지는 곳을 모두 올림
def _rms(a, b): return float(np.sqrt((mix[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9)
wa, wb = B0 + meta['sec_summer'][1] + 6, B0 + meta['titles_small'][-1] - 2.5; hop = 0.1
ts2 = np.arange(wa, wb, hop); r2 = np.array([_rms(t_ - 0.5, t_ + 0.5) for t_ in ts2]); tg = float(np.median(r2))
g2 = np.clip(0.85 * tg / r2, 1.0, 2.8); g2 = np.convolve(np.pad(g2, 4, mode='edge'), np.ones(9) / 9, 'valid')
n_ = int((wb - wa) * SR); env_ = np.interp(wa + np.arange(n_) / SR, ts2, g2).astype(np.float32); r_ = int(0.6 * SR)
env_[:r_] = 1 + (env_[:r_] - 1) * np.linspace(0, 1, r_); env_[-r_:] = 1 + (env_[-r_:] - 1) * np.linspace(1, 0, r_)
mix[int(wa * SR):int(wa * SR) + n_] *= env_[:, None]; print('음량 보정 최대 x', round(float(g2.max()), 2), 'at', round(wa, 1), '~', round(wb, 1))
""" + s[j:]
open('build_audio.py', 'w', encoding='utf-8').write(s)
open('render_v15.sh', 'w', encoding='utf-8', newline='\n').write(open('render_v14.sh', encoding='utf-8').read().replace('v14', 'v15'))
edit('assemble.sh', [('_v14_1080p', '_v15_1080p', 2)])
print('ok')
