import io
def sub(fn, old, new):
    raw = io.open(fn, encoding='utf-8-sig', newline='').read(); nl = '\r\n' if '\r\n' in raw else '\n'; s = raw.replace('\r\n', '\n')
    assert s.count(old) == 1, (fn, old, s.count(old))
    io.open(fn, 'w', encoding='utf-8', newline=nl).write(s.replace(old, new))
# ---- 모자이크: 원본 단체사진이 선명한 시간 2.5초 확보 (16박 → 21박, 줌·선명해지기는 초 단위 고정)
sub('render4.py', "mosaic=16 * BEAT, clip=30 * BEAT)", "mosaic=21 * BEAT, clip=30 * BEAT)")
sub('render4.py', "T = s['dur']; z = 1 + 2.4 * (1 - smooth(u / (T * 0.62))); rv = smooth((u - T * 0.55) / (T * 0.40)); b",
                  "z = 1 + 2.4 * (1 - smooth(u / 4.5)); rv = smooth((u - 3.4) / 1.9); b")
# ---- 끝 장면: 우하단 교회 이름이 커지고 색이 바뀌며 중앙 하단으로 날아감
sub('group_finale_b.py', "def lines(fr, t0, t):\n", '''# v6: 우하단 푸터가 중앙 하단 교회 이름으로 변신하며 이동
TF_B3 = 0.3 + 6 * 1.5 * BEAT + 1.1 + 0.9; CH_T0 = TF_B3 + 5.3 + 2.0; CH_DUR = 1.8; CH_PX = 80
def _chtext():
    f = G.ImageFont.truetype(G.FM, CH_PX); d0 = G.ImageDraw.Draw(G.Image.new('RGBA', (4, 4))); bb = d0.textbbox((0, 0), '잠실새내교회 유년부', font=f, anchor='lt'); pad = 30
    m = G.Image.new('L', (bb[2] + 2 * pad, bb[3] + 2 * pad), 0); G.ImageDraw.Draw(m).text((pad, pad), '잠실새내교회 유년부', font=f, fill=255, anchor='lt'); return np.array(m, np.float32) / 255, (pad + (bb[0] + bb[2]) / 2, pad + (bb[1] + bb[3]) / 2)
CH_MASK, CH_C = _chtext()
def _footc():
    f = G.ImageFont.truetype(G.FM, 22); d0 = G.ImageDraw.Draw(G.Image.new('RGBA', (4, 4))); bb = d0.textbbox((W - 44, H - 12), '잠실새내교회 유년부', font=f, anchor='rd'); return ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2)
FOOT_C = _footc()
def church(fr, u):
    """u: CH_T0 부터의 초. 0 = 푸터와 같은 자리·크기·색, CH_DUR = 중앙 하단 큰 글자"""
    if u < 0: return fr
    p = sm(u / CH_DUR); x = FOOT_C[0] + (W / 2 - FOOT_C[0]) * p; y = FOOT_C[1] + (H * 0.885 - FOOT_C[1]) * p - 62 * math.sin(math.pi * p)
    pop = 0.12 * math.sin(math.pi * min(1.0, max(0.0, (u - CH_DUR) / 0.45)))
    sc = (22 + 18 * p) / CH_PX * (1 + 0.22 * math.sin(math.pi * p) + pop)
    gold = math.sin(math.pi * p) ** 0.8; col = np.array([232, 238, 248], np.float32) * (1 - p) + np.array([240, 244, 252], np.float32) * p; col = col * (1 - gold) + np.array([255, 214, 112], np.float32) * gold
    al = 190 / 255 + (0.95 - 190 / 255) * p
    M = np.float32([[sc, 0, x - CH_C[0] * sc], [0, sc, y - CH_C[1] * sc]]); a = cv2.warpAffine(CH_MASK, M, (W, H), flags=cv2.INTER_LINEAR)
    if p > 0.001:
        sh = cv2.warpAffine(a, np.float32([[1, 0, 3], [0, 1, 4]]), (W, H)) * 0.55 * p; fr = (fr * (1 - sh[..., None])).astype(np.uint8)
    a3 = (a * al)[..., None]; return np.clip(fr * (1 - a3) + col * a3, 0, 255).astype(np.uint8)
def lines(fr, t0, t):
''')
sub('group_finale_b.py', "    return blend(fr, T_CH, W / 2, H * 0.885, eo((u - 2.0) / 0.9) * 0.9)\n", "    return church(fr, t - CH_T0)\n")
# ---- meta: 음악 교체 구간, 푸터가 사라지는 시각
sub('meta.py', "json.dump(meta,", '''def _sec(title, last):
    a = next(s['t0'] for s in SC if s.get('title') == title); b = next(s['t0'] for s in SC if s['t0'] > a and s['date'] > last); return [a, b]
meta['sec_winter'] = _sec('겨울성경학교', '2026-03-01'); meta['sec_summer'] = _sec('여름수련회', '2026-08-02')
import math; meta['foot_frame'] = math.ceil((TX0 + TE_CUT + GB.CH_T0) * FPS)
json.dump(meta,''')
# ---- 소리: 겨울성경학교·여름수련회 구간만 지정 곡
sub('build_audio.py', "put(S_m, mus, 0.85)\n", '''SECS = [('sec_winter', r'D:\\Photo\\mp3\\mp3_ccm\\2024_내가바로교회에요.mp3', 0.0),
        ('sec_summer', r'C:\\Users\\USER\\Downloads\\2026 여름성경학교 유초등부 주제곡 [LLrGPCuzcUs].mp3', 10.0)]
XS = 1.0; tm_ = S_m + np.arange(len(mus)) / SR; keep = np.ones(len(mus), np.float32); songs = []
rms_bg = float(np.sqrt((mus[int(20 * SR):int(120 * SR)] ** 2).mean())) * 0.85
for key, path, ss in SECS:
    a_, b_ = [B0 + v for v in meta[key]]; t0_ = a_ - XS / 2; dur = (b_ + XS / 2) - t0_
    w = np.clip((tm_ - t0_) / XS, 0, 1) * np.clip((b_ + XS / 2 - tm_) / XS, 0, 1); keep *= np.cos(w * np.pi / 2).astype(np.float32)
    tmp = os.path.join(O, key + '.wav'); ff(['-stream_loop', '-1', '-i', path, '-ss', f'{ss:.3f}', '-t', f'{dur:.3f}', '-ar', str(SR), '-ac', '2', tmp]); x, _ = rd(tmp)
    x = x * (rms_bg / (float(np.sqrt((x ** 2).mean())) + 1e-9)); n = int(XS * SR); ramp = np.sin(np.linspace(0, 1, n) * np.pi / 2).astype(np.float32)[:, None]
    x[:n] *= ramp; x[-n:] *= ramp[::-1]; songs.append((t0_, x)); print(key, 'video', round(a_, 2), '~', round(b_, 2), os.path.basename(path), 'from', ss)
mus = mus * keep[:, None]
put(S_m, mus, 0.85)
for t0_, x in songs: put(t0_, x, 1.0)
''')
# ---- 조립: 이동이 시작되는 순간부터 우하단 푸터 끄기
sub('assemble.sh', 'ST=$(python -c "print($TOT-5.6)")\n', '''ST=$(python -c "print($TOT-5.6)")
FT=$(python -X utf8 -c "import json;print(json.load(open('meta.json',encoding='utf-8'))['foot_frame']/30+1318/30-0.6-0.001)")
''')
sub('assemble.sh', "[v][3]overlay=0:0:shortest=0[v2]", "[v][3]overlay=0:0:shortest=0:enable='lt(t,$FT)'[v2]")
