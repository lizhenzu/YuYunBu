# v14 최종 (patch_v14.py 다음에 한 번만 실행)
import os, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); DEMO = os.path.join(HERE, '..', 'out', '시안', '겨울')

def read(fn):
    raw = open(os.path.join(HERE, fn), encoding='utf-8', newline='').read()
    return raw.lstrip('\ufeff').replace('\r\n', '\n'), raw.startswith('\ufeff'), '\r\n' if '\r\n' in raw else '\n'
def write(fn, s, bom=False, nl='\n'):
    open(os.path.join(HERE, fn), 'w', encoding='utf-8', newline='').write(('\ufeff' if bom else '') + s.replace('\n', nl))
def patch(fn, pairs):
    s, bom, nl = read(fn)
    for old, new in pairs:
        assert s.count(old) == 1, (fn, old, s.count(old)); s = s.replace(old, new)
    write(fn, s, bom, nl); print('ok', fn)
def between(fn, a, b, new):          # a 부터 b 앞까지를 new 로
    s, bom, nl = read(fn); i = s.index(a); j = s.index(b, i); write(fn, s[:i] + new + s[j:], bom, nl); print('ok', fn)

# 겨울 로고 장면 부품 (시안 C) — 그림 파일 저장 부분은 빼고 가져온다(여러 프로세스가 동시에 쓰지 않게)
os.makedirs(os.path.join(HERE, 'winter'), exist_ok=True)
shutil.copy2(os.path.join(DEMO, 'cover.jpg'), os.path.join(HERE, 'winter', 'cover.jpg'))
w = open(os.path.join(DEMO, 'demo_w.py'), encoding='utf-8').read()
w = w.replace("os.path.join(HERE, '..', '..', '..', 'code', 'summer')", "os.path.join(HERE, '..', 'summer')")
w = '\n'.join(l for l in w.split('\n') if not l.startswith('Image.fromarray(clean).save'))
open(os.path.join(HERE, 'winter', 'demo_w.py'), 'w', encoding='utf-8').write(w)
write('winter_intro.py', '''# 겨울성경학교 시작 4초 (C안 로켓 번쩍)
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'summer')); sys.path.insert(0, os.path.join(HERE, 'winter'))
import demo as D
import demo_w as WD
D.sfx = WD._sfx                                   # 여름 효과음에는 로켓 소리가 섞이지 않게
def frame(T):
    return np.clip(WD.fc(T) + 0.5, 0, 255).astype(np.uint8)
def sfx(path):
    D.DUR = 4.0; WD.FLY[:] = [(0.1, 1.35, 0.9), (1.55, 2.3, 0.7)]
    WD.sfx_rocket(path, [(0.75, 1.1), (2.3, 0.5)], [(0.1, 0.76), (1.55, 2.3)], 0.95)
''')

# 본편: 끼워 넣기
between('final_movie.py', 'import summer_intro as SI\n', "if __name__ == '__main__':", '''import summer_intro as SI, winter_intro as WI, pace14 as PC
BASE_TOTAL = TOTAL; OPS = PC.build(g['SC'], BASE_TOTAL); PLAN = PC.plan(OPS, BASE_TOTAL); TOTAL = len(PLAN)
def base_at(f):
    t = f / FPS
    if t < TAIL_T0: return body(f)
    te = t - TX0
    if t < TX0: return E.frame(te, body(f), smooth((t - (TAIL_T0 + 0.5)) / (LEAD - 0.9)))
    fin = E.frame(te) if te < TE_CUT else GB.FR['B3'](te - TE_CUT + 0.3)      # 카드를 0.3초 당겨 빈 화면 없앰
    fl = math.exp(-((te - TE_CUT) / 0.22) ** 2)                # v9: 번쩍
    return fin if fl < 0.01 else np.clip(fin.astype(np.float32) + 100 * fl, 0, 255).astype(np.uint8)
_LAST = [None, None]
def base_cached(f):
    if _LAST[0] != f: _LAST[0], _LAST[1] = f, np.ascontiguousarray(base_at(f))
    return _LAST[1]
def fr_at(f):
    p = PLAN[f]
    if p[0] == 'base': return base_cached(p[1])
    _, name, k, n, fa, fb = p
    u = k / FPS; dur = n / FPS
    fin = (WI if name == 'winter' else SI).frame(min(u, 3.999))
    if u < 0.2: return blendf(base_cached(fa), fin, smooth((u + 1 / FPS) / 0.2))
    if u > dur - 0.3: return blendf(fin, base_cached(fb), smooth((u - (dur - 0.3)) / 0.3))
    return fin
''')
s, _, _ = read('final_movie.py'); assert 'def blendf' in s.split('import summer_intro')[0] and 'def smooth' in s.split('import summer_intro')[0]

