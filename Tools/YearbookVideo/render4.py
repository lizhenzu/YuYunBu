# 유년부 2026 회고 — 방식 3 전체판 (폴더당 ~10장, 고정 무대 + 느린 디졸브, 떨림 없음)
#   1년이 하나의 긴 복도. 카메라가 복도를 걸어가고 사진은 멀리서 다가와 걸린다. 지나간 사진은 흐려져 왼쪽 '추억 더미'로 쌓인다.
#   하단의 얇은 52주 눈금 + 움직이는 점이 시간표. 흔들림·번쩍임 없음(모든 움직임은 pchip 이징).
#   python render3.py out_silent.mp4   (작업 폴더에서) ,  YB_SCALE=2 → 1080p
import hashlib
import json, math, os, random, subprocess, sys, datetime, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
from scipy.interpolate import PchipInterpolator

S = int(os.environ.get('YB_SCALE', '1'))
W, H, FPS = 960 * S, 540 * S, 30
DUR = float(os.environ.get('YB_SECONDS', '60')); TOTAL_F = int(DUR * FPS)
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts') + '/'
def sc(v): return int(round(v * S))
def F(name, size): return ImageFont.truetype(FONT + name, max(1, int(size * S)))
MED, BOLD, XB = 'Pretendard-Medium.otf', 'Pretendard-Bold.otf', 'Pretendard-ExtraBold.otf'
def jl(path):
    raw = open(path, 'rb').read()
    try: return json.loads(raw.decode('utf-8'))
    except UnicodeDecodeError: return json.loads(raw.decode('cp949'))

# ---------------- 자료 ----------------
P = jl('photos.json'); EMB = jl('emb_thumbs.json'); ALB = jl('albums.json'); ALBD = {a['id']: a for a in ALB}
P = [p for p in P if os.path.exists(p['full'])]      # 폴더에서 지워진 사진은 제외
for p in P: p['month'] = int(p['adate'][5:7]); p['day'] = int(p['adate'][8:10])
cents, cnt = [], []
for p in P:
    ids = []
    for f in EMB.get(p['th'], []):
        b = f['b']
        if (b[3] - b[1]) / 300 < 0.08: continue
        e = np.array(f['e'])
        if cents:
            sims = np.array(cents) @ e; k = int(sims.argmax())
            if sims[k] > 0.42:
                cents[k] = (cents[k] * cnt[k] + e); cents[k] /= np.linalg.norm(cents[k]); cnt[k] += 1; ids.append(k); continue
        cents.append(e); cnt.append(1); ids.append(len(cents) - 1)
    p['ids'] = ids; p['faces'] = [f['b'] for f in EMB.get(p['th'], [])]
def score(p):
    h = min(p['hmax'], 0.35)
    return h * 3 + min(len(p['ids']), 3) * 0.10 + math.log1p(p['sharp']) * 0.14 - (0.3 if p['hmax'] > 0.55 else 0)
used, usage = set(), {}
SHARP_MED = float(np.percentile([p['sharp'] for p in P], 60))
MOS_P = next((p_ for p_ in P if 'PHOTO' in p_['name']), None)      # 피날레 모자이크 전용 사진
if MOS_P: used.add(MOS_P['pid'])
def take(albums, n, minh=0.08, key=score):
    """앨범들에서 중복 없이 n장 (같은 사진은 영상 전체에서 1번만)"""
    pool = sorted([p for p in P if p['album'] in albums and p['pid'] not in used and ((p['hmax'] >= minh and p['ids']) or (not p['ids'] and p['sharp'] >= SHARP_MED))], key=key, reverse=True)
    out = []
    pool = [p for p in pool if not any(usage.get(i, 0) >= 14 for i in p['ids'])]
    while pool and len(out) < n:
        def val(p):
            if any(similar(q, p) for q in out): return -1e9
            if any(q['album'] == p['album'] and (abs(q['pid'] - p['pid']) <= 2 and (set(q['ids']) & set(p['ids']) or not p['ids'] or not q['ids'])) for q in out): return -1e9
            return key(p) - 0.45 * sum(min(usage.get(i, 0), 4) for i in p['ids'])      # 이미 많이 나온 사람은 감점 → 다른 사람 사진 우선
        best = max(pool, key=val)
        if val(best) <= -1e8: break
        pool.remove(best); out.append(best); used.add(best['pid'])
        for i in best['ids']: usage[i] = usage.get(i, 0) + 1
    return out


@functools.lru_cache(maxsize=None)
def tiny(pid):
    p = next(q for q in P if q['pid'] == pid); return np.array(Image.open(p['th']).convert('L').resize((12, 12), Image.BILINEAR), np.float32)
def similar(a, b): return float(np.abs(tiny(a['pid']) - tiny(b['pid'])).mean()) < 14
def take_sun(alb, n, minh=0.03):
    """주일예배: 같은 사진 금지 + 같은 인물이 반복되지 않도록 (이미 많이 나온 인물은 감점)"""
    pool = [p for p in P if p['album'] == alb and p['pid'] not in used and ((p['hmax'] >= minh and p['ids']) or (not p['ids'] and p['sharp'] >= SHARP_MED))]
    out = []
    while pool and len(out) < n:
        best = max(pool, key=lambda p: score(p) - 0.45 * sum(min(usage.get(i, 0), 4) for i in p['ids']) - (0.5 if any(abs(q['pid'] - p['pid']) <= 2 for q in out) else 0) - (4.0 if any(similar(q, p) for q in out) else 0))
        pool.remove(best); out.append(best); used.add(best['pid'])
        for i in best['ids']: usage[i] = usage.get(i, 0) + 1
    return out
# ---------------- 구성: 폴더(날짜)마다 ~10장 → 장면 4개 (duo / four / two / two ...) ----------------
FL, SCN, T0 = 0.9, 2.5, float(os.environ.get('YB_T0', '2.5'))        # 디졸브 1.2초, 한 장면 4.5초, 인트로 4.6초
def doy(d): return datetime.date.fromisoformat(d).timetuple().tm_yday
def plain(ps): return [(q, 'C') for q in ps if q]
def duo(ps):
    ps = sorted([q for q in ps if q], key=score, reverse=True)
    return [(ps[0], 'C')] + ([(ps[1], 'R')] if len(ps) > 1 else []) if ps else []
import bisect
@functools.lru_cache(maxsize=None)
def aspect(pid):
    p = next(q for q in P if q['pid'] == pid); im = Image.open(p['th']); return im.width / im.height
DURL = {'one': 2.2, 'pair': 2.7, 'three': 4.5, 'card': 1.8}
EVD = {'one': 3.0, 'pair': 3.5}
N_SUN = int(os.environ.get('YB_SUN', '1' if os.environ.get('YB_V5') else '3')); N_EV = int(os.environ.get('YB_EV', '10'))
SKETCH = bool(os.environ.get('YB_SKETCH'))      # 스케치: 3분 미만으로 휙 훑어보기
MSGD = 2.6
DURL['verse'] = 8.0
if SKETCH: FL = 0.3; DURL = {'one': 0.7, 'pair': 0.9, 'three': 2.0, 'card': 0.9, 'verse': 5.4}; EVD = {}; MSGD = 1.4
def title_of(name):
    a = name.replace('여름수련회', '여름성경학교').split('_')
    if a[0] == '주일예배': return a[1] if len(a) > 1 else None
    return a[0]
def kdate(d): d = datetime.date.fromisoformat(d); return f'{d.year}. {d.month}. {d.day}'
SC = []
albs = [a for a in sorted(ALB, key=lambda a: (a['at'], a['id'])) if a['name'] != '필수사진']
groups = {}
for a in albs:
    ti = title_of(a['name'])
    if ti: groups.setdefault(ti, []).append(a['at'])
V5 = bool(os.environ.get('YB_V5'))                      # 5단계 (4단계 위에 개선)
V4 = bool(os.environ.get('YB_V4')) or V5                # 4단계
if V5 and not SKETCH: FL = 0.6
MP = sorted([p for p in P if ALBD[p['album']]['name'] == '필수사진'], key=lambda p: p['pid'])
HOSTS = {}
if V4:                                                  # 필수사진은 따로 분리하지 않고 일반 예배 사진처럼 주일예배 장면에 섞는다
    _MUSTAT = {'PHOTO': '2026-11-08', 'PHOTO': '2026-12-20'}
    for _p in [p_ for p_ in MP if os.path.basename(p_['full']) != 'PHOTO']: HOSTS[next(a_['id'] for a_ in albs if a_['at'] == _MUSTAT[os.path.basename(_p['full'])])] = _p
    for _p in MP: used.add(_p['pid'])
_PF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'pick_v13.json')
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
    if '성탄' in a['name'] or '금요기도회' in a['name'] or a['at'].startswith('2026-06'):                              # 성탄발표회: 걸러내지 않고 사진을 모두 사용
        ps = sorted([p_ for p_ in P if p_['album'] == a['id'] and (p_['pid'] not in used or p_['full'] in _PSET)], key=lambda p_: p_['pid'])
        for p_ in ps: used.add(p_['pid'])
    else: ps = sorted(picked(a), key=lambda p: p['pid'])
    if a['id'] in HOSTS: ps = sorted(ps + [HOSTS[a['id']]], key=lambda p: p['pid'])
    if not ps: continue
    ti = title_of(a['name']); d = a['at']
    cap = f"{int(d[5:7])}월 {int(d[8:10])}일 · " + a['name'].replace('여름수련회', '여름성경학교').replace('_', ' ')
    if ti:
        g = groups[ti]; sub = kdate(g[0]) if g[0] == g[-1] else f'{kdate(g[0])} - {g[-1][5:7].lstrip("0")}. {g[-1][8:10].lstrip("0")}'
    else: sub = None
    Ls = [p for p in ps if aspect(p['pid']) >= 1.1]; Ps = [p for p in ps if aspect(p['pid']) < 1.1]; turn = 0
    maxq = ((1 if len(Ls) >= 7 else 0) + (1 if len(Ls) >= 13 else 0)) if ti else 0; nq = 0
    if a['at'] == '2026-12-20' and ti == '성탄발표회' and len(Ls) == 6: maxq = 1      # v15: 100933 을 빼도 네 장 모음은 그대로
    while Ls or Ps:      # 세로 사진은 2장씩, 가로 사진은 1장(가끔 2x2 네 장) — 번갈아
        if Ps and (turn % 2 == 1 or not Ls): grp = [Ps.pop(0)] + ([Ps.pop(0)] if Ps else [])
        elif nq < maxq and len(Ls) >= 4 and turn >= 2 and turn % 3 == 2: grp = [Ls.pop(0) for _ in range(4)]; nq += 1
        else: grp = [Ls.pop(0)]
        turn += 1; lay = 'quad' if len(grp) == 4 else ('pair' if len(grp) == 2 else 'one')
        SC.append(dict(date=d, label=cap, title=ti, sub=sub, layout=lay, photos=plain(grp), ev=bool(ti)))
