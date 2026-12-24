# v10 코드 수정 (한 번만 실행)
import os
HERE = os.path.dirname(os.path.abspath(__file__))
def patch(fn, pairs):
    p = os.path.join(HERE, fn); raw = open(p, encoding='utf-8', newline='').read(); bom = raw.startswith('\ufeff'); nl = '\r\n' if '\r\n' in raw else '\n'
    s = raw.lstrip('\ufeff').replace('\r\n', '\n')
    for old, new in pairs:
        assert s.count(old) == 1, (fn, old, s.count(old)); s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(('\ufeff' if bom else '') + s.replace('\n', nl)); print('ok', fn)

patch('render4.py', [
 ("'pick_v9.json'", "'pick_v10.json'"),
 ("'감사트리', '추수감사', '드림스쿨', '성탄발표회'): EVFIRST", "'감사트리', '추수감사주일', '드림스쿨', '성탄발표회'): EVFIRST"),          # 1
 ("""            if u < 0.35: fr = np.clip(fr + _frame(int(math.ceil(T0S[k] * FPS)) - 1).astype(np.float32) * (1 - smooth(u / 0.35)), 0, 255).astype(np.uint8)
""", ""),                                                                                                                             # 2
 ("""        if k > 0 and SC[k - 1]['layout'] == 'title' and u < 0.3: return (_frame(f) * smooth(u / 0.3)).astype(np.uint8)
    return _frame(f)""",
  """        if k > 0 and SC[k - 1]['layout'] == 'title' and u < 0.3: return (_frame(f) * smooth(u / 0.3)).astype(np.uint8)
        left = SC[k]['t0'] + SC[k]['dur'] - t                       # 다음이 제목 화면이면 그 전에 완전히 어두워짐(겹침 방지)
        if k + 1 < len(SC) and SC[k + 1]['layout'] == 'title' and left < 0.35: return (_frame(f) * smooth((left - 1.0 / FPS) / 0.33)).astype(np.uint8)
    return _frame(f)"""),
 ("if s.get('small'): s['dur'] = 4 * BEAT", "if s.get('small'): s['dur'] = 5 * BEAT"),                                              # 4
 ("if r >= 0.6:                                     # 행사 표시", "if r >= 0.6 and ds not in ('2026-11-08', '2026-11-21'):   # 11월 3개는 고리 1개로 / 행사 표시"),   # 6
 ("max(0.0, 1 - 2 * card_a))", "max(0.0, 1 - 2 * card_a) * min(1.0, sum(a_ for (_, ev_), a_ in tita.items() if ev_)))"),            # 9
])
patch('group_finale_b.py', [("return (W / 2 + k * 235,", "return (W / 2 + k * 210,")])                                                 # 3
patch('ending5.py', [("(20 + 40 * core) * S, 0.95 * core)", "(20 + 40 * core) * S, 0.7 * core)")])                                  # 5
patch('final_movie.py', [
 ("fin = E.frame(te) if te < TE_CUT else GB.FR['B3'](te - TE_CUT)", "fin = E.frame(te) if te < TE_CUT else GB.FR['B3'](te - TE_CUT + 0.3)      # 카드를 0.3초 당겨 빈 화면 없앰"),
 ("return fin if fl < 0.01 else np.clip(fin.astype(np.float32) + 170 * fl,", "return fin if fl < 0.01 else np.clip(fin.astype(np.float32) + 100 * fl,"),
])
patch('meta.py', [("meta['foot_frame'] = math.ceil((TX0 + TE_CUT + GB.CH_T0) * FPS)", "meta['foot_frame'] = math.ceil((TX0 + TE_CUT + GB.CH_T0 - 0.3) * FPS)")])
patch('build_audio.py', [
 ("mix = mix[:int(TOTAL * SR)]; pk",
  """# v10: 11월 감사의 달 화면 앞뒤의 작은 음량을 주변과 비슷하게
tn = B0 + meta['titles_small'][3] - 0.45                                  # 네 번째 작은 제목 = 11월 감사의 달
def _rms(a, b): return float(np.sqrt((mix[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9)
wa, wb = tn - 3.0, tn + 5.0; gn = min(1.8, max(1.0, (_rms(wa - 20, wa) + _rms(wb, wb + 20)) / 2 / _rms(wa, wb)))
n_ = int((wb - wa) * SR); r_ = int(1.0 * SR); env_ = np.full(n_, gn, np.float32); env_[:r_] = np.linspace(1, gn, r_); env_[-r_:] = np.linspace(gn, 1, r_)
mix[int(wa * SR):int(wa * SR) + n_] *= env_[:, None]; print('감사의 달 구간 음량 x', round(gn, 2), 'at', round(wa, 1))
mix = mix[:int(TOTAL * SR)]; pk"""),                                                                                                  # 8
])
