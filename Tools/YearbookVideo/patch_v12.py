# v12 코드 수정 (한 번만 실행)
import os
HERE = os.path.dirname(os.path.abspath(__file__))
def patch(fn, pairs):
    p = os.path.join(HERE, fn); raw = open(p, encoding='utf-8', newline='').read(); bom = raw.startswith('\ufeff'); nl = '\r\n' if '\r\n' in raw else '\n'
    s = raw.lstrip('\ufeff').replace('\r\n', '\n')
    for old, new in pairs:
        assert s.count(old) == 1, (fn, old, s.count(old)); s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(('\ufeff' if bom else '') + s.replace('\n', nl)); print('ok', fn)
patch('render4.py', [("'pick_v11.json'", "'pick_v12.json'")])                                                   # 3
patch('perf_boat.py', [                                                                                        # 1 글자
 ("'Pretendard-ExtraBold.otf'); txt = '믿음의 항해 2026'; sz = 240", "'Pretendard-Bold.otf'); txt = '믿음의 항해 2026'; sz = 240; tr = 6      # tr: 글자 사이"),
 ("getlength(txt) > 1760: sz -= 2", "getlength(txt) + tr * len(txt) > 1780: sz -= 2"),
 ("ImageDraw.Draw(im).text((960, 190), txt, font=ImageFont.truetype(font, sz), fill=255, anchor='mm'); tm = np.array(im)",
  "dr = ImageDraw.Draw(im); ft = ImageFont.truetype(font, sz); cx = 960 - (ft.getlength(txt) + tr * (len(txt) - 1)) / 2\n    for ch in txt: dr.text((cx, 190), ch, font=ft, fill=255, anchor='lm'); cx += ft.getlength(ch) + tr\n    tm = np.array(im)"),
 ("TP = _grid(tm, 11.5)", "TP = _grid(tm, 10.0)"),
 ("cv2.GaussianBlur(tm, (0, 0), 14)", "cv2.GaussianBlur(tm, (0, 0), 9)"),
 ("np.array((120, 92, 36), np.float32)", "np.array((80, 60, 24), np.float32)"),
 ("21 + (6.8 - 21) * sm(e * 1.6)", "21 + (5.6 - 21) * sm(e * 1.6)"),
 # 2 파도: 오른쪽 아래 교회 이름 자리는 비움
 ("    return _glow(lay, fr)\n",
  "    out = _glow(lay, np.zeros_like(fr))\n    if 'keep' not in _C:\n        yy_, xx_ = np.mgrid[0:H_, 0:W_].astype(np.float32)\n        cut = np.clip((xx_ - 1600) / 130, 0, 1) * np.clip((yy_ - 915) / 40, 0, 1)\n        _C['keep'] = (1 - cut)[..., None].astype(np.float32)\n    return np.clip(fr.astype(np.float32) + out * _C['keep'], 0, 255).astype(np.uint8)\n"),
])
patch('meta.py', [("meta['swirl_t'] = TX0 + TE_CUT", "meta['swirl_t'] = TX0 + TE_CUT\nmeta['perf_t'] = TX0 + E.PERF[1]")])
patch('build_audio.py', [                                                                                      # 4 효과음
 ("# ---- 마무리 새 곡(", """# v12: 믿음의 배 — 배가 되는 순간의 휘익, 글자로 갈라지는 순간의 반짝임
pt = B0 + meta['perf_t']
put(pt + 0.4, _wh, 0.3)
for k_, fq in enumerate((1047, 1319, 1568, 2093, 2637)):
    x_ = np.arange(int(0.5 * SR)) / SR; put(pt + 1.95 + 0.11 * k_, (np.sin(2 * np.pi * fq * x_) * np.exp(-x_ * 9)).astype(np.float32), 0.07)
# ---- 마무리 새 곡("""),
])