if V4:                                                  # 달마다 가장 좋은 가로 사진 1장을 풀스크린으로
    for _mo in range(1, 13):
        _c = [x for x in SC if x['layout'] == 'one' and int(x['date'][5:7]) == _mo and aspect(x['photos'][0][0]['pid']) >= 1.4]
        if _c: max(_c, key=lambda x: (bool(x.get('ev')), score(x['photos'][0][0])))['layout'] = 'full'
if V5:                                                  # 5단계: 행사마다 가장 좋은 가로 사진 1장을 풀스크린 하이라이트로 크게
    for _ti in {x['title'] for x in SC if x.get('ev') and x['title']}:
        _c = [x for x in SC if x['title'] == _ti and x['layout'] == 'one' and aspect(x['photos'][0][0]['pid']) >= 1.2]
        if _c and not any(x['title'] == _ti and x['layout'] == 'full' for x in SC): max(_c, key=lambda x: score(x['photos'][0][0]))['layout'] = 'full'
CLIPDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'clipframes')
HAS_CLIP = V5 and os.path.isdir(CLIPDIR) and not os.environ.get('YB_NOCLIP')
if V4 and MOS_P and HAS_CLIP: SC.append(dict(date='2026-12-20', label='12월 20일 · 성탄발표회', title='성탄발표회', sub=None, layout='clip', photos=[], ev=True))   # 성탄 영상 하이라이트 (모자이크 바로 앞)
if V4 and MOS_P: SC.append(dict(date='2026-12-20', label=None, title=None, sub=None, layout='mosaic', photos=[(MOS_P, 'C')]))      # 피날레 모자이크 = 지정 사진
else:
    for p in MP: used.add(p['pid'])
    SC.append(dict(date='2026-12-31', label='2026 · 함께한 우리', title=None, sub=None, layout='three', photos=plain(MP[:3])))
VERSES = [
    dict(after='2026-03-01', lines=['사람들이 내게 말하기를 여호와의 집에 올라가자 할 때에', '내가 기뻐하였도다'], ref='시편 122:1', gloss='교회 가는 날은 기쁜 날이에요.'),
    dict(after='2026-08-02', lines=['하나님이 모든 것을 때에 따라 아름답게 하셨고'], ref='전도서 3:11', gloss='함께한 시간 하나하나가 선물이에요.'),
    dict(after='2026-09-27', lines=['형제가 연합하여 동거함이 어찌 그리', '선하고 아름다운고'], ref='시편 133:1', gloss='친구와 함께라서 더 좋아요.')]
for v in VERSES:
    ix = max((i for i, s_ in enumerate(SC) if s_['date'] <= v['after']), default=len(SC) - 1)
    SC.insert(ix + 1, dict(date=SC[ix]['date'], label=None, title=None, sub=None, layout='verse', photos=[], verse=v))
MSUB = {1: '새 마음으로', 2: '겨울에도 따뜻하게', 3: '다시 시작', 4: '한 걸음씩', 5: '감사의 달', 6: '함께 걷는 길', 7: '여름의 시작', 8: '뜨거운 여름', 9: '모여서 기도해요', 10: '가을 햇살 아래', 11: '감사가 열매로', 12: '기쁜 소식'}
_m = 0; _SC2 = []
for s in SC:
    mo = int(s['date'][5:7])
    if mo != _m and s['layout'] not in ('three', 'verse', 'mosaic') and not (s['title'] and int(groups.get(s['title'], [s['date']])[0][5:7]) < mo):
        _m = mo; _SC2.append(dict(date=s['date'][:8] + '01' if mo > 1 else '2026-01-01', label=None, title=None, sub=None, layout='card', photos=[], month=mo))
    _SC2.append(s)
SC = _SC2
if V5:                                                  # 큰 행사는 검은 바탕 시작 화면(A 쾅)
    for _ti, _tn in (('겨울성경학교', None), ('여름성경학교', None), ('어린이주일', None), ('금요기도회', None), ('윷놀이', None), ('감사트리', '11월 감사의 달'), ('성탄발표회', None)):
        _ix = next(i for i, x in enumerate(SC) if x['title'] == _ti)
        SC.insert(_ix, dict(date=SC[_ix]['date'], label=None, title=_ti, sub=None, layout='title', photos=[], tname=_tn or _ti, small=_ti not in ('겨울성경학교', '여름성경학교')))
DURL['full'] = 2.4 if SKETCH else 4.0; DURL['mosaic'] = 7.0 if SKETCH else 9.0
if V4: DURL['card'] = 2.1 if SKETCH else 2.6
DURL['title'] = 3.4
BEAT = 60.0 / float(os.environ.get('YB_BPM', '123.6'))
if V5: DURL.update(card=8 * BEAT, one=3 * BEAT, pair=3 * BEAT, quad=6 * BEAT, three=4 * BEAT, verse=12 * BEAT, full=6 * BEAT, mosaic=21 * BEAT, clip=30 * BEAT, title=7 * BEAT); EVD = dict(one=int(os.environ.get('YB_EV1', '3')) * BEAT, pair=int(os.environ.get('YB_EV2', '4')) * BEAT, quad=6 * BEAT)      # 5단계: 모든 장면 길이를 박자(BPM) 배수로: 주일예배 짧게, 행사 보통, 하이라이트 길게
_t = T0
for i, s in enumerate(SC):
    s['dur'] = (EVD.get(s['layout'], DURL[s['layout']]) if s.get('ev') else DURL[s['layout']])
    if i + 1 < len(SC) and SC[i + 1]['layout'] == 'card' and not V5: s['dur'] += (0.1 if SKETCH else 0.4)
    if s.get('small'): s['dur'] = 5 * BEAT
    s['t0'] = _t; _t += s['dur']
T0S = [s['t0'] for s in SC]
FUN = V5 and not os.environ.get('YB_NOFUN')           # 재미 요소: 팝-인 + 살짝 기울기 + 천천히 확대 + 행사 이름 스티커 + 색종이
EVFIRST = {}; _lt = None
for _i, _s in enumerate(SC):
    if _s['layout'] in ('one', 'pair', 'full') and _s.get('ev'):
        if _s['title'] != _lt and _s['title'] not in ('겨울성경학교', '여름성경학교', '어린이주일', '금요기도회', '윷놀이', '감사트리', '추수감사주일', '드림스쿨', '성탄발표회'): EVFIRST[_i] = _s['title']
        _lt = _s['title']
    elif _s['layout'] in ('one', 'pair', 'full'): _lt = None
TX0 = _t + FL
TAIL_T0 = TX0 - float(os.environ.get('YB_LEAD', '3.2'))      # 이때부터 상단 얼굴 줄은 마무리(ending5)가 이어받아 내려온다
MSG = [] if os.environ.get('YB_NOMSG') else ['함께여서 행복했습니다.', '우리의 이야기는 여기서 끝나지 않습니다.', '2027년, 새로운 이야기로 다시 만나요.', '시청해 주셔서 감사합니다.']
DUR = TX0 + MSGD * len(MSG) + 1.0; TOTAL_F = int(DUR * FPS)
if os.environ.get('YB_LIMIT'): TOTAL_F = int(os.environ['YB_LIMIT'])
print('장면', len(SC), '사진', sum(len(s['photos']) for s in SC), '길이(초)', round(DUR), file=sys.stderr)
BORD = max(1, S)

# ---------------- 스프라이트 (흰 테두리 사진 + 그림자, 블러 3단계) ----------------
BORD = max(1, S) if not V5 else 2 * S      # 5단계: 흰 테두리 (1080p 기준 4px)
@functools.lru_cache(maxsize=80)
def photo_img(pid, wide=False):
    p = next(q for q in P if q['pid'] == pid)
    thim = ImageOps.exif_transpose(Image.open(p['th'])).convert('RGB')
    im = ImageOps.exif_transpose(Image.open(p['full'])).convert('RGB')
    if im.height > 900 * S: im = im.resize((int(im.width * 900 * S / im.height), 900 * S), Image.LANCZOS)
    fsc = im.height / thim.height
    if p['faces']:
        fb = np.array(p['faces'], np.float32) * fsc; cx = float((fb[:, 0].min() + fb[:, 2].max()) / 2); cy = float((fb[:, 1].min() + fb[:, 3].max()) / 2)
    else: cx = im.width / 2; cy = im.height * 0.42
    ar = im.width / im.height; tgt = ((16 / 9 if (wide and ar >= 1.55) else 4 / 3) if ar >= 1.1 else 3 / 4)          # 가로 4:3(하이라이트는 16:9) / 세로 3:4
    if ar > tgt + 0.01:
        nw = int(round(im.height * tgt)); l = int(min(max(0, cx - nw / 2), im.width - nw)); im = im.crop((l, 0, l + nw, im.height))
    elif ar < tgt - 0.01:
        nh = int(round(im.width / tgt)); t_ = int(min(max(0, cy - nh * 0.45), im.height - nh)); im = im.crop((0, t_, im.width, t_ + nh))
    return im

