import io
def sub(fn, old, new, n=1):
    raw = io.open(fn, encoding='utf-8-sig', newline='').read(); nl = '\r\n' if '\r\n' in raw else '\n'; s = raw.replace('\r\n', '\n')
    assert s.count(old) == n, (fn, old, s.count(old))
    io.open(fn, 'w', encoding='utf-8', newline=nl).write(s.replace(old, new))
R = 'render4.py'
# 필수사진은 정해진 날짜에, 나머지 사진은 v7 선택 그대로 고정
sub(R, """    _sun = [a_ for a_ in albs if not title_of(a_['name'])]
    for _i, _p in enumerate(MP[:3]): HOSTS[_sun[len(_sun) * (_i + 1) // 4]['id']] = _p
""", """    _MUSTAT = {'PHOTO': '2026-11-08', 'PHOTO': '2026-12-20'}
    for _p in MP: HOSTS[next(a_['id'] for a_ in albs if a_['at'] == _MUSTAT[os.path.basename(_p['full'])])] = _p
""")
sub(R, "for a in albs:\n    if '성탄' in a['name']", """_PF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'pick_v8.json')
PICK = json.load(open(_PF, encoding='utf-8')) if V5 else []
_want = {}
for _f in PICK: _want[os.path.basename(os.path.dirname(_f))] = _want.get(os.path.basename(os.path.dirname(_f)), 0) + 1
_PSET = set(PICK); PINNED = [p_ for p_ in P if p_['full'] in _PSET]
_MD5 = {hashlib.md5(open(p_['full'], 'rb').read()).hexdigest() for p_ in MP}      # 필수사진과 같은 파일은 다시 쓰지 않음
for p_ in P:
    if p_['album'] in {a_['id'] for a_ in albs if a_['at'] == '2026-11-08'} and hashlib.md5(open(p_['full'], 'rb').read()).hexdigest() in _MD5: used.add(p_['pid'])
for p_ in PINNED:
    used.add(p_['pid'])
    for i_ in p_['ids']: usage[i_] = usage.get(i_, 0) + 1
def picked(a):
    keep = [p_ for p_ in PINNED if p_['album'] == a['id']]
    short = _want.get(os.path.basename(os.path.dirname(keep[0]['full'])), 0) - len(keep) if keep else 0
    if short > 0:                                       # 그 사이 지워진 사진은 같은 폴더에서 채움
        add = take([a['id']], short, minh=0.03) if title_of(a['name']) else take_sun(a['id'], short)
        for p_ in add: print('대체', a['at'], os.path.basename(p_['full']), p_['full'], file=sys.stderr)
        keep += add
    return keep
for a in albs:
    if '성탄' in a['name']""")
sub(R, "    else: ps = sorted(take([a['id']], N_EV, minh=0.03) if title_of(a['name']) else take_sun(a['id'], N_SUN), key=lambda p: p['pid'])",
       "    else: ps = sorted(picked(a), key=lambda p: p['pid'])")
# 시작 화면 장면 삽입
sub(R, "SC = _SC2\n", """SC = _SC2
if V5:                                                  # 큰 행사는 검은 바탕 시작 화면(A 쾅)
    for _ti in ('겨울성경학교', '여름수련회'):
        _ix = next(i for i, x in enumerate(SC) if x['title'] == _ti)
        SC.insert(_ix, dict(date=SC[_ix]['date'], label=None, title=_ti, sub=None, layout='title', photos=[]))
""")
sub(R, "if V4: DURL['card'] = 2.1 if SKETCH else 2.6\n", "if V4: DURL['card'] = 2.1 if SKETCH else 2.6\nDURL['title'] = 3.4\n")
sub(R, "clip=30 * BEAT); EVD", "clip=30 * BEAT, title=7 * BEAT); EVD")
# 두 행사는 노란 스티커 없음, 나머지 스티커는 위로
sub(R, "        if _s['title'] != _lt: EVFIRST[_i] = _s['title']\n", "        if _s['title'] != _lt and _s['title'] not in ('겨울성경학교', '여름수련회'): EVFIRST[_i] = _s['title']\n")
sub(R, "a if u_ < 2.0 else 1.0, W / 2, H * 0.80)", "a if u_ < 2.0 else 1.0, W / 2, H * 0.76)")
# 월 카드: 얼굴 올리고 작은 제목 일찍
sub(R, "W / 2 + (j - 1) * sc(120), H * 0.80; dx, dy", "W / 2 + (j - 1) * sc(120), H * 0.775; dx, dy")
sub(R, "sa = smooth((u - 2.2) / 0.7) * a; evs", "sa = smooth((u - 1.1) / 0.4) * a; evs")
# 그리기
sub(R, "        if s['layout'] == 'mosaic': fr = mosaic_scene(fr, s, t - ts, a); continue\n", "        if s['layout'] == 'title': continue\n        if s['layout'] == 'mosaic': fr = mosaic_scene(fr, s, t - ts, a); continue\n")
sub(R, "def frame(f):\n", """import title_a as TA
def frame(f):
    t = f / FPS; k = bisect.bisect_right(T0S, t) - 1
    if 0 <= k < len(SC):
        u = t - T0S[k]
        if SC[k]['layout'] == 'title':
            fr = TA.frame(SC[k]['title'], u, SC[k]['dur'], W, H)
            if u < 0.35: fr = np.clip(fr + _frame(int(math.ceil(T0S[k] * FPS)) - 1).astype(np.float32) * (1 - smooth(u / 0.35)), 0, 255).astype(np.uint8)
            return fr
        if k > 0 and SC[k - 1]['layout'] == 'title' and u < 0.3: return (_frame(f) * smooth(u / 0.3)).astype(np.uint8)
    return _frame(f)
def _frame(f):
""")
s = io.open(R, encoding='utf-8-sig').read()
head = s[:s.index('def take(')]
for m in ('hashlib', 'json'):
    import re
    if not re.search(r'^import [^\n]*\b%s\b' % m, head, re.M): raw = io.open(R, encoding='utf-8', newline='').read(); io.open(R, 'w', encoding='utf-8', newline='').write(raw.replace('import ', 'import %s\nimport ' % m, 1))
