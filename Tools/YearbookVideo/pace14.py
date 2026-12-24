# v14 시간표: 본편(base) 시간표는 그대로 두고, 그 사이에 로고 장면과 행사명 앞뒤 여유를 끼워 넣는다.
import math
FPS, BEAT = 30, 60 / 123.6
LOGOS = {'겨울성경학교': 'winter', '여름성경학교': 'summer'}
LOGO_SEC = 4.0

def build(SC, base_total):
    """끼워 넣기 목록 [(본편 프레임, 종류, 길이 프레임, 이름)]"""
    ops = []
    def add(t, sec, kind='hold', name=None):
        ops.append([max(1, min(base_total - 1, int(round(t * FPS)))), kind, int(round(sec * FPS)), name])
    seen = set(); beats = 0; used = 0          # 장면마다 늘어난 길이를 박자의 정수배로 (뒤 전환이 박자에 맞게)
    for s in SC:
        if s['layout'] != 'title': continue
        a, d, small = s['t0'], s['dur'], bool(s.get('small'))
        logo = LOGOS.get(s.get('title')) if s.get('title') not in seen else None
        seen.add(s.get('title'))
        i0 = len(ops)
        add(a - 0.7, 0.5)                                   # 앞 사진을 조금 더
        if logo: add(a, LOGO_SEC, 'logo', logo)
        else: add(a, 0.25)                                  # 어두운 화면에서 잠깐 숨
        add(a + (1.8 if small else 2.6), 1.1)               # 행사명 더 보여주기
        add(a + d, 0.25)
        add(a + d + 1.0, 0.5)                               # 다음 사진을 조금 더
        raw = sum(o[2] for o in ops[i0:])
        beats += math.ceil(raw / (BEAT * FPS) - 1e-6); extra = int(round(beats * BEAT * FPS)) - used - raw
        ops[-3][2] += extra; used += raw + extra             # ops[-3] = 행사명 멈춤
    ops.sort(key=lambda o: o[0])
    return ops

def plan(ops, base_total):
    """출력 프레임 → ('base', 본편프레임) 또는 ('logo', 이름, 로고 안 프레임, 길이, 앞 본편프레임, 뒤 본편프레임)"""
    out, i = [], 0
    for f in range(base_total):
        while i < len(ops) and ops[i][0] == f:
            _, kind, n, name = ops[i]
            if kind == 'hold': out += [('base', f - 1)] * n
            else: out += [('logo', name, k, n, f - 1, f) for k in range(n)]
            i += 1
        out.append(('base', f))
    assert i == len(ops)
    return out

def out_time(ops, t, before=False):
    """본편 시간 → 완성 시간. before=True 면 그 시각에 끼운 장면이 시작하는 때."""
    f = t * FPS; r = int(round(f))
    return t + sum(o[2] for o in ops if (o[0] < r if before else o[0] <= r)) / FPS