TINT = np.array([1.03, 1.0, 0.95], np.float32)
def warm(arr):
    x = arr.astype(np.float32) / 255.0
    lum = float(x.mean()); gam = float(np.clip(math.log(0.46) / math.log(max(lum, 0.05)), 0.75, 1.35)); x = np.power(np.clip(x, 0, 1), gam)   # 노출 정규화
    ch = x.reshape(-1, 3).mean(0); gw = ch.mean() / np.maximum(ch, 1e-3); x = x * (1 + 0.6 * (np.clip(gw, 0.85, 1.18) - 1))                 # 회색세계 화이트밸런스 60%
    x = np.clip(x, 0, 1); x = x + 0.10 * (x - 0.5) * (1 - np.abs(2 * x - 1))
    g = x.mean(2, keepdims=True); x = g + (x - g) * 0.96
    return np.clip(x * TINT * 255, 0, 255).astype(np.uint8)

_SPR = {}
def sprite(pid, h, wide=False):
    """반환: 블러 레벨별 RGBA 리스트 (0=선명 ... 3=아주 흐림)"""
    k = (pid, h, wide)
    if k in _SPR: return _SPR[k]
    im = photo_img(pid, wide); w = int(h * im.width / im.height)
    ph = np.array(im.resize((w, h), Image.LANCZOS)); ph = warm(ph)
    fr = cv2.copyMakeBorder(ph, BORD, BORD, BORD, BORD, cv2.BORDER_CONSTANT, value=((255, 255, 255) if V5 else (232, 198, 122)))     # 금색 헤어라인(#E8C67A)
    fh, fw = fr.shape[:2]; pad = sc(22); rr = 0 if V5 else sc(7)
    Q = 4; mk = Image.new('L', (fw * Q, fh * Q), 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, fw * Q - 1, fh * Q - 1], radius=max(0, rr * Q), fill=255)
    mk = np.array(mk.resize((fw, fh), Image.LANCZOS)).astype(np.float32) / 255.0                       # 둥근 모서리 마스크
    sh = np.zeros((fh + 2 * pad, fw + 2 * pad), np.float32); sh[pad + sc(7):pad + sc(7) + fh, pad:pad + fw] = 0.55 * mk
    sh = cv2.GaussianBlur(sh, (0, 0), sc(9))
    rgba = np.zeros((fh + 2 * pad, fw + 2 * pad, 4), np.uint8); rgba[..., 3] = (sh * 255).astype(np.uint8)
    reg = rgba[pad:pad + fh, pad:pad + fw]; a_ = mk[..., None]
    reg[..., :3] = (fr.astype(np.float32) * a_ + reg[..., :3].astype(np.float32) * (1 - a_)).astype(np.uint8)
    reg[..., 3] = np.maximum(reg[..., 3], (mk * 255).astype(np.uint8))
    lv = [rgba]
    _SPR[k] = lv
    if len(_SPR) > 70: _SPR.pop(next(iter(_SPR)))
    return lv