# 음악: 이름이 박히는 순간 행사 곡 시작(그 전에 원래 곡은 0.6초에 사라짐), 끝은 3초 교차. 휘익+쾅 효과음
A = 'build_audio.py'
sub(A, "a_, b_ = [B0 + v for v in meta[key]]; t0_ = a_ - XS / 2; dur", "a_, b_ = [B0 + v for v in meta[key]]; t0_ = a_ + 0.75; dur")
sub(A, "w = np.clip((tm_ - t0_) / XS, 0, 1) * np.clip(", "w = np.clip((tm_ - a_) / 0.6, 0, 1) * np.clip(")
sub(A, "n = int(XS * SR); ramp = np.sin(np.linspace(0, 1, n) * np.pi / 2).astype(np.float32)[:, None]\n    x[:n] *= ramp; x[-n:] *= ramp[::-1]",
       "n = int(XS * SR); ramp = np.sin(np.linspace(0, 1, n) * np.pi / 2).astype(np.float32)[:, None]\n    m_ = int(0.02 * SR); x[:m_] *= np.linspace(0, 1, m_)[:, None]; x[-n:] *= ramp[::-1]")
sub(A, "for t0_, x in songs: put(t0_, x, 1.0)\n", """for t0_, x in songs: put(t0_, x, 1.0)
_g = np.random.default_rng(1); _n = int(0.6 * SR)
_wh = (np.convolve(_g.standard_normal(_n), np.ones(11) / 11, 'same') * np.linspace(0, 1, _n) ** 2.5 * 0.9).astype(np.float32)
_t = np.arange(int(1.1 * SR)) / SR
_bm = (np.sin(2 * np.pi * (45 * _t + 40 * (1 - np.exp(-12 * _t)) / 12)) * np.exp(-4 * _t) * 0.85 + _g.standard_normal(len(_t)) * np.exp(-35 * _t) * 0.35).astype(np.float32)
for t0_, x in songs: put(t0_ - 0.6, _wh, 0.55); put(t0_, _bm, 0.6)
""")
# 시작 화면 동안 우하단 교회 이름 숨김, 출력 이름 v8
M = 'meta.py'
sub(M, "import math; meta['foot_frame']", "meta['titles'] = [[s['t0'], s['t0'] + s['dur'] + 0.15] for s in SC if s['layout'] == 'title']\nimport math; meta['foot_frame']")
H_ = 'assemble.sh'
sub(H_, 'ffmpeg -y -loglevel error -i intro.mp4', """TT=$(python -X utf8 -c "import json;m=json.load(open('meta.json',encoding='utf-8'));o=1318/30-0.6;print(''.join('*not(between(t,%.3f,%.3f))'%(o+a,o+b) for a,b in m['titles']))")
ffmpeg -y -loglevel error -i intro.mp4""")
sub(H_, "enable='lt(t,$FT)'", "enable='lt(t,$FT)$TT'")
sub(H_, '5단계_v7_1080p.mp4', '5단계_v8_1080p.mp4', 2)
