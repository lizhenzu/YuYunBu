# 큰 행사 시작 화면 "A 쾅" (시안 title_samples.py 의 A안). 검은 바탕에 행사 이름이 앞에서 날아와 박힘 + 흔들림·섬광·충격파·불꽃
import math, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
INFO = {'겨울성경학교': ('2월 27일 – 3월 1일', (150, 215, 255)), '여름성경학교': ('7월 31일 – 8월 2일', (255, 205, 70)),
        '어린이주일': ('5월 3일', (255, 150, 180)), '금요기도회': ('9월 4일', (175, 160, 255)), '윷놀이': ('9월 27일', (150, 230, 140)),
        '11월 감사의 달': ('감사트리 · 추수감사 · 드림스쿨', (255, 180, 80)), '성탄발표회': ('12월 20일', (255, 105, 95))}
BIGS = ('겨울성경학교', '여름성경학교')
HIT_SMALL = 0.45                             # 작은 행사(2초 화면)
HIT = 0.75                                   # 장면 시작에서 이름이 박히는 순간까지(초)
src = open(os.path.join(HERE, 'title_samples.py'), encoding='utf-8').read()
g = {'np': np, 'cv2': cv2, 'math': math, 'os': os, 'Image': Image, 'ImageDraw': ImageDraw, 'ImageFont': ImageFont, 'W': 1920, 'H': 1080, 'FD': os.path.join(HERE, 'fonts'), '_C': {}}
def _cut(a, b): return src[src.index(a):src.index(b)]
_code = _cut('def layer(text', 'def sfx(style')
assert 'fr += 255 * 0.85 * k' in _code
_code = _code.replace('fr += 255 * 0.85 * k', 'fr += 255 * 0.42 * k').replace('def layer_cache(t, col, size=250,', 'def layer_cache(t, col, size=250,')   # 섬광 절반
exec("def font(n, s): return ImageFont.truetype(os.path.join(FD, n), s)\n" + _code, g)
_lc = g['layer_cache']
def _fit(t, col, size=250, weight='Pretendard-ExtraBold.otf'): return _lc(t, col, 190 if size == 250 and len(t) > 7 else size, weight)
g['layer_cache'] = _fit
def frame(name, u, dur, W, H):
    fr = g['title_frame']('A', (name, *INFO[name]), u if name in BIGS else u + (HIT - HIT_SMALL))
    q = g['smooth']((u - (dur - 0.3)) / 0.3)
    if q > 0: M = cv2.getRotationMatrix2D((960, 1080 * 0.45), 0, 1 + 1.5 * q); fr = cv2.warpAffine(fr, M, (1920, 1080)) * (1 - q)
    fr = np.clip(fr, 0, 255).astype(np.uint8)
    return fr if (W, H) == (1920, 1080) else cv2.resize(fr, (W, H), interpolation=cv2.INTER_AREA)