# 완성 시간으로 바꿔서 meta.json 에
between('meta.py', "_su = next(s", "meta['titles_small'] = ", '')
patch('meta.py', [("json.dump(meta,", '''# v14: 모든 시각을 끼워 넣은 뒤의 시간으로
O_ = lambda t, b=False: PC.out_time(OPS, t, b)
for k_ in ('group_t0', 'clip_t0', 'TX0', 'TAIL_T0', 'swirl_t', 'perf_t'):
    if meta[k_] is not None: meta[k_] = O_(meta[k_])
meta['tr'] = [round(O_(t), 3) for t in meta['tr']]; meta['ev'] = [[round(O_(t), 3), v] for t, v in meta['ev']]
meta['titles_small'] = [O_(t) for t in meta['titles_small']]
meta['logos'] = []
for key_, nm_ in (('sec_winter', '겨울성경학교'), ('sec_summer', '여름수련회')):
    a_, b_ = meta[key_]; meta['logos'].append([PC.LOGOS[nm_], O_(a_, True), O_(a_)]); meta[key_] = [O_(a_, True), O_(b_, True)]
meta['titles'] = [[O_(a, True), O_(b)] for a, b in meta['titles']]
meta['foot_frame'] = int(round(O_(meta['foot_frame'] / FPS) * FPS))
meta['added_sec'] = sum(o[2] for o in OPS) / FPS
json.dump(meta,''')])

# 소리
between('build_audio.py', 'for t0_, x in songs[:1]:', "for t in meta['titles_small']:", '''import summer_intro as SI, winter_intro as WI, wave as _wv
for name_, start_, title_ in meta['logos']:
    pth = os.path.join(O, name_ + '_sfx.wav'); (WI if name_ == 'winter' else SI).sfx(pth)
    with _wv.open(pth, 'rb') as w_: sx_ = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32) / 32768; assert w_.getframerate() == SR
    put(B0 + start_, sx_, 0.65)
    put(B0 + title_ + 0.75 - 0.6, _wh, 0.55); put(B0 + title_ + 0.75, _bm, 0.6)      # 행사명 '쾅'
''')

# 얼굴: 원본 사진이 폴더에 없는 조각은 모두 제외 (렌더 때마다 검사, 파일은 지우지 않음)
between('ending_sketch.py', 'GONE = (', 'def pick_faces', '''import re
def _stems():
    out = set()
    for b_, ds, fs in os.walk(r'D:\\Photo\\2026_Temp_movie'):
        ds[:] = [d for d in ds if d not in ('FaceCrop', '최종_5단계')]
        out.update(os.path.splitext(f)[0] for f in fs if f.lower().endswith(('.jpg', '.jpeg', '.png')))
    return out
_ST = _stems()
def has_original(face):
    return re.sub(r'_[0-9a-f]{16}_face\\d+$', '', os.path.splitext(os.path.basename(face))[0]) in _ST
''')
patch('ending_sketch.py', [("    fs = [f for f in fs if not os.path.basename(f).startswith(GONE)]\n", "    fs = [f for f in fs if has_original(f)]\n")])
patch('ending5.py', [("and not os.path.basename(f).startswith(ES.GONE))", "and ES.has_original(f))")])
