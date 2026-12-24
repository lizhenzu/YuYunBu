import io
def sub(fn, old, new, count=1):
    raw = io.open(fn, encoding='utf-8-sig', newline='').read(); nl = '\r\n' if '\r\n' in raw else '\n'; s = raw.replace('\r\n', '\n')
    assert s.count(old) >= 1, (fn, old)
    s = s.replace(old, new, count); io.open(fn, 'w', encoding='utf-8', newline=nl).write(s)
# 1) 월별 대표사진 지정 (원 안에서 얼굴이 잘리지 않도록 photo_img 의 얼굴 중심 자르기 뒤 cover)
sub('intro_options.py', "def pick(month, want_wide=True):\n", '''MONTH_PICK = {2: 'e9a293550b40433ca8f6c4f534f3b34d.jpeg', 3: '000e4704aed0479aa01e5988865f3d48.jpeg', 4: 'ea48c00d96384e8f97b36cf12edcfa6c.jpeg',
    5: 'c7c49596dd2e4af984a821ca7d2db0f8.jpg', 6: 'BandPhoto_78722624809.jpg', 7: 'PHOTO', 9: 'a90f871d7027467480ec3ce2a47b57d8.jpg',
    10: '93f171c2deb447c48ede7385e96510d3.jpeg', 11: 'fc651e755a2040d2981cc14b43add718.jpeg', 12: 'PHOTO'}   # v6: 사용자 지정
def pick(month, want_wide=True):
    if month in MONTH_PICK:
        h = [p for p in P if p['month'] == month and p['name'] == MONTH_PICK[month]]
        assert h, ('지정 대표사진 없음', month)
        return h[0]
''')
