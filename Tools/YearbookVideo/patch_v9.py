# v9 코드 수정 (한 번만 실행)
import os
HERE = os.path.dirname(os.path.abspath(__file__))
def patch(fn, pairs):
    p = os.path.join(HERE, fn); raw = open(p, encoding='utf-8', newline='').read(); bom = raw.startswith('\ufeff'); nl = '\r\n' if '\r\n' in raw else '\n'
    s = raw.lstrip('\ufeff').replace('\r\n', '\n')
    for old, new in pairs:
        assert s.count(old) == 1, (fn, old, s.count(old)); s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(('\ufeff' if bom else '') + s.replace('\n', nl)); print('ok', fn)

patch('render4.py', [
 ("'pick_v8.json'", "'pick_v9.json'"),
 ("""    for _ti in ('겨울성경학교', '여름수련회'):
        _ix = next(i for i, x in enumerate(SC) if x['title'] == _ti)
        SC.insert(_ix, dict(date=SC[_ix]['date'], label=None, title=_ti, sub=None, layout='title', photos=[]))""",
  """    for _ti, _tn in (('겨울성경학교', None), ('여름수련회', None), ('어린이주일', None), ('금요기도회', None), ('윷놀이', None), ('감사트리', '11월 감사의 달'), ('성탄발표회', None)):
        _ix = next(i for i, x in enumerate(SC) if x['title'] == _ti)
        SC.insert(_ix, dict(date=SC[_ix]['date'], label=None, title=_ti, sub=None, layout='title', photos=[], tname=_tn or _ti, small=_ti not in ('겨울성경학교', '여름수련회')))"""),
 ("""    s['t0'] = _t; _t += s['dur']""", """    if s.get('small'): s['dur'] = 4 * BEAT
    s['t0'] = _t; _t += s['dur']"""),
 ("""_s['title'] not in ('겨울성경학교', '여름수련회'): EVFIRST""", """_s['title'] not in ('겨울성경학교', '여름수련회', '어린이주일', '금요기도회', '윷놀이', '감사트리', '추수감사', '드림스쿨', '성탄발표회'): EVFIRST"""),
 ("fr = TA.frame(SC[k]['title'], u, SC[k]['dur'], W, H)", "fr = TA.frame(SC[k]['tname'], u, SC[k]['dur'], W, H)"),
 ("def hud(fr, d, alpha=1.0, dot_a=1.0, dot_r=1.0):", "def hud(fr, d, alpha=1.0, dot_a=1.0, dot_r=1.0, label_a=1.0):"),
 ("1.0 - smooth((abs(d - e) - 8) / 4.0))", "(1.0 - smooth((abs(d - e) - 8) / 4.0)) * label_a)"),
 ("(1 - smooth((t - (TX0 - 0.35)) / 0.1)), 1 + 0.5 * card_a)", "(1 - smooth((t - (TX0 - 0.35)) / 0.1)), 1 + 0.5 * card_a, max(0.0, 1 - 2 * card_a))"),
 ("if r >= 0.6: cv2.fillConvexPoly(fr, np.array([[x, y - r], [x + r, y], [x, y + r], [x - r, y]], np.int32), C_EV, cv2.LINE_AA)",
  """if r >= 0.6:                                     # 행사 표시: 타임라인 선 위 주황 고리
            rr_ = int(sc(5.8) * min(1.2, r / sc(4.5)) * Q); c_ = (int(day_x(e) * Q), LINE_Y * Q)
            cv2.circle(fr, c_, rr_, (16, 24, 40), -1, cv2.LINE_AA, SH); cv2.circle(fr, c_, rr_, C_EV, max(2, int(sc(2.2))), cv2.LINE_AA, SH)"""),
 ("MARGIN = sc(64); LINE_Y = H - sc(56)", "MARGIN = sc(64); LINE_Y = H - sc(44)"),
 ("BAR_X0, BAR_X1 = MARGIN, W - MARGIN", "BAR_X0, BAR_X1 = MARGIN, W - sc(113)     # 오른쪽에 교회 이름(두 줄) 자리"),
 ("HOR = 0.474;", "HOR = 0.480;"),
])

