import io
def sub(fn, old, new):
    raw = io.open(fn, encoding='utf-8-sig', newline='').read(); nl = '\r\n' if '\r\n' in raw else '\n'; s = raw.replace('\r\n', '\n')
    assert s.count(old) == 1, (fn, old, s.count(old))
    io.open(fn, 'w', encoding='utf-8', newline=nl).write(s.replace(old, new))
# 6월은 폴더의 사진 전부
sub('render4.py', "if '성탄' in a['name'] or '금요기도회' in a['name']:", "if '성탄' in a['name'] or '금요기도회' in a['name'] or a['at'].startswith('2026-06'):")
# 지난달에 시작한 행사가 이어지는 동안에는 월 카드를 미룬다(3월·8월)
sub('render4.py', "if mo != _m and s['layout'] not in ('three', 'verse', 'mosaic'):", "if mo != _m and s['layout'] not in ('three', 'verse', 'mosaic') and not (s['title'] and int(groups.get(s['title'], [s['date']])[0][5:7]) < mo):")
# 타임라인 행사 이름은 가장 가까운 것 하나만, 시간표는 조금 위로
sub('render4.py', "    for ds, nm, lvl in EVENTS:\n        e = doy(ds); x", "    _nr = min(EVENTS, key=lambda ev: (abs(d - doy(ev[0])), -doy(ev[0])))[0]\n    for ds, nm, lvl in EVENTS:\n        e = doy(ds); x")
sub('render4.py', "if abs(d - e) <= 12: put_at(fr, tlayer(nm, 14, BOLD, C_EV), x, LINE_Y - sc(24) - sc(15) * lvl,", "if ds == _nr and abs(d - e) <= 12: put_at(fr, tlayer(nm, 14, BOLD, C_EV), x, LINE_Y - sc(24),")
sub('render4.py', "LINE_Y = H - sc(46)", "LINE_Y = H - sc(56)")
# 월 카드 글자는 얼굴이 올라가기 전에 먼저 지운다
sub('render4.py', "    mo = s['month']\n    if mo not in _ML5", "    mo = s['month']; a = a * (1 - smooth((u - 3.0) / 0.45))\n    if mo not in _ML5")
# 상단 날짜·행사 이름·얼굴 줄을 안쪽으로
sub('render4.py', "put_left(fr, tlayer(dpart, 22, XB, (255, 255, 255), 0), sc(22), HH / 2 - sc(1), a)", "put_left(fr, tlayer(dpart, 22, XB, (255, 255, 255), 0), sc(48), HH / 2 + sc(4), a)")
sub('render4.py', "xt = W - sc(26) - lt.shape[1] / 2 + sc(12); put_at(fr, lt, xt, HH / 2, a)", "xt = W - sc(48) - lt.shape[1] / 2 + sc(12); put_at(fr, lt, xt, HH / 2 + sc(5), a)")
sub('render4.py', "+ FPITCH / 2, sc(23)) for i in range(36)]", "+ FPITCH / 2, sc(28)) for i in range(36)]")
# 우하단 교회 이름 (푸터 + 끝 장면 이동 시작 위치)
sub('overlays.py', "(W - 44, H - 12), MED)", "(W - 96, H - 34), MED)")
sub('group_finale_b.py', "d0.textbbox((W - 44, H - 12),", "d0.textbbox((W - 96, H - 34),")
# 음악: 3초 교차, 겨울 곡은 조용한 앞부분 건너뛰고 2.5dB 낮춤
sub('build_audio.py', "XS = 1.0;", "XS = 3.0;")
sub('build_audio.py', "x = x * (rms_bg / (float(np.sqrt((x ** 2).mean())) + 1e-9)); n", "x = x * (rms_bg / (float(np.sqrt((x ** 2).mean())) + 1e-9)) * (0.75 if key == 'sec_winter' else 1.0); n")
sub('assemble.sh', '"유년부_1년회고_5단계_최종_1080p.mp4"\nffprobe', '"유년부_1년회고_5단계_v7_1080p.mp4"\nffprobe')
sub('assemble.sh', '"유년부_1년회고_5단계_최종_1080p.mp4"\n', '"유년부_1년회고_5단계_v7_1080p.mp4"\n')