def text_sprite(txt, size, fn=XB, col=(255, 255, 255)):
    f = F(fn, size); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
    bb = d0.textbbox((0, 0), txt, font=f, anchor='lm'); w, h = bb[2] - bb[0] + sc(40), bb[3] - bb[1] + sc(40)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((w // 2 + sc(3), h // 2 + sc(4)), txt, font=f, fill=(0, 0, 0, 110), anchor='mm'); d.text((w // 2, h // 2), txt, font=f, fill=col + (255,), anchor='mm')
    a = np.array(im); return [a, cv2.GaussianBlur(a, (0, 0), 2 * S), cv2.GaussianBlur(a, (0, 0), 4 * S), cv2.GaussianBlur(a, (0, 0), 7 * S)]

# ---------------- 배경 ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
top = np.array([14, 22, 38], np.float32); bot = np.array([24, 38, 62], np.float32)
BG = (top + (bot - top) * (yy / H)[..., None])
glow = np.exp(-(((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - H * 0.47) / (H * 0.5)) ** 2)) * 14
BG = np.clip(BG + glow[..., None], 0, 255)
VIG = (1 - 0.32 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2)[..., None].astype(np.float32)
BG = (BG * VIG).astype(np.uint8)

def blit(fr, card, cx, cy, alpha=1.0, dark=0.0):
    h, w = card.shape[:2]; x, y = int(cx - w / 2), int(cy - h / 2)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0.002: return
    c = card[y0 - y:y1 - y, x0 - x:x1 - x]; a = c[..., 3:4].astype(np.float32) / 255.0 * alpha
    reg = fr[y0:y1, x0:x1].astype(np.float32); src = c[..., :3].astype(np.float32) * (1 - dark)
    fr[y0:y1, x0:x1] = (reg * (1 - a) + src * a).astype(np.uint8)

HOR = 0.480; MARGIN_PHOTO = sc(36)
def build_items():
    GAPX = sc(24); res = []
    def wid(p, h, wide=False): im = photo_img(p['pid'], wide); return int(h * im.width / im.height) + 2 * BORD
    for si, s in enumerate(SC):
        ph = [q[0] for q in s['photos']]; its = []; n = len(ph); lay = s['layout']
        if lay == 'quad':                                 # 가로 사진 네 장: 2x2
            h = 0.34 * H; ws = [wid(p, h) for p in ph]
            while max(ws) * 2 + GAPX > W - 2 * MARGIN_PHOTO: h *= 0.97; ws = [wid(p, h) for p in ph]
            wm = max(ws); dyv = (h / 2 + sc(10)) / H
            for j, p in enumerate(ph): its.append(dict(cx=W / 2 + (-1 if j % 2 == 0 else 1) * (wm / 2 + GAPX / 2), dy=(-dyv if j < 2 else dyv), pid=p['pid'], h=int(h), wide=False))
            res.append(its); continue
        wide = (lay == 'full'); h = (0.72 if wide else (0.72 if n < 3 else 0.50)) * H
        ws = [wid(p, h, wide) for p in ph]
        while sum(ws) + GAPX * (n - 1) > W - 2 * MARGIN_PHOTO: h *= 0.97; ws = [wid(p, h, wide) for p in ph]
        x = (W - sum(ws) - GAPX * (n - 1)) / 2
        for p, w in zip(ph, ws): its.append(dict(cx=x + w / 2, dy=0.0, pid=p['pid'], h=int(h), wide=wide)); x += w + GAPX
        res.append(its)
    return res
ITEMS = build_items()

# ---------------- 문구 / HUD ----------------
_TL = {}
def tlayer(txt, size, fn=BOLD, col=(255, 255, 255), track=0):
    k = (txt, size, fn, col, track)
    if k not in _TL:
        f = F(fn, size); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
        wd = [d0.textlength(c, font=f) for c in txt]; w = int(sum(wd) + track * S * (len(txt) - 1)) + sc(24); h = int(size * S * 1.6)
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = sc(12)
        for c, cw in zip(txt, wd):
            d.text((x + 1.5 * S, h / 2 + 2 * S), c, font=f, fill=(0, 0, 0, 120), anchor='lm'); d.text((x, h / 2), c, font=f, fill=col + (255,), anchor='lm'); x += cw + track * S
        _TL[k] = np.array(im)
    return _TL[k]

MARGIN = sc(64); LINE_Y = H - sc(44)
BAR_X0, BAR_X1 = MARGIN, W - sc(113)     # 오른쪽에 교회 이름(두 줄) 자리
C_TEXT2 = (159, 176, 201); C_NOW = (255, 211, 107); C_EV = (255, 138, 91)
def day_x(d): return BAR_X0 + (BAR_X1 - BAR_X0) * (d - 1) / 365.0
EVENTS = [('2026-02-27', '겨울성경학교', 0), ('2026-05-03', '어린이주일', 0), ('2026-07-31', '여름성경학교', 0), ('2026-09-04', '금요기도회', 1), ('2026-09-27', '윷놀이', 0),
          ('2026-11-08', '감사트리', 0), ('2026-11-15', '추수감사', 1), ('2026-11-21', '드림스쿨', 2), ('2026-12-20', '성탄발표회', 0)]
MON_START = [datetime.date(2026, m, 1).timetuple().tm_yday for m in range(1, 13)] + [366]
def hud_static():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.line([BAR_X0, LINE_Y, BAR_X1, LINE_Y], fill=(255, 255, 255, 50), width=max(1, S))             # 트랙
    for wk in range(53):                                                                                # 주 눈금(작게)
        x = BAR_X0 + (BAR_X1 - BAR_X0) * wk / 52.0
        d.line([x, LINE_Y - sc(2), x, LINE_Y + sc(2)], fill=(159, 176, 201, 90), width=max(1, S))
    for m in range(12):                                                                                 # 월 경계 눈금(크게) + 월 이름(구간 중앙)
        x0, x1 = day_x(MON_START[m]), day_x(MON_START[m + 1])
        d.line([x0, LINE_Y - sc(5), x0, LINE_Y + sc(5)], fill=(200, 212, 230, 190), width=max(1, int(1.5 * S)))
        d.text(((x0 + x1) / 2, LINE_Y + sc(13)), f'{m + 1}월', font=F(MED, 13), fill=C_TEXT2 + (235,), anchor='mm')
    return np.array(im)
HUD0 = hud_static()
def layer_over(fr, layer, alpha=1.0):
    a = layer[..., 3:4].astype(np.float32) / 255.0 * alpha
    return (fr * (1 - a) + layer[..., :3] * a).astype(np.uint8)
def put_at(fr, lay, cx, cy, alpha=1.0): blit(fr, lay, cx, cy, alpha)
def put_left(fr, lay, x, cy, alpha=1.0): blit(fr, lay, x - sc(12) + lay.shape[1] / 2, cy, alpha)
BAND = np.clip(np.linspace(0, 1, sc(70))[:, None, None] ** 1.3 * 0.62, 0, 1).astype(np.float32)
def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


_PL = {}
def pill(lines):
    k = tuple(lines)
    if k not in _PL:
        arrs = [tlayer(*l) for l in lines]; w = max(a.shape[1] for a in arrs) + sc(10); h = sum(a.shape[0] for a in arrs) - sc(4)
        bg = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(bg).rounded_rectangle([0, 0, w - 1, h - 1], radius=sc(10), fill=(8, 14, 26, 150))
        y = sc(-2)
        for a in arrs:
            bg.alpha_composite(Image.fromarray(a), ((w - a.shape[1]) // 2, max(0, y))) if y >= 0 else bg.alpha_composite(Image.fromarray(a).crop((0, -y, a.shape[1], a.shape[0])), ((w - a.shape[1]) // 2, 0)); y += a.shape[0] - sc(2)
        _PL[k] = np.array(bg)
    return _PL[k]

def hud(fr, d, alpha=1.0, dot_a=1.0, dot_r=1.0, label_a=1.0):
    base = fr; fr = fr.copy()
    h = BAND.shape[0]; fr[H - h:] = (fr[H - h:] * (1 - BAND) + np.array([8, 14, 26], np.float32) * BAND).astype(np.uint8)
    fr = layer_over(fr, HUD0, 1.0); px = day_x(d); SH = 4; Q = 1 << SH
    cur_m = max(m for m in range(12) if MON_START[m] <= d) + 1
    cv2.line(fr, (int(BAR_X0 * Q), LINE_Y * Q), (int(px * Q), LINE_Y * Q), C_NOW, max(2, 2 * S), cv2.LINE_AA, SH)
    _nr = min(EVENTS, key=lambda ev: (abs(d - doy(ev[0])), -doy(ev[0])))[0]
    for ds, nm, lvl in EVENTS:
        e = doy(ds); x = int(day_x(e)); near = abs(d - e) <= 6; vis_ = smooth((abs(d - e) - 1.5) / 5.0); r = sc(6.5 if near else 4.5) * vis_; y = LINE_Y - sc(10)
        if r >= 0.6 and ds not in ('2026-11-08', '2026-11-21'):   # 11월 3개는 고리 1개로 / 행사 표시: 타임라인 선 위 주황 고리
            rr_ = int(sc(5.8) * min(1.2, r / sc(4.5)) * Q); c_ = (int(day_x(e) * Q), LINE_Y * Q)
            cv2.circle(fr, c_, rr_, (16, 24, 40), -1, cv2.LINE_AA, SH); cv2.circle(fr, c_, rr_, C_EV, max(2, int(sc(2.2))), cv2.LINE_AA, SH)
        if ds == _nr and abs(d - e) <= 12: put_at(fr, tlayer(nm, 14, BOLD, C_EV), x, LINE_Y - sc(24), (1.0 - smooth((abs(d - e) - 8) / 4.0)) * label_a)
    if dot_a > 0.003:
        ov = fr.copy(); cv2.circle(ov, (int(px * Q), LINE_Y * Q), int(sc(20 * dot_r) * Q), C_NOW, -1, cv2.LINE_AA, SH); fr = cv2.addWeighted(ov, 0.10 * dot_a, fr, 1 - 0.10 * dot_a, 0)
        ov = fr.copy(); cv2.circle(ov, (int(px * Q), LINE_Y * Q), int(sc(13 * dot_r) * Q), C_NOW, max(1, S), cv2.LINE_AA, SH); fr = cv2.addWeighted(ov, 0.5 * dot_a, fr, 1 - 0.5 * dot_a, 0)
        ov = fr.copy(); cv2.circle(ov, (int(px * Q), LINE_Y * Q), int(sc(7.5 * dot_r) * Q), (255, 240, 205), -1, cv2.LINE_AA, SH); fr = cv2.addWeighted(ov, dot_a, fr, 1 - dot_a, 0)
    put_at(fr, tlayer(f'{cur_m}월', 13, XB, (255, 255, 255)), (day_x(MON_START[cur_m - 1]) + day_x(MON_START[cur_m])) / 2, LINE_Y + sc(13), 1.0)
    return fr if alpha >= 0.999 else cv2.addWeighted(fr, alpha, base, 1 - alpha, 0)

# 행사 표식: 폴더 그룹(행사)의 첫 날짜
EVENTS = []; _px = -999; _lv = 0
for ti, g in sorted(groups.items(), key=lambda kv: kv[1][0]):
    x = day_x(doy(g[0]))
    _lv = (_lv + 1) % 3 if x - _px < sc(62) else 0; _px = x
    EVENTS.append((g[0], ti, _lv))
_dk = sorted({(s['t0'] + s['dur'] / 2, doy(s['date'])) for s in SC}); _tt, _dd = [], []
for a_, b_ in _dk:
    if _tt and a_ <= _tt[-1]: continue
    _tt.append(a_); _dd.append(max(b_, _dd[-1] if _dd else 0))
DOYT = PchipInterpolator([0.0] + _tt + [TX0], [1] + _dd + [min(365, _dd[-1] + 8)])

NOTITLE = bool(os.environ.get('YB_NOTITLE'))
@functools.lru_cache(maxsize=4)
def backdrop(k):
    im = photo_img(ITEMS[k][0]['pid']); ar = im.width / im.height; tw, th = W // 4, H // 4
    if ar > tw / th: nw = int(im.height * tw / th); l = (im.width - nw) // 2; im = im.crop((l, 0, l + nw, im.height))
    else: nh = int(im.width * th / tw); t0 = (im.height - nh) // 2; im = im.crop((0, t0, im.width, t0 + nh))
    sm = cv2.GaussianBlur(np.array(im.resize((tw, th), Image.BILINEAR)), (0, 0), 7); big = cv2.resize(sm, (W, H), interpolation=cv2.INTER_CUBIC)
    return np.clip(big.astype(np.float32) * 0.40 * np.array([1.0, 1.0, 1.04], np.float32) + BG.astype(np.float32) * 0.28, 0, 255).astype(np.uint8)
@functools.lru_cache(maxsize=3)
def full_img(pid):
    p = next(q for q in P if q['pid'] == pid)
    thim = ImageOps.exif_transpose(Image.open(p['th'])).convert('RGB'); im = ImageOps.exif_transpose(Image.open(p['full'])).convert('RGB')
    if im.height > 1200 * S: im = im.resize((int(im.width * 1200 * S / im.height), 1200 * S), Image.LANCZOS)
    fsc = im.height / thim.height
    if p['faces']: fb = np.array(p['faces'], np.float32) * fsc; cy = float((fb[:, 1].min() + fb[:, 3].max()) / 2); cx = float((fb[:, 0].min() + fb[:, 2].max()) / 2)
    else: cx, cy = im.width / 2, im.height * 0.42
    tg = W / H; ar = im.width / im.height
    if ar > tg: nw = int(im.height * tg); l = int(min(max(0, cx - nw / 2), im.width - nw)); im = im.crop((l, 0, l + nw, im.height))
    else: nh = int(im.width / tg); t_ = int(min(max(0, cy - nh * 0.45), im.height - nh)); im = im.crop((0, t_, im.width, t_ + nh))
    arr = warm(np.array(im.resize((W, H), Image.LANCZOS))).astype(np.float32)
    g = np.ones((H, 1, 1), np.float32); h1 = sc(80); g[H - h1:] = 1 - 0.55 * np.linspace(0, 1, h1, dtype=np.float32)[:, None, None] ** 1.3; g[:sc(60)] = 1 - 0.35 * np.linspace(1, 0, sc(60), dtype=np.float32)[:, None, None]
    return np.clip(arr * g, 0, 255).astype(np.uint8)
_RR = (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
SEAS_M = np.clip(0.25 + 0.9 * _RR, 0, 1.2)[..., None].astype(np.float32)
SEAS = [(1, (0, 8, 22)), (45, (0, 10, 26)), (100, (6, 24, 10)), (150, (4, 20, 18)), (190, (0, 18, 26)), (230, (14, 18, 8)), (275, (30, 14, 0)), (320, (28, 8, 0)), (352, (26, 6, 6)), (366, (22, 6, 8))]
def season_tint(fr, d):
    c = np.array([np.interp(d, [a for a, _ in SEAS], [b[i] for _, b in SEAS]) for i in range(3)], np.float32)
    lum = fr.astype(np.float32).mean(2, keepdims=True); w = np.clip(1 - lum / 110.0, 0, 1) * SEAS_M
    return np.clip(fr.astype(np.float32) + c * w * 1.4, 0, 255).astype(np.uint8)

# ---- 점이 모은 친구들: 월 카드마다 3명이 점에서 나와 상단 가운데 줄에 쌓인다 ----
FACE_AV = None; FACE_T = {}
if V4:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ending_sketch as ES
    FACE_R = sc(13); FACE_AV = [ES.avatar(f_, FACE_R) for f_ in ES.pick_faces(r'D:\Photo\2026_Temp_movie\FaceCrop', 36)]
    FPITCH, FGAP = sc(15), sc(8); FX0 = W / 2 - (36 * FPITCH + 11 * FGAP) / 2
    for s_ in SC:
        if s_['layout'] == 'card':
            for j in range(3): FACE_T[(s_['month'] - 1) * 3 + j] = s_['t0'] + 0.9 + 0.12 * j
    FBIG = [ES.avatar(f_, sc(38)) for f_ in ES.pick_faces(r'D:\Photo\2026_Temp_movie\FaceCrop', 36)] if V5 else None
    FSLOT = [(FX0 + i * FPITCH + (i // 3) * FGAP + FPITCH / 2, sc(28)) for i in range(36)]
    _FSM = {}
def blit_sub(fr, card, cx, cy, alpha=1.0):
    h, w = card.shape[:2]; xt, yt = cx - w / 2.0, cy - h / 2.0; ix, iy = int(math.floor(xt)), int(math.floor(yt)); fx, fy = xt - ix, yt - iy
    big = cv2.copyMakeBorder(card, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0)); M = np.float32([[1, 0, fx], [0, 1, fy]])
    big = cv2.warpAffine(big, M, (w + 4, h + 4), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)); blit(fr, big, ix - 2 + (w + 4) / 2.0 + 0.001, iy - 2 + (h + 4) / 2.0 + 0.001, alpha)
def faces_layer5(fr, t, hf):
    if hf <= 0.003: return fr
    for i in range(36):
        mo, j = i // 3, i % 3; t0 = next(s_['t0'] for s_ in SC if s_['layout'] == 'card' and s_['month'] == mo + 1)
        tb = t0 + 1.6 + 0.3 * j; tf = t0 + 3.5; dxb, dyb = W / 2 + (j - 1) * sc(120), H * 0.775; dx, dy = FSLOT[i]
        if t < tb: continue
        if t < tf:
            a_ = smooth((t - tb) / 0.6); sp = FBIG[i]; blit_sub(fr, sp, dxb, dyb, hf * a_)
            cv2.circle(fr, (int(dxb), int(dyb)), sc(38), C_NOW, max(1, S), cv2.LINE_AA); continue
        u = (t - tf) / 1.1
        if u >= 1.0:
            if i not in _FSM: d = int(sc(15)); _FSM[i] = cv2.resize(FBIG[i], (d, d), interpolation=cv2.INTER_AREA)
            blit(fr, _FSM[i], dx, dy, hf); cv2.circle(fr, (int(dx), int(dy)), sc(8), C_NOW, max(1, S), cv2.LINE_AA) if hf > 0.5 else None; continue
        e = smooth(u); cx_, cy_ = (dxb + dx) / 2, H * 0.45
        px = (1 - e) ** 2 * dxb + 2 * (1 - e) * e * cx_ + e * e * dx; py = (1 - e) ** 2 * dyb + 2 * (1 - e) * e * cy_ + e * e * dy
        d = max(4, int(round(2 * sc(38) * (1 - 0.8 * e)))); sp = cv2.resize(FBIG[i], (d, d), interpolation=cv2.INTER_AREA); blit_sub(fr, sp, px, py, hf)
    return fr
def faces_layer(fr, t, hf):
    if V5: return faces_layer5(fr, t, hf)
    if hf <= 0.003: return fr
    for i in range(36):
        ts = FACE_T.get(i)
        if ts is None or t < ts: continue
        u = (t - ts) / 0.75; dx, dy = FSLOT[i]
        if u >= 1.0:
            if i not in _FSM: d = int(sc(15)); _FSM[i] = cv2.resize(FACE_AV[i], (d, d), interpolation=cv2.INTER_AREA)
            blit(fr, _FSM[i], dx, dy, hf); cv2.circle(fr, (int(dx), int(dy)), sc(8), C_NOW, max(1, S), cv2.LINE_AA) if hf > 0.5 else None; continue
        e = smooth(u); ox = day_x(float(DOYT(min(max(ts, 0.0), TX0)))); oy = LINE_Y; cx_, cy_ = (ox + dx) / 2 + (dx - ox) * 0.15, H * 0.42
        px = (1 - e) ** 2 * ox + 2 * (1 - e) * e * cx_ + e * e * dx; py = (1 - e) ** 2 * oy + 2 * (1 - e) * e * cy_ + e * e * dy
        r = FACE_R * (1 - 0.42 * e) * min(1.0, 0.35 + u * 8); d = max(4, int(round(2 * r))); sp = cv2.resize(FACE_AV[i], (d, d), interpolation=cv2.INTER_AREA)
        fr = guide_dot(fr, px, py, sc(3.2), 0.7 * (1 - e), 1.0) if e < 0.9 else fr
        blit_sub(fr, sp, px, py, hf * smooth(u * 6))
    return fr

# ---- 피날레 모자이크: 한 해의 사진 조각이 모여 마지막 장면을 이룬다 ----
MOS = None; MTGT = None
def mosaic_target(pid):
    """가로로 아주 긴 사진도 잘리지 않게: 가로를 화면 폭에 맞추고 위아래는 같은 사진을 흐리게 늘려 채운다"""
    p = next(q for q in P if q['pid'] == pid); im = ImageOps.exif_transpose(Image.open(p['full'])).convert('RGB')
    sw = W / im.width; nh = int(round(im.height * sw))
    if nh >= H: return full_img(pid).copy()
    fg = np.array(im.resize((W, nh), Image.LANCZOS)); bgm = cv2.GaussianBlur(np.array(im.resize((W, H), Image.BILINEAR)), (0, 0), 24 * S).astype(np.float32) * 0.55
    y0 = (H - nh) // 2; out = bgm.copy(); out[y0:y0 + nh] = fg
    for k in range(sc(14)): a_ = (k + 1) / (sc(14) + 1); out[y0 + k] = bgm[y0 + k] * (1 - a_) + fg[k] * a_; out[y0 + nh - 1 - k] = bgm[y0 + nh - 1 - k] * (1 - a_) + fg[nh - 1 - k] * a_
    return warm(np.clip(out, 0, 255).astype(np.uint8))
def mosaic_build(s):
    global MOS, MTGT
    from scipy.spatial import cKDTree
    MTGT = mosaic_target(s['photos'][0][0]['pid'])
    TP = sc(15); cols, rows = W // TP, H // TP; pool, means = [], []
    for p in P:
        if os.path.basename(p['full']) == 'PHOTO': continue      # v16: 뺀 사진은 모자이크 조각에도 안 씀
        try: im = ImageOps.exif_transpose(Image.open(p['th'])).convert('RGB')
        except Exception: continue
        m_ = min(im.size); l_, t_ = (im.width - m_) // 2, (im.height - m_) // 2; t = np.array(im.crop((l_, t_, l_ + m_, t_ + m_)).resize((TP, TP), Image.BILINEAR)); pool.append(t); means.append(t.reshape(-1, 3).mean(0))
    means = np.array(means); tree = cKDTree(means); cell = cv2.resize(MTGT, (cols, rows), interpolation=cv2.INTER_AREA).astype(np.float32)
    _, nn = tree.query(cell.reshape(-1, 3), k=6); rs = np.random.RandomState(9); out = np.zeros((rows, cols, TP, TP, 3), np.uint8); prev = {}
    for r_ in range(rows):
        for c_ in range(cols):
            cand = [j for j in nn[r_ * cols + c_] if j != prev.get((r_ - 1, c_)) and j != prev.get((r_, c_ - 1))] or list(nn[r_ * cols + c_]); j = cand[rs.randint(len(cand))]; prev[(r_, c_)] = j
            out[r_, c_] = np.clip(pool[j].astype(np.float32) * 0.68 + cell[r_, c_] * 0.32, 0, 255)
    MOS = out.transpose(0, 2, 1, 3, 4).reshape(rows * TP, cols * TP, 3)
    MOS = cv2.resize(MOS, (W, H), interpolation=cv2.INTER_AREA) if MOS.shape[:2] != (H, W) else MOS
    MOS = MOS.astype(np.float32); MOS[::TP, :] *= 0.6; MOS[:, ::TP] *= 0.6; MOS = MOS.astype(np.uint8)
def mosaic_scene(fr, s, u, a):
    if MOS is None: mosaic_build(s)
    z = 1 + 2.4 * (1 - smooth(u / 4.5)); rv = smooth((u - 3.4) / 1.9); b = 0.30 + 0.70 * rv
    src = (MOS.astype(np.float32) * (1 - b) + MTGT.astype(np.float32) * b).astype(np.uint8)
    img = cv2.warpAffine(src, np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR) if z > 1.0005 else src
    return cv2.addWeighted(fr, 1 - a, img, a, 0)
def guide_dot(fr, x, y, r, a, g=1.0):
    if a <= 0.003: return fr
    Q = 16
    for rr, aa in ((r * 3.4, 0.10), (r * 2.3, 0.16), (r * 1.55, 0.28)):
        ov = fr.copy(); cv2.circle(ov, (int(x * Q), int(y * Q)), max(1, int(rr * Q)), C_NOW, -1, cv2.LINE_AA, 4); fr = cv2.addWeighted(ov, aa * a * g, fr, 1 - aa * a * g, 0)
    ov = fr.copy(); cv2.circle(ov, (int(x * Q), int(y * Q)), max(1, int(r * Q)), (255, 244, 214), -1, cv2.LINE_AA, 4)
    return cv2.addWeighted(ov, a, fr, 1 - a, 0)
def verse_scene(fr, s, u, a, d_hud):
    """빈 화면: HUD의 점이 올라와 명구를 한 글자씩 쓰고 다시 시간표로 돌아간다. 반환: (frame, HUD점 숨김 정도)"""
    v = s['verse']; lines = v['lines']; n = len(lines); T = s['dur']; pad = sc(12)
    lays = [tlayer(l, 28, BOLD, (255, 255, 255), 1) for l in lines]
    tin, tback, gl = 0.55, 0.55, 0.5
    avail = max(1.0, T - tin - tback - gl - 1.0 - 0.25 * (n - 1)); wt = [0.5 + 0.05 * len(l) for l in lines]; k = min(1.0, avail / sum(wt)); wt = [w * k for w in wt]
    st, en, tt = [], [], tin
    for w in wt: st.append(tt); en.append(tt + w); tt += w + 0.25
    cy = [H * 0.43 + (i - (n - 1) / 2) * sc(48) for i in range(n)]
    hx, hy = day_x(d_hud), LINE_Y
    def line_pos(i, f): w = lays[i].shape[1]; return W / 2 - w / 2 + pad + f * (w - 2 * pad), cy[i] + math.sin(u * 8) * 1.5 * S
    for i in range(n):
        f = min(1.0, max(0.0, (u - st[i]) / (en[i] - st[i])))
        if f <= 0: continue
        w = lays[i].shape[1]; xr = pad + f * (w - 2 * pad); m = np.clip((xr - np.arange(w, dtype=np.float32)) / sc(26), 0, 1) if f < 1 else np.ones(w, np.float32)
        lay = lays[i].copy(); lay[..., 3] = (lay[..., 3] * m[None, :]).astype(np.uint8); blit(fr, lay, W / 2, cy[i], a)
    ge = en[-1]; ga = a * smooth((u - ge) / gl)
    if ga > 0.003:
        put_at(fr, tlayer(v['gloss'], 21, BOLD, (255, 214, 140), 1), W / 2, cy[-1] + sc(62), ga); put_at(fr, tlayer(v['ref'], 14, MED, C_TEXT2, 3), W / 2, cy[-1] + sc(96), ga * 0.9)
    # 점의 위치
    if u < tin:
        e = smooth(u / tin); x1, y1 = line_pos(0, 0.0); cx_, cy_ = (hx + x1) / 2, H * 0.50
        px = (1 - e) ** 2 * hx + 2 * (1 - e) * e * cx_ + e * e * x1; py = (1 - e) ** 2 * hy + 2 * (1 - e) * e * cy_ + e * e * y1
    elif u < en[-1] + 0.01:
        px = py = None
        for i in range(n):
            if st[i] <= u <= en[i]: px, py = line_pos(i, (u - st[i]) / (en[i] - st[i])); break
            if i + 1 < n and en[i] < u < st[i + 1]:
                e = smooth((u - en[i]) / (st[i + 1] - en[i])); ax, ay = line_pos(i, 1.0); bx, by = line_pos(i + 1, 0.0); px, py = ax + (bx - ax) * e, ay + (by - ay) * e; break
        if px is None: px, py = line_pos(n - 1, 1.0)
    else:
        px, py = line_pos(n - 1, 1.0); py -= 5 * S * math.sin((u - en[-1]) * 2.2)
    if u > T - tback:
        e = smooth((u - (T - tback)) / tback); cx_, cy_ = (px + hx) / 2, H * 0.52; px, py = (1 - e) ** 2 * px + 2 * (1 - e) * e * cx_ + e * e * hx, (1 - e) ** 2 * py + 2 * (1 - e) * e * cy_ + e * e * hy
    fr = guide_dot(fr, px, py, 7 * S, 1.0, 1.1)
    hide = smooth(u / 0.15) * (1 - smooth((u - (T - 0.1)) / 0.1))
    return fr, hide
def month_card(fr, s, a):
    mo = s['month']; put_at(fr, tlayer(f'{mo}월', 130, XB, C_NOW, 4), W / 2, H * 0.40, a)
    evs = [nm for ds, nm, l in EVENTS if int(ds[5:7]) == mo]
    cv2.line(fr, (int(W / 2 - sc(60)), int(H * 0.40 + sc(86))), (int(W / 2 + sc(60)), int(H * 0.40 + sc(86))), (170, 150, 100), max(1, S), cv2.LINE_AA)
    put_at(fr, tlayer(MSUB[mo], 24, BOLD, (255, 255, 255), 2), W / 2, H * 0.40 + sc(120), a)
    if evs: put_at(fr, tlayer('  ·  '.join(evs), 17, BOLD, C_EV, 1), W / 2, H * 0.40 + sc(158), a)
    return fr
_MC = {}
def _mc_setup(mo):
    if mo in _MC: return _MC[mo]
    lay = tlayer(f'{mo}월', 130, XB, C_NOW, 4); h, w = lay.shape[:2]; x0, y0 = int(W / 2 - w / 2), int(H * 0.40 - h / 2); mk = np.zeros((H, W), np.uint8)
    mk[max(0, y0):min(H, y0 + h), max(0, x0):min(W, x0 + w)] = lay[max(0, -y0):h - max(0, y0 + h - H), max(0, -x0):w - max(0, x0 + w - W), 3]
    ys, xs = np.nonzero(mk > 60); rs = np.random.RandomState(mo * 7); n = min(9000, len(xs)); j = rs.choice(len(xs), n, replace=False); tx, ty = xs[j].astype(np.float32), ys[j].astype(np.float32)
    R_ = rs.rand(n).astype(np.float32); N_ = rs.randn(n).astype(np.float32)
    if mo == 1: sx, sy, col, amp = tx + N_ * 70, ty - 220 - R_ * 300, (235, 245, 255), 14                       # 눈이 내려 모인다
    elif mo == 2: sx, sy, col, amp = -40 - R_ * 320, ty + rs.randn(n).astype(np.float32) * 30, (190, 225, 255), 22   # 찬 바람이 왼쪽에서 쓸고 간다
    elif mo == 3: a_ = rs.rand(n).astype(np.float32) * 6.283; r_ = 260 + R_ * 220; sx, sy, col, amp = W / 2 + np.cos(a_) * r_ * 1.4, H * 0.4 + np.sin(a_) * r_ * 0.8, (255, 195, 210), 30   # 꽃잎이 돌며 모인다
    elif mo == 4: sx, sy, col, amp = tx + N_ * 6, ty - 320 - R_ * 380, (165, 210, 255), 2                        # 봄비가 곧게 내린다
    elif mo == 5: sx, sy, col, amp = tx + N_ * 30, ty + 220 + R_ * 260, (200, 255, 170), 16                      # 새싹이 아래에서 피어오른다
    elif mo == 6: sx, sy, col, amp = W + 40 + R_ * 320, ty + rs.randn(n).astype(np.float32) * 30, (190, 255, 200), 22   # 초여름 바람이 오른쪽에서
    elif mo == 7: a_ = rs.rand(n).astype(np.float32) * 6.283; r_ = 340 + R_ * 120; sx, sy, col, amp = W / 2 + np.cos(a_) * r_ * 1.5, H * 0.4 + np.sin(a_) * r_, (255, 228, 140), 6   # 햇살이 사방에서 모인다
    elif mo == 8: sx, sy, col, amp = -40 - R_ * 380, ty + rs.randn(n).astype(np.float32) * 20, (150, 230, 255), 55   # 물결이 밀려온다
    elif mo == 9: sx, sy, col, amp = tx + 260 + R_ * 300, ty - 240 - R_ * 220, (255, 175, 80), 26                # 가을 잎이 비스듬히
    elif mo == 10: sd = rs.rand(n) < 0.5; sx, sy, col, amp = np.where(sd, -40 - R_ * 200, W + 40 + R_ * 200).astype(np.float32), ty + N_ * 60, (255, 140, 60), 30   # 양쪽에서 모인다
    elif mo == 11: sx, sy, col, amp = tx + N_ * 140, ty - 260 - R_ * 300, (215, 110, 55), 34                     # 낙엽이 흔들리며 내려온다
    else: sx, sy, col, amp = W / 2 + N_ * 90, H * 0.4 + rs.randn(n).astype(np.float32) * 50, (255, 235, 170), 40     # 별빛이 가운데서 퍼졌다 모인다
    _MC[mo] = dict(tx=tx, ty=ty, sx=sx.astype(np.float32), sy=sy.astype(np.float32), col=np.array(col, np.float32), amp=amp, dl=(rs.rand(n) * 0.45).astype(np.float32), ph=(rs.rand(n) * 6.28).astype(np.float32), mo=mo); return _MC[mo]
def month_card4(fr, s, a, u):
    mo = s['month']; g = _mc_setup(mo); e = smooth_arr((u - g['dl']) / 0.9); mv = e > 0
    ca = smooth((u - 1.0) / 0.45)
    if mv.any():
        em = e[mv]; sw = np.sin(np.pi * em); ph = g['ph'][mv]
        x = g['sx'][mv] + (g['tx'][mv] - g['sx'][mv]) * em + g['amp'] * sw * np.sin(ph + 4 * em); y = g['sy'][mv] + (g['ty'][mv] - g['sy'][mv]) * em + g['amp'] * sw * np.cos(ph + 3 * em)
        if mo == 8: y = y + 35 * np.sin(0.02 * x + 6 * em) * (1 - em)
        k = em[:, None]; col = g['col'] * (1 - k) + np.array([255, 226, 160], np.float32) * k
        A, C = ES.bsplat(x, y, np.full(len(x), 0.9 * a * (1 - ca), np.float32), col.astype(np.float32)); A = np.clip(A, 0, 1); fr = np.clip(fr.astype(np.float32) * (1 - A[..., None]) + C, 0, 255).astype(np.uint8)
    if ca > 0.003: put_at(fr, tlayer(f'{mo}월', 130, XB, C_NOW, 4), W / 2, H * 0.40, a * ca)
    sa = smooth((u - 1.2) / 0.4) * a; evs = [nm for ds, nm, l in EVENTS if int(ds[5:7]) == mo]
    if sa > 0.003:
        ov = fr.copy(); cv2.line(ov, (int(W / 2 - sc(60)), int(H * 0.40 + sc(86))), (int(W / 2 + sc(60)), int(H * 0.40 + sc(86))), (170, 150, 100), max(1, S), cv2.LINE_AA); fr = cv2.addWeighted(ov, sa, fr, 1 - sa, 0)
        put_at(fr, tlayer(MSUB[mo], 24, BOLD, (255, 255, 255), 2), W / 2, H * 0.40 + sc(120), sa)
        if evs: put_at(fr, tlayer('  ·  '.join(evs), 17, BOLD, C_EV, 1), W / 2, H * 0.40 + sc(158), sa)
    return fr
_MC5 = {}
MCOL5 = {1: (235, 245, 255), 2: (190, 225, 255), 3: (255, 195, 210), 4: (165, 210, 255), 5: (200, 255, 170), 6: (190, 255, 200), 7: (255, 228, 140), 8: (150, 230, 255), 9: (255, 175, 80), 10: (255, 140, 60), 11: (215, 110, 55), 12: (255, 235, 170)}
_ML5 = {}
def month_card5(fr, s, a, u):                      # 부드러운 번짐: 흐릿한 빛에서 천천히 또렷한 글자로 (입자 없음)
    mo = s['month']; a = a * (1 - smooth((u - 3.0) / 0.45))
    if mo not in _ML5:
        lay = tlayer(f'{mo}월', 130, XB, C_NOW, 4); pd = 70 * S; lay = cv2.copyMakeBorder(lay, pd, pd, pd, pd, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
        gl = lay.copy(); gl[..., :3] = np.array(MCOL5[mo], np.uint8)[::-1] if False else np.array(MCOL5[mo], np.uint8); _ML5[mo] = (lay, gl)
    lay, gl = _ML5[mo]; k = smooth((u - 0.2) / 1.9)
    ga = smooth(u / 0.9) * (1 - 0.6 * k) * a * 0.5                                    # 계절 색 빛(약하게)
    if ga > 0.003: put_at(fr, cv2.GaussianBlur(gl, (0, 0), 22 * S), W / 2, H * 0.40, min(1.0, ga * 3.0))
    sg = (1 - k) * 16 * S
    ly = cv2.GaussianBlur(lay, (0, 0), sg) if sg > 0.6 else lay
    put_at(fr, ly, W / 2, H * 0.40, a * smooth(u / 0.9) * (0.35 + 0.65 * k))
    sa = smooth((u - 1.1) / 0.4) * a; evs = [nm for ds, nm, l in EVENTS if int(ds[5:7]) == mo]
    if sa > 0.003:
        ov = fr.copy(); cv2.line(ov, (int(W / 2 - sc(60) * sa), int(H * 0.40 + sc(86))), (int(W / 2 + sc(60) * sa), int(H * 0.40 + sc(86))), (170, 150, 100), max(1, S), cv2.LINE_AA); fr = cv2.addWeighted(ov, sa, fr, 1 - sa, 0)
        put_at(fr, tlayer(MSUB[mo], 24, BOLD, (255, 255, 255), 2), W / 2, H * 0.40 + sc(120), sa)
        if evs: put_at(fr, tlayer('  ·  '.join(evs), 17, BOLD, C_EV, 1), W / 2, H * 0.40 + sc(148), sa)
    return fr
def back_out(x, k=1.9): x = min(1.0, max(0.0, x)); y = x - 1; return 1 + (k + 1) * y ** 3 + k * y ** 2
def blit_xf(fr, card, cx, cy, alpha, scale, ang):
    h, w = card.shape[:2]; d = int(math.hypot(w, h) * max(scale, 1.0)) + 4; M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), ang, scale); M[0, 2] += (d - w) / 2.0; M[1, 2] += (d - h) / 2.0
    big = cv2.warpAffine(card, M, (d, d), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)); blit(fr, big, cx, cy, alpha)
CONF = (np.array([[255, 214, 90], [255, 140, 120], [130, 220, 255], [170, 255, 170], [255, 255, 255], [255, 180, 230]], np.float32))
def confetti(fr, u, a, cx, cy, seed, T=1.6):
    if u < 0 or u > T: return fr
    rs = np.random.RandomState(seed); n = 46; ov = fr.copy(); fade = 1 - smooth((u - T * 0.55) / (T * 0.45))
    for i in range(n):
        ang = rs.rand() * 6.283; v = (0.35 + rs.rand() * 0.65) * 560 * S; col = CONF[rs.randint(len(CONF))]; r = (2.5 + rs.rand() * 3.5) * S; sp = rs.rand() * 6
        t = u * (1 + 0.0); x = cx + math.cos(ang) * v * (1 - math.exp(-3.2 * t)) / 3.2 * 1.3; y = cy + math.sin(ang) * v * (1 - math.exp(-3.2 * t)) / 3.2 * 0.9 + 140 * S * t * t
        w_ = max(1.0, r * abs(math.cos(sp + t * 9))); c = tuple(int(q) for q in col)
        cv2.ellipse(ov, (int(x), int(y)), (int(max(1, r)), int(max(1, w_))), math.degrees(sp + t * 5), 0, 360, c, -1, cv2.LINE_AA)
    k = a * fade * 0.95; return cv2.addWeighted(ov, k, fr, 1 - k, 0)
_STK = {}
def sticker(fr, name, u, a, cx, cy):
    if name not in _STK:
        lay = tlayer(name + '!', 30, XB, (40, 28, 10), 1); h, w = lay.shape[:2]; pw, ph = w + sc(34), h + sc(10); bg = np.zeros((ph + 2 * sc(8), pw + 2 * sc(8), 4), np.uint8); Q = 4
        mk = Image.new('L', (bg.shape[1] * Q, bg.shape[0] * Q), 0); ImageDraw.Draw(mk).rounded_rectangle([sc(8) * Q, sc(8) * Q, (sc(8) + pw) * Q, (sc(8) + ph) * Q], radius=ph * Q // 2, fill=255); mk = np.array(mk.resize((bg.shape[1], bg.shape[0]), Image.LANCZOS))
        bg[..., :3] = (255, 214, 90); bg[..., 3] = mk; sh = cv2.GaussianBlur(mk, (0, 0), sc(4)); bg[..., 3] = np.maximum(bg[..., 3], 0)
        oy = (bg.shape[0] - h) // 2; ox = (bg.shape[1] - w) // 2; reg = bg[oy:oy + h, ox:ox + w]; al = lay[..., 3:4].astype(np.float32) / 255.0; reg[..., :3] = (lay[..., :3] * al + reg[..., :3] * (1 - al)).astype(np.uint8)
        _STK[name] = bg
    e = back_out(u / 0.45, 2.6); out = 1 - smooth((u - 1.7) / 0.4)
    if e > 0.01 and out > 0.003: blit_xf(fr, _STK[name], cx, cy + (1 - e) * sc(30), a * min(1.0, u / 0.15) * out, max(0.05, e), -4 + 2 * math.sin(u * 5))
PLAY2 = True
import trans_lib as TL
TE = TL.make(W, H, S, xx, yy, smooth)
PHOTO = ('one', 'pair', 'quad', 'full', 'clip')
_TRK = [k_ for k_ in range(1, len(SC)) if SC[k_]['layout'] in PHOTO and SC[k_ - 1]['layout'] in PHOTO]
TRNAME = dict(zip(_TRK, TL.schedule(len(_TRK), int(os.environ.get('YB_TRSEED', '5')))))
@functools.lru_cache(maxsize=24)
def clip_img(i, n):
    raw = np.fromfile(os.path.join(CLIPDIR, f'seg{i}_{n:04d}.jpg'), np.uint8); im = cv2.cvtColor(cv2.imdecode(raw, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    return im if S == 2 else cv2.resize(im, (1344 * S // 2, 756 * S // 2), interpolation=cv2.INTER_AREA)
_CSH = {}
def clip_card(img):
    h, w = img.shape[:2]; pad = sc(22)
    if 'sh' not in _CSH:
        fh, fw = h + 2 * BORD, w + 2 * BORD; sh = np.zeros((fh + 2 * pad, fw + 2 * pad), np.float32); sh[pad + sc(7):pad + sc(7) + fh, pad:pad + fw] = 0.55; _CSH['sh'] = (cv2.GaussianBlur(sh, (0, 0), sc(9)) * 255).astype(np.uint8)
    fr_ = cv2.copyMakeBorder(img, BORD, BORD, BORD, BORD, cv2.BORDER_CONSTANT, value=(255, 255, 255)); fh, fw = fr_.shape[:2]
    rgba = np.zeros((fh + 2 * pad, fw + 2 * pad, 4), np.uint8); rgba[..., 3] = _CSH['sh']; rgba[pad:pad + fh, pad:pad + fw, :3] = fr_; rgba[pad:pad + fh, pad:pad + fw, 3] = 255; return rgba
def clip_scene(fr, u, a):
    TB = 10 * BEAT; XD = 0.4; img = None
    for i in range(3):
        ui = u - i * TB
        if ui < 0 or ui > TB + XD + 0.05: continue
        f = clip_img(i, min(160, int(ui * FPS) + 1)).astype(np.float32); w_ = smooth(ui / XD) if i > 0 else 1.0
        img = f if img is None else img * (1 - w_) + f * w_
    if img is None: img = clip_img(0, 1).astype(np.float32)
    img = img.astype(np.uint8); tw, th = W // 8, H // 8
    bd = cv2.resize(cv2.GaussianBlur(cv2.resize(img, (tw, th), interpolation=cv2.INTER_AREA), (0, 0), 3), (W, H), interpolation=cv2.INTER_CUBIC)
    bd = np.clip(bd.astype(np.float32) * 0.40 + BG.astype(np.float32) * 0.28, 0, 255).astype(np.uint8)
    fr = cv2.addWeighted(fr, 1 - a, bd, a, 0); z = 1.0 + 0.02 * smooth(u / (30 * BEAT))
    blit(fr, clip_card(img), W / 2, H * 0.47, a); return fr
def draw_scene(fr, k, s, u_, a):
    if s['layout'] == 'clip': return clip_scene(fr, u_, a)
    if ITEMS[k]: fr = cv2.addWeighted(fr, 1 - a, backdrop(k), a, 0)
    for it in ITEMS[k]: blit(fr, sprite(it['pid'], it['h'], it.get('wide'))[0], it['cx'], H * HOR + it['dy'] * H, a)
    if FUN and k in EVFIRST:
        sticker(fr, EVFIRST[k], u_ - 0.1, a if u_ < 2.0 else 1.0, W / 2, H * 0.76)
        fr = confetti(fr, u_ - 0.05, 1.0, W / 2, H * 0.5, 100 + k)
    elif FUN and s['layout'] == 'full': fr = confetti(fr, u_ - 0.1, 0.7, W / 2, H * 0.55, 500 + k, 1.3)
    return fr
def scene_layer(k, u_): return draw_scene(BG.copy(), k, SC[k], u_, 1.0)
def smooth_arr(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
import title_a as TA
def frame(f):
    t = f / FPS; k = bisect.bisect_right(T0S, t) - 1
    if 0 <= k < len(SC):
        u = t - T0S[k]
        if SC[k]['layout'] == 'title':
            fr = TA.frame(SC[k]['tname'], u, SC[k]['dur'], W, H)
            return fr
        if k > 0 and SC[k - 1]['layout'] == 'title' and u < 0.3: return (_frame(f) * smooth(u / 0.3)).astype(np.uint8)
        left = SC[k]['t0'] + SC[k]['dur'] - t                       # 다음이 제목 화면이면 그 전에 완전히 어두워짐(겹침 방지)
        if k + 1 < len(SC) and SC[k + 1]['layout'] == 'title' and left < 0.35: return (_frame(f) * smooth((left - 1.0 / FPS) / 0.33)).astype(np.uint8)
    return _frame(f)
def _frame(f):
    t = f / FPS; fr = BG.copy(); capa = {}; tita = {}; card_a = 0.0; dot_hide = 0.0
    k0 = bisect.bisect_right(T0S, t) - 1
    TRD = min(0.72, SC[k0]['dur'] * 0.42) if 0 < k0 < len(SC) else 0; tr_on = bool(k0 in TRNAME and t - T0S[k0] < TRD)
    for k in (k0 - 1, k0):
        if not (0 <= k < len(SC)): continue
        s = SC[k]; ts = s['t0']
        a = smooth((t - ts) / FL) * (1 - smooth((t - ts - s['dur']) / FL)) if k < len(SC) - 1 else smooth((t - ts) / FL) * (1 - smooth((t - TX0 + FL) / FL))
        if a <= 0.003: continue
        if s['layout'] == 'card': fr = (month_card5(fr, s, a, t - ts) if V5 else month_card4(fr, s, a, t - ts)) if V4 else month_card(fr, s, a); card_a = max(card_a, a); continue
        if s['layout'] == 'title': continue
        if s['layout'] == 'mosaic': fr = mosaic_scene(fr, s, t - ts, a); continue
        if s['layout'] == 'verse': fr, hh = verse_scene(fr, s, t - ts, a, float(DOYT(min(max(t, 0), TX0)))); dot_hide = max(dot_hide, hh); continue
        u_ = t - ts
        if not tr_on: fr = draw_scene(fr, k, s, u_, a)
        capa[s['label']] = min(1.0, capa.get(s['label'], 0) + a)
        if s.get('ev') is not None:                      # 오른쪽: 이름만 (행사=금색, 주일예배=회색)
            kk = (s['title'], 1) if s['title'] else ('주일예배', 0); tita[kk] = min(1.0, tita.get(kk, 0) + a)
    if tr_on:
        _it = ITEMS[k0]; c_ = (sum(i_['cx'] for i_ in _it) / len(_it), H * HOR) if _it else (W / 2, H / 2)
        fr = TE[TRNAME[k0]](scene_layer(k0 - 1, SC[k0 - 1]['dur']), scene_layer(k0, t - T0S[k0]), (t - T0S[k0]) / TRD, c_)
    if V4: fr = season_tint(fr, float(DOYT(min(max(t, 0.0), TX0))))
    HH = sc(46)
    if capa:                                         # 상단 헤더 (디자인): 금색 탭 + 큰 날짜 | 행사/예배 이름 ... 오른쪽 행사 제목
        hb = min(1.0, max(capa.values())); bgc = np.array([8, 14, 26], np.float32)
        al = (0.94 - 0.16 * np.linspace(0, 1, HH, dtype=np.float32))[:, None, None] * hb
        fr[:HH] = (fr[:HH].astype(np.float32) * (1 - al) + bgc * al).astype(np.uint8)
        ln = np.clip(1 - np.abs(np.linspace(-1, 1, W, dtype=np.float32)) ** 2.2, 0, 1)[None, :, None] * 0.55 * hb   # 하단 가는 선(가운데 진하고 양끝 사라짐)
        fr[HH - 1:HH] = (fr[HH - 1:HH].astype(np.float32) * (1 - ln) + np.array(C_NOW, np.float32) * ln).astype(np.uint8)
        fr[:HH - 1, :sc(6)] = (fr[:HH - 1, :sc(6)].astype(np.float32) * (1 - hb) + np.array(C_NOW, np.float32) * hb).astype(np.uint8)   # 금색 탭
    for lb, a in capa.items():                       # 왼쪽: 큰 날짜만
        dpart = lb.partition(' · ')[0]
        put_left(fr, tlayer(dpart, 22, XB, (255, 255, 255), 0), sc(48), HH / 2 + sc(4), a)
    for (ti, ev), a in tita.items():
        lt = tlayer(ti, 20 if ev else 17, BOLD if ev else MED, C_NOW if ev else (150, 165, 190), 1)
        xt = W - sc(48) - lt.shape[1] / 2 + sc(12); put_at(fr, lt, xt, HH / 2 + sc(5), a)
    hf = 1 - smooth((t - (TX0 - FL)) / FL)
    dnow = float(DOYT(min(t, TX0))); end_dot = smooth((t - (TX0 - 0.3)) / 0.9)
    if hf > 0.003:
        fr = hud(fr, dnow, hf, (1 - dot_hide) * (1 - smooth((t - (TX0 - 0.35)) / 0.1)), 1 + 0.5 * card_a, max(0.0, 1 - 2 * card_a) * min(1.0, sum(a_ for (_, ev_), a_ in tita.items() if ev_)))
        ov = fr.copy()
        for j in range(1, 9):                               # 점이 움직일 때만 남는 은은한 별가루 꼬리
            dp = float(DOYT(max(0.0, min(t, TX0) - 0.09 * j))); mv = min(1.0, abs(dnow - dp) / 1.5)
            if mv > 0.02: cv2.circle(ov, (int(day_x(dp)), LINE_Y), max(1, int(sc(3.2) * (1 - j / 9))), C_NOW, -1, cv2.LINE_AA); fr = cv2.addWeighted(ov, 0.30 * mv * (1 - j / 9) * hf * (1 - dot_hide), fr, 1 - 0.30 * mv * (1 - j / 9) * hf * (1 - dot_hide), 0); ov = fr.copy()
    if V4 and t < TAIL_T0: fr = faces_layer(fr, t, 1.0)
    if MSG and t > TX0 - 0.35:                              # 엔딩: 안내 점이 시간표 끝에서 올라와 문구 아래에 머문다
        sx_, sy_ = day_x(dnow), LINE_Y; e = end_dot; cx_, cy_ = (sx_ + W / 2) / 2, H * 0.56; ex = (1 - e) ** 2 * sx_ + 2 * (1 - e) * e * cx_ + e * e * W / 2; ey = (1 - e) ** 2 * sy_ + 2 * (1 - e) * e * cy_ + e * e * H * 0.64
        fr = guide_dot(fr, ex, ey, 7 * S * (1 + 0.12 * math.sin(t * 2.4)), 1.0, 1.0 + 0.5 * e)
    if t < T0 + 0.7 and not NOTITLE:
        a = smooth(t / 0.9) * (1 - smooth((t - 1.8) / 0.9))
        put_at(fr, tlayer('2026', 120, XB, (255, 255, 255), 4), W / 2, H * 0.43, a)
        put_at(fr, tlayer('유년부  ·  한 해의 기록', 20, MED, C_TEXT2, 4), W / 2, H * 0.43 + sc(84), a * smooth((t - 0.4) / 0.8))
    for i, m in enumerate(MSG):
        ts = TX0 + MSGD * i; a = smooth((t - ts) / 0.4) * (1 - smooth((t - ts - MSGD + 0.8) / 0.4))
        if a > 0.003: put_at(fr, tlayer(m, 34 if len(m) < 20 else 30, BOLD, (255, 255, 255), 2), W / 2, H * 0.47, a)
    if t > DUR - 1.0 and not V4:
        k = smooth((t - (DUR - 1.0)) / 1.0); fr = (fr.astype(np.float32) * (1 - k) + np.array([14, 22, 38], np.float32) * k).astype(np.uint8)
    return fr

def render(out):
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', os.environ.get('YB_CRF', '17' if S > 1 else '22'), '-preset', 'slow' if S > 1 else 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(TOTAL_F):
        ff.stdin.write(np.ascontiguousarray(frame(f)).tobytes())
        if f % 600 == 0: print(f'{f}/{TOTAL_F}', file=sys.stderr, flush=True)
    ff.stdin.close(); ff.wait()
    bpm = 72; bars = int(DUR / (4 * 60 / bpm)) + 1
    def e(tm):
        if tm > TX0: return 0.25
        k = bisect.bisect_right(T0S, tm) - 1; return 0.3 if k < 0 else (0.72 if SC[min(k, len(SC) - 1)]['title'] else 0.5)
    json.dump(dict(bpm=bpm, total_beats=int(DUR * bpm / 60), energy=[e(b * 4 * 60 / bpm) for b in range(bars)], cuts=[]), open('cues4.json', 'w'))
    json.dump([dict(t=s['t0'], date=s['date'], photos=[q['full'] for q, _ in s['photos']]) for s in SC], open('selection4.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    allp = [q['pid'] for s in SC for q, _ in s['photos']]; print('사용 사진', len(allp), '중복', len(allp) - len(set(allp)), file=sys.stderr)

if __name__ == '__main__':
    render(sys.argv[1] if len(sys.argv) > 1 else 'full4_silent.mp4')