patch('title_a.py', [
 ("INFO = {'겨울성경학교': ('2월 27일 – 3월 1일', (150, 215, 255)), '여름수련회': ('7월 31일 – 8월 2일', (255, 205, 70))}",
  """INFO = {'겨울성경학교': ('2월 27일 – 3월 1일', (150, 215, 255)), '여름수련회': ('7월 31일 – 8월 2일', (255, 205, 70)),
        '어린이주일': ('5월 3일', (255, 150, 180)), '금요기도회': ('9월 4일', (175, 160, 255)), '윷놀이': ('9월 27일', (150, 230, 140)),
        '11월 감사의 달': ('감사트리 · 추수감사 · 드림스쿨', (255, 180, 80)), '성탄발표회': ('12월 20일', (255, 105, 95))}
BIGS = ('겨울성경학교', '여름수련회')
HIT_SMALL = 0.45                             # 작은 행사(2초 화면)"""),
 ("exec(\"def font(n, s): return ImageFont.truetype(os.path.join(FD, n), s)\\n\" + _cut('def layer(text', 'def sfx(style'), g)",
  """_code = _cut('def layer(text', 'def sfx(style')
assert 'fr += 255 * 0.85 * k' in _code
_code = _code.replace('fr += 255 * 0.85 * k', 'fr += 255 * 0.42 * k').replace('def layer_cache(t, col, size=250,', 'def layer_cache(t, col, size=250,')   # 섬광 절반
exec("def font(n, s): return ImageFont.truetype(os.path.join(FD, n), s)\\n" + _code, g)
_lc = g['layer_cache']
def _fit(t, col, size=250, weight='Pretendard-ExtraBold.otf'): return _lc(t, col, 190 if size == 250 and len(t) > 7 else size, weight)
g['layer_cache'] = _fit"""),
 ("    fr = g['title_frame']('A', (name, *INFO[name]), u)", "    fr = g['title_frame']('A', (name, *INFO[name]), u if name in BIGS else u + (HIT - HIT_SMALL))"),
])

patch('meta.py', [
 ("meta['titles'] = [[s['t0'], s['t0'] + s['dur'] + 0.15] for s in SC if s['layout'] == 'title']",
  "meta['titles'] = [[s['t0'], s['t0'] + s['dur'] + 0.15] for s in SC if s['layout'] == 'title']\nmeta['titles_small'] = [s['t0'] + 0.45 for s in SC if s.get('small')]\nmeta['swirl_t'] = TX0 + TE_CUT"),
])

patch('build_audio.py', [
 ("for t0_, x in songs: put(t0_ - 0.6, _wh, 0.55); put(t0_, _bm, 0.6)",
  """for t0_, x in songs: put(t0_ - 0.6, _wh, 0.55); put(t0_, _bm, 0.6)
for t in meta['titles_small']: put(B0 + t - 0.45, _wh[-int(0.45 * SR):], 0.25); put(B0 + t, _bm, 0.25)      # 작은 행사 화면: 효과음만 작게
put(B0 + meta['swirl_t'] - 0.6, _wh, 0.35); put(B0 + meta['swirl_t'], _bm, 0.3)                              # 얼굴 빨려들기 → 번쩍"""),
])

patch('overlays.py', [
 ("txt('footer.png', '잠실새내교회 유년부', 22, (232, 238, 248, 190), (W - 96, H - 34), MED)",
  """_f = ImageFont.truetype(MED, 19); _cx = W - 96 - _f.getlength('잠실새내교회') / 2; _ly = H - 88      # 타임라인 선 높이, 두 줄
_im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); _d = ImageDraw.Draw(_im)
_d.text((_cx, _ly - 12), '잠실새내교회', font=_f, fill=(232, 238, 248, 215), anchor='mm'); _d.text((_cx, _ly + 14), '유년부', font=_f, fill=(232, 238, 248, 215), anchor='mm'); _im.save(os.path.join(O, 'footer.png'))"""),
])

