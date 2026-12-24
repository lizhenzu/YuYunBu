# v14 (한 번만 실행): 여름수련회 시작 4초 로고 장면 + 삭제한 사진의 얼굴 제외
import os, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); DEMO = os.path.join(HERE, '..', 'out', '시안', '수련회')

def patch(fn, pairs):
    p = os.path.join(HERE, fn); raw = open(p, encoding='utf-8', newline='').read(); bom = raw.startswith('\ufeff'); nl = '\r\n' if '\r\n' in raw else '\n'
    s = raw.lstrip('\ufeff').replace('\r\n', '\n')
    for old, new in pairs:
        assert s.count(old) == 1, (fn, old, s.count(old)); s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(('\ufeff' if bom else '') + s.replace('\n', nl)); print('ok', fn)

# 로고 장면 부품을 code 폴더로
os.makedirs(os.path.join(HERE, 'summer'), exist_ok=True)
for f in ('ship.png', 'logo.jpg', 'demo.py'): shutil.copy2(os.path.join(DEMO, f), os.path.join(HERE, 'summer', f))
open(os.path.join(HERE, 'summer_intro.py'), 'w', encoding='utf-8').write('''# 여름수련회 시작 4초 (B안 배 돌진, 움직임 조금 느리게)
import os, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'summer'))
import demo as D
DUR, LEAD = 4.0, 0.25                     # 제목 시작 0.25초 전부터 (배 쾅이 여름 주제곡의 쾅과 맞음)
_k = 5.4 / 4.0; _ti = np.linspace(0, 4.0, 4001)
_hit = ((_ti >= 0.75) & (_ti < 1.05)) | ((_ti >= 1.45) & (_ti < 1.75)); _slow = np.where(_hit, 1 + (_k - 1) * 0.35, _k)
_to = np.concatenate([[0], np.cumsum((_slow[1:] + _slow[:-1]) / 2 * np.diff(_ti))])
def frame(T):
    return np.clip(D.fb(float(np.interp(T, _to, _ti)))[0] + 0.5, 0, 255).astype(np.uint8)
def sfx(path):
    o = lambda t: float(np.interp(t, _ti, _to)); D.DUR = DUR
    D.sfx(path, [(o(.75), .9), (o(1.45), .8)], [(o(.1), o(.76)), (o(1.15), o(1.46))], o(1.6))
''')
print('ok summer_intro.py')

patch('final_movie.py', [
 ("def fr_at(f):\n    t = f / FPS\n",
  "import summer_intro as SI\nSUM_T0 = next(s for s in g['SC'] if s.get('title') == '여름수련회' and s['layout'] == 'title')['t0'] - SI.LEAD\ndef fr_at(f):\n    t = f / FPS\n    u = t - SUM_T0\n    if 0 <= u < SI.DUR:\n        a = smooth(u / 0.1) * smooth((SI.DUR - u) / 0.25)\n        fin = SI.frame(u)\n        return fin if a >= 0.999 else blendf(body(f), fin, a)\n"),
])
patch('meta.py', [("meta['titles_small'] = ", "_su = next(s for s in SC if s.get('title') == '여름수련회' and s['layout'] == 'title')['t0']\nmeta['summer_t'] = _su - 0.25; meta['titles'].append([_su - 0.25, _su + 3.75])      # 로고 장면 동안 아래 글씨 끔\nmeta['titles_small'] = ")])
patch('build_audio.py', [
 ("for t0_, x in songs: put(t0_ - 0.6, _wh, 0.55); put(t0_, _bm, 0.6)\n",
  "for t0_, x in songs[:1]: put(t0_ - 0.6, _wh, 0.55); put(t0_, _bm, 0.6)      # 여름은 로고 장면 효과음으로 대신\nimport summer_intro as SI\nSI.sfx(os.path.join(O, 'summer_sfx.wav'))\nimport wave as _wv\nwith _wv.open(os.path.join(O, 'summer_sfx.wav'), 'rb') as w_: sx_ = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32) / 32768; assert w_.getframerate() == SR\nput(B0 + meta['summer_t'], sx_, 0.65)\n"),
])

# 일부러 삭제한 사진(v12 이후)의 얼굴 조각은 쓰지 않음 (파일은 지우지 않음)
patch('ending_sketch.py', [("def pick_faces(face_dir, n):\n    fs = sorted(glob.glob(os.path.join(face_dir, '*.jp*g')) + glob.glob(os.path.join(face_dir, '*.png')))\n",
  "GONE = ('b63c333bd07e4217a84af052fa7b57b8_', 'fcacf1dd581d480282b9887325f4ede0_', 'BandPhoto_78722624807_')\ndef pick_faces(face_dir, n):\n    fs = sorted(glob.glob(os.path.join(face_dir, '*.jp*g')) + glob.glob(os.path.join(face_dir, '*.png')))\n    fs = [f for f in fs if not os.path.basename(f).startswith(GONE)]\n")])
patch('ending5.py', [("if f not in set(body_files))", "if f not in set(body_files) and not os.path.basename(f).startswith(ES.GONE))")])