p = os.path.join(HERE, 'group_finale_b.py'); s = open(p, encoding='utf-8', newline='').read().replace('\r\n', '\n')
a = s.index('def _chtext():'); b = s.index('def lines(fr, t0, t):')
s = s[:a] + '''# v9: 우하단 두 줄 교회 이름이 중앙 하단으로 옮겨 가며 한 줄로 모임
def _word(txt):
    f = G.ImageFont.truetype(G.FM, CH_PX); d0 = G.ImageDraw.Draw(G.Image.new('RGBA', (4, 4))); bb = d0.textbbox((0, 0), txt, font=f, anchor='mm'); pad = 30
    ox, oy = pad - bb[0], pad - bb[1]; m = G.Image.new('L', (int(bb[2] - bb[0]) + 2 * pad, int(bb[3] - bb[1]) + 2 * pad), 0); G.ImageDraw.Draw(m).text((ox, oy), txt, font=f, fill=255, anchor='mm')
    return np.array(m, np.float32) / 255, (ox, oy), f.getlength(txt)
_W1, _W2 = _word('잠실새내교회'), _word('유년부')
_SP = G.ImageFont.truetype(G.FM, CH_PX).getlength(' '); _TOT = _W1[2] + _SP + _W2[2]
_F19 = G.ImageFont.truetype(G.FM, 19); _FX = W - 96 - _F19.getlength('잠실새내교회') / 2; _FY = H - 88
def church(fr, u):
    """u: CH_T0 부터의 초. 0 = 푸터(두 줄)와 같은 자리·크기·색, CH_DUR = 중앙 하단 큰 글자 한 줄"""
    if u < 0: return fr
    p = sm(u / CH_DUR); pop = 0.12 * math.sin(math.pi * min(1.0, max(0.0, (u - CH_DUR) / 0.45)))
    bump = 1 + 0.22 * math.sin(math.pi * p) + pop; size = (19 + 21 * p) * bump; k = size / CH_PX
    gold = math.sin(math.pi * p) ** 0.8; col = np.array([232, 238, 248], np.float32) * (1 - p) + np.array([240, 244, 252], np.float32) * p; col = col * (1 - gold) + np.array([255, 214, 112], np.float32) * gold
    al = 215 / 255 + (0.95 - 215 / 255) * p
    a = np.zeros((H, W), np.float32)
    for (mask, anc, wd), dy, dx in ((_W1, -12, -_TOT / 2 + _W1[2] / 2), (_W2, 14, _TOT / 2 - _W2[2] / 2)):
        x = _FX + (W / 2 + dx * k - _FX) * p; y = _FY + dy * (1 - p) + (H * 0.885 - _FY) * p - 62 * math.sin(math.pi * p)
        M = np.float32([[k, 0, x - anc[0] * k], [0, k, y - anc[1] * k]]); a = np.maximum(a, cv2.warpAffine(mask, M, (W, H), flags=cv2.INTER_LINEAR))
    if p > 0.001:
        sh = cv2.warpAffine(a, np.float32([[1, 0, 3], [0, 1, 4]]), (W, H)) * 0.55 * p; fr = (fr * (1 - sh[..., None])).astype(np.uint8)
    a3 = (a * al)[..., None]; return np.clip(fr * (1 - a3) + col * a3, 0, 255).astype(np.uint8)
''' + s[b:]
old = "    k = i - 3; return (W / 2 + k * 235, H * 0.60 - 70 * (1 - (k / 3) ** 2) + abs(k) * 20, k * 9.0)"
assert s.count(old) == 1; s = s.replace(old, "    k = i - 3; return (W / 2 + k * 235, H * 0.70 - abs(k) * 95, -k * 9.0)      # v9: V자 (양끝 높고 가운데 낮게)")
open(p, 'w', encoding='utf-8').write(s); print('ok group_finale_b.py')

patch('ending5.py', [
 ("TG0 = 19.0\n", "TG0 = 19.0\nSWEND = None                     # v9: 이 시각(te)에 얼굴이 가운데로 다 빨려 들어간다\n"),
 ("""    for i in range(N):
        p = pres(i, te)
        if p is None: continue
        x, y, r, a = p
        if te > TG0:""",
  """    if SWEND is not None and te > SWEND - 2.0: return swirl(fr, te)
    for i in range(N):
        p = pres(i, te)
        if p is None: continue
        x, y, r, a = p
        if te > TG0:"""),
 ('def frame(te, base=None, w=1.0):', '''def swirl(fr, te):
    """돌면서 가운데로 빨려들기 (잔상 3겹 + 가운데 빛)"""
    u = te - (SWEND - 2.0); ps = [(i, pres(i, te)) for i in range(N)]
    for k in (3, 2, 1, 0):
        p = min(1.0, max(0.0, (u - k * 0.05) / 2.0)); tmp = fr.copy()
        for i, q in ps:
            if q is None: continue
            x, y, r, a = q; ex, ey = (x - CX) / 1.7, (y - CY) / 0.95; d = math.hypot(ex, ey) * (1 - p ** 2.4); an = math.atan2(ey, ex) + 5.0 * p ** 2.2
            put(tmp, SP[i], CX + 1.7 * d * math.cos(an), CY + 0.95 * d * math.sin(an), r * (1 - 0.85 * p ** 1.6), a * (1 - sm((p - 0.9) * 10)))
        al = 1.0 if k == 0 else 0.22 * sm(p * 2); fr = cv2.addWeighted(tmp, al, fr, 1 - al, 0)
    core = sm((u - 0.8) / 1.2)
    if core > 0.01: fr = glow(fr, CX, CY, (20 + 40 * core) * S, 0.95 * core)
    return fr
def frame(te, base=None, w=1.0):'''),
])

patch('final_movie.py', [
 ("XF_ = 0.5; TOTAL", "E.SWEND = TE_CUT\nTOTAL"),
 ("""    if te < TE_CUT: return E.frame(te)
    fin = GB.FR['B3'](te - TE_CUT)
    if te < TE_CUT + XF_: return blendf(E.frame(te), fin, smooth((te - TE_CUT) / XF_))
    return fin""",
  """    fin = E.frame(te) if te < TE_CUT else GB.FR['B3'](te - TE_CUT)
    fl = math.exp(-((te - TE_CUT) / 0.22) ** 2)                # v9: 번쩍
    return fin if fl < 0.01 else np.clip(fin.astype(np.float32) + 170 * fl, 0, 255).astype(np.uint8)"""),
])
